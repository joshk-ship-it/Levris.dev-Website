"""
notifications.py — simulated prospect/agent notifications.

Contract: references/lead-schema.md (v3) "Notification & retry policy".
These are SIMULATIONS ONLY — no real email/SMS is ever sent. Every
simulated attempt (success or failure) is written to notification_log.

Save-first ordering: process_notifications() is only ever called by
main.py AFTER the lead's DB commit has already succeeded. This module
never raises — a notification failure (even after exhausting retries)
must never affect the already-saved lead or the HTTP response returned
to the website.

Test-only force-failure hook (not part of the public HTTP API):
    notifications.set_force_failure(["prospect_ack"])  # force a channel to fail
    notifications.clear_force_failure()                # restore normal behavior
Used by tests/test_backend.py to prove failures don't undo saved leads.
"""

import time
import uuid
from datetime import datetime, timezone

from . import db

CHANNELS = ("prospect_ack", "agent_alert")
MAX_NOTIFICATION_ATTEMPTS = 3
NOTIFICATION_BACKOFF_SECONDS = 0.05

# Test-only hook. Never set from request-handling code.
_force_failure_channels = set()


def set_force_failure(channels):
    """Test-only: force the given channel(s) to always fail simulated send."""
    global _force_failure_channels
    _force_failure_channels = set(channels)


def clear_force_failure():
    global _force_failure_channels
    _force_failure_channels = set()


def _now_iso():
    return datetime.now(timezone.utc).isoformat()


def _simulate_send(channel, lead):
    """Pure simulation — never touches the network. Returns (ok, detail)."""
    if channel in _force_failure_channels:
        return False, f"Simulated failure forced for testing (channel={channel})."

    if channel == "prospect_ack":
        property_text = lead.get("property_of_interest") or "a property"
        detail = (
            f"Would send acknowledgment email to {lead.get('email')} "
            f"({lead.get('name')}): \"Thanks for your interest in {property_text} — "
            f"Adam Rapoport will be in touch shortly.\""
        )
        return True, detail

    if channel == "agent_alert":
        detail = (
            f"Would alert agent (Adam Rapoport) of a new {lead.get('inquiry_type')} "
            f"inquiry from {lead.get('name')} ({lead.get('email')}, {lead.get('phone')})."
        )
        return True, detail

    return True, f"Would send notification via unknown channel '{channel}'."


def _log_attempt(conn, lead_id, channel, status, detail, attempt):
    conn.execute(
        """
        INSERT INTO notification_log (id, lead_id, channel, status, detail, attempt, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (str(uuid.uuid4()), lead_id, channel, status, detail, attempt, _now_iso()),
    )
    conn.commit()


def process_notifications(lead):
    """Runs after a successful lead DB commit. Simulates + logs prospect_ack
    and agent_alert, with up to MAX_NOTIFICATION_ATTEMPTS per channel.
    Deliberately swallows every exception: a notification problem must
    never surface as an API error or roll back the saved lead."""
    lead_id = lead["id"]
    try:
        conn = db.get_connection()
    except Exception:
        # Can't even log the attempt — nothing left to do; the lead itself
        # is already safely committed by the caller.
        return

    try:
        for channel in CHANNELS:
            attempt = 0
            sent = False
            while attempt < MAX_NOTIFICATION_ATTEMPTS and not sent:
                attempt += 1
                try:
                    ok, detail = _simulate_send(channel, lead)
                except Exception as exc:  # pragma: no cover - defensive
                    ok, detail = False, f"Unexpected error during simulated send: {exc}"

                status = "sent" if ok else "failed"
                try:
                    _log_attempt(conn, lead_id, channel, status, detail, attempt)
                except Exception:
                    # Logging itself failed; stop retrying this channel but
                    # keep going with the next one.
                    break

                if ok:
                    sent = True
                elif attempt < MAX_NOTIFICATION_ATTEMPTS:
                    time.sleep(NOTIFICATION_BACKOFF_SECONDS)
    finally:
        conn.close()
