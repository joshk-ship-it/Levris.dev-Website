"""
repo.py — plain CRUD data access for leads / lead_notes, used by
GET /api/leads, GET /api/leads/{id}, PATCH /api/leads/{id},
DELETE /api/leads/{id}, and POST /api/leads/{id}/notes.

Validation/standardization lives in service.py; this module assumes its
inputs are already clean and just talks to SQLite. Lead creation
(POST /api/leads) also lives in service.py because it needs the
retry-dedupe + duplicate-detection logic alongside the insert.
"""

import uuid
from datetime import datetime, timezone

from . import db

LEAD_COLUMNS = [
    "id", "name", "email", "phone", "inquiry_type", "property_of_interest", "message",
    "status", "source", "next_follow_up_date", "email_normalized",
    "possible_duplicate", "duplicate_of_lead_id", "submitted_at", "updated_at",
]


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def _row_to_lead_dict(row):
    d = {k: row[k] for k in LEAD_COLUMNS}
    d["possible_duplicate"] = bool(d["possible_duplicate"])
    return d


def _note_row_to_dict(row):
    return {
        "id": row["id"],
        "lead_id": row["lead_id"],
        "note_text": row["note_text"],
        "created_at": row["created_at"],
    }


def get_lead(lead_id):
    """Full lead including its notes array, or None if not found.
    Used by GET /api/leads/{id} (contract explicitly calls out notes here)."""
    conn = db.get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM leads WHERE id = ?", (lead_id,))
        row = cur.fetchone()
        if not row:
            return None
        lead = _row_to_lead_dict(row)
        cur.execute(
            "SELECT * FROM lead_notes WHERE lead_id = ? ORDER BY created_at ASC",
            (lead_id,),
        )
        lead["notes"] = [_note_row_to_dict(r) for r in cur.fetchall()]
        return lead
    finally:
        conn.close()


def list_leads(status=None, inquiry_type=None, search=None):
    """Lead summaries (every leads column, no notes) for GET /api/leads."""
    conn = db.get_connection()
    try:
        query = "SELECT * FROM leads WHERE 1=1"
        params = []
        if status:
            query += " AND status = ?"
            params.append(status)
        if inquiry_type:
            query += " AND inquiry_type = ?"
            params.append(inquiry_type)
        if search:
            query += " AND (name LIKE ? OR email LIKE ? OR phone LIKE ?)"
            like = f"%{search}%"
            params.extend([like, like, like])
        query += " ORDER BY submitted_at DESC"
        cur = conn.cursor()
        cur.execute(query, params)
        return [_row_to_lead_dict(r) for r in cur.fetchall()]
    finally:
        conn.close()


def update_lead(lead_id, clean_fields):
    """Applies a partial update (already-validated clean_fields dict).
    Returns the updated full lead (no notes array — see report note on the
    'full lead' vs 'full lead incl. notes array' wording in lead-schema.md),
    or None if the lead does not exist."""
    conn = db.get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id FROM leads WHERE id = ?", (lead_id,))
        if not cur.fetchone():
            return None

        if clean_fields:
            set_clauses = ", ".join(f"{k} = ?" for k in clean_fields.keys())
            params = list(clean_fields.values())
            params.append(now_iso())
            params.append(lead_id)
            cur.execute(
                f"UPDATE leads SET {set_clauses}, updated_at = ? WHERE id = ?",
                params,
            )
            conn.commit()

        cur.execute("SELECT * FROM leads WHERE id = ?", (lead_id,))
        return _row_to_lead_dict(cur.fetchone())
    finally:
        conn.close()


def delete_lead(lead_id):
    """Deletes a lead (and cascades to lead_notes / notification_log via
    FK ON DELETE CASCADE, since PRAGMA foreign_keys=ON is set per connection
    in db.get_connection()). Returns True if a row was deleted."""
    conn = db.get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id FROM leads WHERE id = ?", (lead_id,))
        if not cur.fetchone():
            return False
        cur.execute("DELETE FROM leads WHERE id = ?", (lead_id,))
        conn.commit()
        return True
    finally:
        conn.close()


def add_note(lead_id, note_text):
    """Adds a note to an existing lead. Returns the note dict, or None if
    the lead does not exist."""
    conn = db.get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id FROM leads WHERE id = ?", (lead_id,))
        if not cur.fetchone():
            return None
        note_id = str(uuid.uuid4())
        ts = now_iso()
        cur.execute(
            "INSERT INTO lead_notes (id, lead_id, note_text, created_at) VALUES (?, ?, ?, ?)",
            (note_id, lead_id, note_text, ts),
        )
        conn.commit()
        return {"id": note_id, "lead_id": lead_id, "note_text": note_text, "created_at": ts}
    finally:
        conn.close()
