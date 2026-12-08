"""
service.py — validation/standardization + lead-submission business logic.

Contract: references/lead-schema.md (v3).
Owns:
  - Request validation + standardization for POST /api/leads and
    PATCH /api/leads/{id} (required fields, email format, whitespace trim,
    email normalization).
  - The 60-second retry-dedupe rule (distinct from duplicate detection).
  - Duplicate detection (possible_duplicate / duplicate_of_lead_id).
  - Bounded retries for transient DB failures on insert only — never for
    validation failures, which are rejected immediately with no retry.

Never trusts client input for anything security/consistency sensitive:
status/source/timestamps/ids on a new lead are always server-assigned,
never taken from the request body.
"""

import re
import sqlite3
import time
import uuid
from datetime import datetime, timezone

from . import db

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
VALID_INQUIRY_TYPES = {"buy", "sell"}
VALID_STATUSES = {"New", "Contacted", "Viewing Scheduled", "Closed"}

MAX_SHORT_FIELD_LEN = 255
MAX_PHONE_LEN = 40
MAX_LONG_FIELD_LEN = 5000

RETRY_DEDUPE_WINDOW_SECONDS = 60
MAX_DB_ATTEMPTS = 3
DB_RETRY_BACKOFF_SECONDS = 0.1


class ValidationError(Exception):
    """Permanent, non-retryable — always a 400, never retried."""

    def __init__(self, message, fields):
        super().__init__(message)
        self.message = message
        self.fields = fields


class TransientDBError(Exception):
    """Raised only after bounded retries on a transient DB error are exhausted."""


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def normalize_email(email):
    return email.strip().lower()


def _clean_str(value):
    if value is None:
        return None
    s = str(value).strip()
    return s if s else None


# ---------------------------------------------------------------------------
# Validation / standardization
# ---------------------------------------------------------------------------

def validate_submit_payload(payload):
    """Returns (errors_dict, clean_dict). clean_dict values are already
    trimmed; email is trimmed but NOT lowercased here (email_normalized is
    computed separately — the stored `email` keeps the user's casing)."""
    errors = {}

    name = _clean_str(payload.get("name"))
    if not name:
        errors["name"] = "Name is required."
    elif len(name) > MAX_SHORT_FIELD_LEN:
        errors["name"] = "Name is too long."

    email = _clean_str(payload.get("email"))
    if not email:
        errors["email"] = "Email is required."
    elif len(email) > MAX_SHORT_FIELD_LEN:
        errors["email"] = "Email is too long."
    elif not EMAIL_RE.match(email):
        errors["email"] = "Please enter a valid email address."

    phone = _clean_str(payload.get("phone"))
    if not phone:
        errors["phone"] = "Phone number is required."
    elif len(phone) > MAX_PHONE_LEN:
        errors["phone"] = "Phone number is too long."

    inquiry_type = payload.get("inquiry_type")
    if inquiry_type not in VALID_INQUIRY_TYPES:
        errors["inquiry_type"] = "inquiry_type must be 'buy' or 'sell'."

    property_of_interest = _clean_str(payload.get("property_of_interest"))
    if property_of_interest and len(property_of_interest) > MAX_LONG_FIELD_LEN:
        errors["property_of_interest"] = "Property of interest is too long."

    message = _clean_str(payload.get("message"))
    if message and len(message) > MAX_LONG_FIELD_LEN:
        errors["message"] = "Message is too long."

    clean = {
        "name": name,
        "email": email,
        "phone": phone,
        "inquiry_type": inquiry_type if inquiry_type in VALID_INQUIRY_TYPES else None,
        "property_of_interest": property_of_interest,
        "message": message,
    }
    return errors, clean


def validate_patch_payload(payload):
    """Partial-update validation for PATCH /api/leads/{id}. Only validates
    fields that are actually present in the payload; returns (errors, clean)
    where clean only contains accepted fields (server-computed
    email_normalized is added automatically when email changes)."""
    errors = {}
    clean = {}

    if "name" in payload:
        v = _clean_str(payload.get("name"))
        if not v:
            errors["name"] = "Name cannot be empty."
        elif len(v) > MAX_SHORT_FIELD_LEN:
            errors["name"] = "Name is too long."
        else:
            clean["name"] = v

    if "email" in payload:
        v = _clean_str(payload.get("email"))
        if not v:
            errors["email"] = "Email cannot be empty."
        elif len(v) > MAX_SHORT_FIELD_LEN:
            errors["email"] = "Email is too long."
        elif not EMAIL_RE.match(v):
            errors["email"] = "Please enter a valid email address."
        else:
            clean["email"] = v
            clean["email_normalized"] = normalize_email(v)

    if "phone" in payload:
        v = _clean_str(payload.get("phone"))
        if not v:
            errors["phone"] = "Phone number cannot be empty."
        elif len(v) > MAX_PHONE_LEN:
            errors["phone"] = "Phone number is too long."
        else:
            clean["phone"] = v

    if "inquiry_type" in payload:
        v = payload.get("inquiry_type")
        if v not in VALID_INQUIRY_TYPES:
            errors["inquiry_type"] = "inquiry_type must be 'buy' or 'sell'."
        else:
            clean["inquiry_type"] = v

    if "status" in payload:
        v = payload.get("status")
        if v not in VALID_STATUSES:
            errors["status"] = "Invalid status value."
        else:
            clean["status"] = v

    if "property_of_interest" in payload:
        v = _clean_str(payload.get("property_of_interest"))
        if v and len(v) > MAX_LONG_FIELD_LEN:
            errors["property_of_interest"] = "Property of interest is too long."
        else:
            clean["property_of_interest"] = v

    if "message" in payload:
        v = _clean_str(payload.get("message"))
        if v and len(v) > MAX_LONG_FIELD_LEN:
            errors["message"] = "Message is too long."
        else:
            clean["message"] = v

    if "next_follow_up_date" in payload:
        v = _clean_str(payload.get("next_follow_up_date"))
        clean["next_follow_up_date"] = v

    return errors, clean


# ---------------------------------------------------------------------------
# Lead submission: retry-dedupe, duplicate detection, bounded DB retries
# ---------------------------------------------------------------------------

def _execute_with_retry(fn):
    """Calls fn() (which opens and closes its own connection) with bounded
    retries for TRANSIENT sqlite errors only. Validation errors never reach
    this function — they are raised and returned as 400 before any DB call."""
    last_exc = None
    for attempt in range(1, MAX_DB_ATTEMPTS + 1):
        try:
            return fn()
        except sqlite3.OperationalError as exc:
            last_exc = exc
            if attempt < MAX_DB_ATTEMPTS:
                time.sleep(DB_RETRY_BACKOFF_SECONDS * attempt)
    raise TransientDBError(str(last_exc))


def _find_dedupe_match(cur, email_normalized, name, message):
    """Retry-dedupe rule: same email_normalized + name + message within the
    last RETRY_DEDUPE_WINDOW_SECONDS. Checked in Python (not SQL datetime())
    to avoid ISO-with-timezone vs. SQLite datetime() string-format mismatches."""
    cur.execute(
        """
        SELECT id, submitted_at FROM leads
        WHERE email_normalized = ? AND name = ? AND IFNULL(message, '') = IFNULL(?, '')
        ORDER BY submitted_at DESC LIMIT 5
        """,
        (email_normalized, name, message),
    )
    now = datetime.now(timezone.utc)
    for row in cur.fetchall():
        try:
            submitted_at = datetime.fromisoformat(row["submitted_at"])
        except ValueError:  # pragma: no cover - defensive
            continue
        if (now - submitted_at).total_seconds() <= RETRY_DEDUPE_WINDOW_SECONDS:
            return row["id"]
    return None


def submit_lead(payload):
    """Validates, standardizes, and saves a new lead per the full v3
    contract. Returns a dict:
      {"deduped": True,  "lead_id": <existing id>}                    -- retry-dedupe hit, nothing inserted
      {"deduped": False, "lead_id": <new id>, "lead_row": <dict>}      -- genuinely new row saved
    Raises ValidationError (400, not retried) or TransientDBError (500,
    raised only after MAX_DB_ATTEMPTS exhausted)."""
    errors, clean = validate_submit_payload(payload)
    if errors:
        raise ValidationError("Please fix the highlighted fields and try again.", errors)

    email_normalized = normalize_email(clean["email"])

    def _do_insert():
        conn = db.get_connection()
        try:
            cur = conn.cursor()

            dedupe_id = _find_dedupe_match(cur, email_normalized, clean["name"], clean["message"])
            if dedupe_id:
                return {"deduped": True, "lead_id": dedupe_id}

            # Duplicate detection: any other existing lead with this email.
            cur.execute(
                "SELECT id FROM leads WHERE email_normalized = ? ORDER BY submitted_at ASC LIMIT 1",
                (email_normalized,),
            )
            existing = cur.fetchone()
            possible_duplicate = 1 if existing else 0
            duplicate_of_lead_id = existing["id"] if existing else None

            lead_id = str(uuid.uuid4())
            ts = now_iso()
            cur.execute(
                """
                INSERT INTO leads (
                    id, name, email, phone, inquiry_type, property_of_interest, message,
                    status, source, next_follow_up_date, email_normalized,
                    possible_duplicate, duplicate_of_lead_id, submitted_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'New', 'website', NULL, ?, ?, ?, ?, ?)
                """,
                (
                    lead_id, clean["name"], clean["email"], clean["phone"], clean["inquiry_type"],
                    clean["property_of_interest"], clean["message"], email_normalized,
                    possible_duplicate, duplicate_of_lead_id, ts, ts,
                ),
            )
            conn.commit()

            cur.execute("SELECT * FROM leads WHERE id = ?", (lead_id,))
            row = cur.fetchone()
            lead_row = dict(row)
            lead_row["possible_duplicate"] = bool(lead_row["possible_duplicate"])
            return {"deduped": False, "lead_id": lead_id, "lead_row": lead_row}
        finally:
            conn.close()

    return _execute_with_retry(_do_insert)
