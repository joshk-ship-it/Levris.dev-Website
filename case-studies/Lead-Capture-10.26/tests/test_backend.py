"""
tests/test_backend.py — backend tests for execution/api/*.

Covers the Testing Requirements in subagents/subagent.md-backend-developer:
valid submission, missing required fields, invalid email,
whitespace/normalization, duplicate-email flagging, DB failure handling,
notification-failure-after-save isolation, retry/repeat-request (dedupe)
behavior, and structured success/error response shapes.

Each test gets an isolated, fresh temp SQLite file (LEADS_DB_PATH env var)
so tests never touch the real data/leads.db and never see each other's data.
"""

import os
import sqlite3
import sys
import uuid
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from fastapi.testclient import TestClient

from execution.api import db as db_module
from execution.api import notifications, service
from execution.api.main import app


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    db_path = tmp_path / "test_leads.db"
    monkeypatch.setenv("LEADS_DB_PATH", str(db_path))
    db_module.init_db()
    notifications.clear_force_failure()
    yield
    notifications.clear_force_failure()


@pytest.fixture
def client():
    return TestClient(app)


def valid_payload(**overrides):
    payload = {
        "name": "Jane Buyer",
        "email": "jane@example.com",
        "phone": "555-123-4567",
        "inquiry_type": "buy",
        "property_of_interest": "123 Main St",
        "message": "Interested in a showing.",
    }
    payload.update(overrides)
    return payload


# ---------------------------------------------------------------------------
# Valid submission
# ---------------------------------------------------------------------------

def test_valid_submission_saves_and_returns_lead_id(client):
    resp = client.post("/api/leads", json=valid_payload())
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body.get("lead_id")

    detail = client.get(f"/api/leads/{body['lead_id']}")
    assert detail.status_code == 200
    lead = detail.json()["lead"]
    assert lead["email_normalized"] == "jane@example.com"
    assert lead["possible_duplicate"] is False
    assert lead["duplicate_of_lead_id"] is None
    assert lead["status"] == "New"
    assert lead["source"] == "website"
    assert lead["notes"] == []


# ---------------------------------------------------------------------------
# Missing required fields / invalid email
# ---------------------------------------------------------------------------

def test_missing_required_fields_returns_400(client):
    resp = client.post("/api/leads", json={"inquiry_type": "buy"})
    assert resp.status_code == 400
    body = resp.json()
    assert body["status"] == "error"
    assert "name" in body["fields"]
    assert "email" in body["fields"]
    assert "phone" in body["fields"]


def test_invalid_email_returns_400(client):
    resp = client.post("/api/leads", json=valid_payload(email="not-an-email"))
    assert resp.status_code == 400
    assert "email" in resp.json()["fields"]


def test_invalid_inquiry_type_returns_400(client):
    resp = client.post("/api/leads", json=valid_payload(inquiry_type="rent"))
    assert resp.status_code == 400
    assert "inquiry_type" in resp.json()["fields"]


# ---------------------------------------------------------------------------
# Whitespace / normalization
# ---------------------------------------------------------------------------

def test_whitespace_and_email_normalization(client):
    resp = client.post(
        "/api/leads",
        json=valid_payload(name="  Jane Buyer  ", email="  JANE@Example.COM  "),
    )
    assert resp.status_code == 200
    lead_id = resp.json()["lead_id"]
    lead = client.get(f"/api/leads/{lead_id}").json()["lead"]
    assert lead["name"] == "Jane Buyer"
    assert lead["email"] == "JANE@Example.COM"  # stored email preserves user casing
    assert lead["email_normalized"] == "jane@example.com"


# ---------------------------------------------------------------------------
# Duplicate detection vs. retry-dedupe
# ---------------------------------------------------------------------------

def test_duplicate_email_flags_possible_duplicate(client):
    first = client.post("/api/leads", json=valid_payload(message="first inquiry"))
    first_id = first.json()["lead_id"]

    second = client.post(
        "/api/leads", json=valid_payload(message="a completely different later inquiry")
    )
    second_id = second.json()["lead_id"]
    assert second_id != first_id

    second_lead = client.get(f"/api/leads/{second_id}").json()["lead"]
    assert second_lead["possible_duplicate"] is True
    assert second_lead["duplicate_of_lead_id"] == first_id

    first_lead = client.get(f"/api/leads/{first_id}").json()["lead"]
    assert first_lead["possible_duplicate"] is False
    assert first_lead["duplicate_of_lead_id"] is None


def test_retry_dedupe_returns_same_lead_id_without_new_row(client):
    payload = valid_payload(email="dedupe@example.com", message="same request retried")
    first = client.post("/api/leads", json=payload)
    second = client.post("/api/leads", json=payload)
    assert first.status_code == 200 and second.status_code == 200
    assert first.json()["lead_id"] == second.json()["lead_id"]

    all_leads = client.get("/api/leads", params={"search": "dedupe@example.com"}).json()["leads"]
    assert len(all_leads) == 1


# ---------------------------------------------------------------------------
# DB failure handling (simulated) + bounded retry
# ---------------------------------------------------------------------------

def test_db_failure_returns_500_and_does_not_save(monkeypatch, client):
    # Scoped to its own MonkeyPatch context so undoing it on exit cannot
    # also undo the autouse isolated_db fixture's LEADS_DB_PATH env var
    # (pytest's plain `monkeypatch` fixture is shared/cached per test node,
    # so monkeypatch.undo() here would otherwise roll back that env var too).
    def always_fail():
        raise sqlite3.OperationalError("database is locked")

    with monkeypatch.context() as m:
        m.setattr(service.db, "get_connection", always_fail)
        resp = client.post("/api/leads", json=valid_payload(email="dbfail@example.com"))
        assert resp.status_code == 500
        body = resp.json()
        assert body["status"] == "error"

    # Back on the real (still test-isolated) DB connection.
    all_leads = client.get("/api/leads", params={"search": "dbfail@example.com"}).json()["leads"]
    assert all_leads == []


def test_transient_db_failure_recovers_after_bounded_retry(monkeypatch, client):
    real_get_connection = service.db.get_connection
    calls = {"n": 0}

    def flaky():
        calls["n"] += 1
        if calls["n"] < 2:
            raise sqlite3.OperationalError("database is locked")
        return real_get_connection()

    with monkeypatch.context() as m:
        m.setattr(service.db, "get_connection", flaky)
        resp = client.post("/api/leads", json=valid_payload(email="flaky@example.com"))

    assert resp.status_code == 200
    # First attempt fails, second (retry) succeeds and inserts the lead; a
    # further call happens when notifications.py opens its own connection
    # afterward (same shared db.get_connection, called post-commit) — so
    # >=2 proves the bounded retry on the insert itself actually recovered.
    assert calls["n"] >= 2


# ---------------------------------------------------------------------------
# Notification failure isolation (save-first)
# ---------------------------------------------------------------------------

def test_notification_failure_does_not_undo_saved_lead(client):
    notifications.set_force_failure(["prospect_ack", "agent_alert"])
    try:
        resp = client.post("/api/leads", json=valid_payload(email="notifyfail@example.com"))
    finally:
        notifications.clear_force_failure()

    assert resp.status_code == 200
    lead_id = resp.json()["lead_id"]

    lead = client.get(f"/api/leads/{lead_id}").json()["lead"]
    assert lead is not None  # the lead survived despite notification failure

    conn = db_module.get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT channel, status, attempt FROM notification_log WHERE lead_id = ? ORDER BY channel, attempt",
            (lead_id,),
        )
        rows = cur.fetchall()
    finally:
        conn.close()

    assert len(rows) == 6  # 2 channels x 3 bounded attempts, all forced to fail
    assert all(r["status"] == "failed" for r in rows)


def test_successful_notifications_logged_as_sent(client):
    resp = client.post("/api/leads", json=valid_payload(email="notifyok@example.com"))
    lead_id = resp.json()["lead_id"]

    conn = db_module.get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT channel, status, attempt FROM notification_log WHERE lead_id = ?", (lead_id,)
        )
        rows = cur.fetchall()
    finally:
        conn.close()

    assert len(rows) == 2
    assert all(r["status"] == "sent" and r["attempt"] == 1 for r in rows)


# ---------------------------------------------------------------------------
# Notes / PATCH / DELETE / GET list (contract coverage beyond the minimum list)
# ---------------------------------------------------------------------------

def test_add_note_success_and_missing_note_text(client):
    lead_id = client.post("/api/leads", json=valid_payload(email="notes@example.com")).json()["lead_id"]

    bad = client.post(f"/api/leads/{lead_id}/notes", json={})
    assert bad.status_code == 400

    good = client.post(f"/api/leads/{lead_id}/notes", json={"note_text": "Called, left voicemail."})
    assert good.status_code == 200
    note = good.json()["note"]
    assert note["note_text"] == "Called, left voicemail."

    lead = client.get(f"/api/leads/{lead_id}").json()["lead"]
    assert len(lead["notes"]) == 1


def test_patch_status_update_and_invalid_status(client):
    lead_id = client.post("/api/leads", json=valid_payload(email="patch@example.com")).json()["lead_id"]

    ok = client.patch(f"/api/leads/{lead_id}", json={"status": "Contacted"})
    assert ok.status_code == 200
    assert ok.json()["lead"]["status"] == "Contacted"

    bad = client.patch(f"/api/leads/{lead_id}", json={"status": "Bogus"})
    assert bad.status_code == 400


def test_get_nonexistent_lead_returns_404(client):
    resp = client.get(f"/api/leads/{uuid.uuid4()}")
    assert resp.status_code == 404
    assert resp.json()["status"] == "error"


def test_delete_lead_removes_it(client):
    lead_id = client.post("/api/leads", json=valid_payload(email="delete@example.com")).json()["lead_id"]
    resp = client.delete(f"/api/leads/{lead_id}")
    assert resp.status_code == 200
    assert client.get(f"/api/leads/{lead_id}").status_code == 404


def test_list_leads_filters_by_inquiry_type(client):
    client.post("/api/leads", json=valid_payload(email="buyer@example.com", inquiry_type="buy"))
    client.post(
        "/api/leads",
        json=valid_payload(email="seller@example.com", inquiry_type="sell", name="Sam Seller"),
    )
    resp = client.get("/api/leads", params={"inquiry_type": "sell"})
    leads = resp.json()["leads"]
    assert all(l["inquiry_type"] == "sell" for l in leads)
    assert any(l["email_normalized"] == "seller@example.com" for l in leads)


# ---------------------------------------------------------------------------
# Structured response shapes
# ---------------------------------------------------------------------------

def test_success_and_error_response_shapes(client):
    ok_resp = client.post("/api/leads", json=valid_payload(email="shapes@example.com"))
    assert set(ok_resp.json().keys()) == {"status", "lead_id"}

    err_resp = client.post("/api/leads", json={})
    err_body = err_resp.json()
    assert err_body["status"] == "error"
    assert isinstance(err_body.get("message"), str)
    assert isinstance(err_body.get("fields"), dict)
