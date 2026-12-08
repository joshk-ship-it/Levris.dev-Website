"""
db.py — SQLite connection + schema for the Lead-Capture backend.

Contract: references/lead-schema.md (v3) "Storage contract" section.
Tables: leads, lead_notes, notification_log. This module owns schema
creation only; all query/business logic lives in repo.py / service.py.

Run directly (`python -m execution.api.db` from the project root) to
initialize/upgrade the schema at the configured DB path without starting
the API server — this is the project's init script for this store.

Test hook: the DB path is resolved from the LEADS_DB_PATH env var on every
call (not cached), so tests can point at an isolated temp file by setting
that env var before calling get_connection()/init_db(). Tests also
monkeypatch `get_connection` directly (see tests/test_backend.py) to
simulate transient/permanent DB failures for retry-policy tests.
"""

import os
import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "leads.db"

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS leads (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    phone TEXT NOT NULL,
    inquiry_type TEXT NOT NULL,
    property_of_interest TEXT,
    message TEXT,
    status TEXT NOT NULL DEFAULT 'New',
    source TEXT NOT NULL DEFAULT 'website',
    next_follow_up_date TEXT,
    email_normalized TEXT NOT NULL,
    possible_duplicate INTEGER NOT NULL DEFAULT 0,
    duplicate_of_lead_id TEXT,
    submitted_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (duplicate_of_lead_id) REFERENCES leads(id)
);

CREATE INDEX IF NOT EXISTS idx_leads_email_normalized ON leads(email_normalized);
CREATE INDEX IF NOT EXISTS idx_leads_status ON leads(status);
CREATE INDEX IF NOT EXISTS idx_leads_submitted_at ON leads(submitted_at);

CREATE TABLE IF NOT EXISTS lead_notes (
    id TEXT PRIMARY KEY,
    lead_id TEXT NOT NULL,
    note_text TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (lead_id) REFERENCES leads(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_lead_notes_lead_id ON lead_notes(lead_id);

CREATE TABLE IF NOT EXISTS notification_log (
    id TEXT PRIMARY KEY,
    lead_id TEXT NOT NULL,
    channel TEXT NOT NULL,
    status TEXT NOT NULL,
    detail TEXT,
    attempt INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (lead_id) REFERENCES leads(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_notification_log_lead_id ON notification_log(lead_id);
"""


def get_db_path() -> Path:
    override = os.environ.get("LEADS_DB_PATH")
    return Path(override) if override else DEFAULT_DB_PATH


def get_connection() -> sqlite3.Connection:
    """Opens a fresh connection. A fresh connection per call (rather than a
    shared pooled one) is intentional: it's what lets the bounded-retry
    logic in service.py simply call this again on a transient failure, and
    what lets tests monkeypatch it to simulate DB failures precisely."""
    db_path = get_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=5)
    conn.row_factory = sqlite3.Row
    # Required every connection — SQLite does not persist this pragma.
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    conn = get_connection()
    try:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    print(f"Initialized leads schema at {get_db_path()}")
