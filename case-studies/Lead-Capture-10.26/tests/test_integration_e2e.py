"""
Orchestrator-owned end-to-end contract tests.

Distinct from any single subagent's unit tests (e.g. tests/test_backend.py,
owned by backend-developer). This file verifies the system from the outside,
as a pure HTTP client, exactly against references/lead-schema.md v3 — it does
not know or care how execution/api/ is implemented internally.

Per references/main-agent-brief.md section 6: "Do not assume a component
works merely because its individual developer says it is complete. Inspect
the code, run it, and test its actual behavior." This file is that test.

Usage:
    Start the backend (see execution/api/ for the run command), then:
    BASE_URL=http://127.0.0.1:8000 python -m pytest tests/test_integration_e2e.py -v

If the server isn't reachable, tests fail loudly with a clear connection
error rather than silently skipping or reporting a false pass.
"""
import os
import time
import uuid

import pytest
import requests

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:8000")


def _unique_email(prefix="e2e"):
    return f"{prefix}-{uuid.uuid4().hex[:10]}@example.com"


def _valid_payload(**overrides):
    payload = {
        "name": "Integration Test Lead",
        "email": _unique_email(),
        "phone": "555-010-0000",
        "inquiry_type": "buy",
        "property_of_interest": "123 Demo St",
        "message": "This is a test lead from the orchestrator's integration suite.",
    }
    payload.update(overrides)
    return payload


@pytest.fixture(scope="session", autouse=True)
def _require_server():
    try:
        requests.get(f"{BASE_URL}/api/leads", timeout=3)
    except requests.exceptions.ConnectionError as exc:
        pytest.fail(
            f"Backend not reachable at {BASE_URL} — start execution/api/ first. "
            f"This is a real failure, not a skip: these tests assert on live behavior. ({exc})"
        )


def test_valid_submission_returns_lead_id():
    resp = requests.post(f"{BASE_URL}/api/leads", json=_valid_payload())
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["status"] == "ok"
    assert "lead_id" in body and body["lead_id"]


def test_missing_required_fields_rejected():
    resp = requests.post(f"{BASE_URL}/api/leads", json={"message": "no name/email/phone"})
    assert resp.status_code == 400, resp.text
    body = resp.json()
    assert body["status"] == "error"
    assert "fields" in body


def test_invalid_email_rejected():
    resp = requests.post(f"{BASE_URL}/api/leads", json=_valid_payload(email="not-an-email"))
    assert resp.status_code == 400, resp.text
    body = resp.json()
    assert body["status"] == "error"
    assert "email" in body.get("fields", {})


def test_invalid_inquiry_type_rejected():
    resp = requests.post(f"{BASE_URL}/api/leads", json=_valid_payload(inquiry_type="maybe"))
    assert resp.status_code == 400, resp.text


def test_retry_dedupe_same_payload_returns_same_lead_id():
    payload = _valid_payload()
    first = requests.post(f"{BASE_URL}/api/leads", json=payload)
    assert first.status_code == 200, first.text
    first_id = first.json()["lead_id"]

    second = requests.post(f"{BASE_URL}/api/leads", json=payload)
    assert second.status_code == 200, second.text
    second_id = second.json()["lead_id"]

    assert first_id == second_id, (
        "Identical resubmission within the 60s window must return the same "
        "lead_id, not create a second row (retry-dedupe rule, lead-schema.md v3)"
    )


def test_duplicate_email_different_submission_is_flagged():
    email = _unique_email("dup")
    first = requests.post(f"{BASE_URL}/api/leads", json=_valid_payload(email=email, name="First Visit"))
    assert first.status_code == 200, first.text
    first_id = first.json()["lead_id"]

    # Different name/message = genuinely different submission, same email.
    second = requests.post(
        f"{BASE_URL}/api/leads",
        json=_valid_payload(email=email, name="Second Visit", message="A different inquiry entirely."),
    )
    assert second.status_code == 200, second.text
    second_id = second.json()["lead_id"]
    assert second_id != first_id

    detail = requests.get(f"{BASE_URL}/api/leads/{second_id}")
    assert detail.status_code == 200, detail.text
    lead = detail.json()["lead"]
    assert lead["possible_duplicate"] is True
    assert lead["duplicate_of_lead_id"] == first_id

    # The earlier lead must be untouched.
    original = requests.get(f"{BASE_URL}/api/leads/{first_id}")
    assert original.status_code == 200, original.text
    assert original.json()["lead"]["possible_duplicate"] in (False, None)


def test_list_leads_and_search_filter():
    payload = _valid_payload(name="Searchable Unique Name Zzyzx")
    created = requests.post(f"{BASE_URL}/api/leads", json=payload)
    assert created.status_code == 200, created.text

    listing = requests.get(f"{BASE_URL}/api/leads", params={"search": "Zzyzx"})
    assert listing.status_code == 200, listing.text
    leads = listing.json()["leads"]
    assert any(l["name"] == "Searchable Unique Name Zzyzx" for l in leads)


def test_get_lead_detail_404_for_unknown_id():
    resp = requests.get(f"{BASE_URL}/api/leads/{uuid.uuid4()}")
    assert resp.status_code == 404, resp.text
    assert resp.json()["status"] == "error"


def test_patch_updates_status_and_persists():
    created = requests.post(f"{BASE_URL}/api/leads", json=_valid_payload())
    lead_id = created.json()["lead_id"]

    patched = requests.patch(f"{BASE_URL}/api/leads/{lead_id}", json={"status": "Contacted"})
    assert patched.status_code == 200, patched.text
    assert patched.json()["lead"]["status"] == "Contacted"

    reread = requests.get(f"{BASE_URL}/api/leads/{lead_id}")
    assert reread.json()["lead"]["status"] == "Contacted", "status change must survive a fresh read, not just the patch response"


def test_add_note_and_retrieve_it():
    created = requests.post(f"{BASE_URL}/api/leads", json=_valid_payload())
    lead_id = created.json()["lead_id"]

    note = requests.post(f"{BASE_URL}/api/leads/{lead_id}/notes", json={"note_text": "Called, left voicemail."})
    assert note.status_code == 200, note.text
    assert note.json()["note"]["note_text"] == "Called, left voicemail."

    detail = requests.get(f"{BASE_URL}/api/leads/{lead_id}")
    notes = detail.json()["lead"].get("notes", [])
    assert any(n["note_text"] == "Called, left voicemail." for n in notes)


def test_delete_lead_removes_it():
    created = requests.post(f"{BASE_URL}/api/leads", json=_valid_payload())
    lead_id = created.json()["lead_id"]

    deleted = requests.delete(f"{BASE_URL}/api/leads/{lead_id}")
    assert deleted.status_code == 200, deleted.text

    reread = requests.get(f"{BASE_URL}/api/leads/{lead_id}")
    assert reread.status_code == 404, "deleted lead must not still be retrievable"


def test_never_returns_success_before_persistence_is_real():
    """
    Sanity check on the contract's core promise: a successful POST must be
    immediately visible via GET. If this ever fails, the backend is
    reporting success before the write is durable — exactly what
    main-agent-brief.md section 4 forbids.
    """
    created = requests.post(f"{BASE_URL}/api/leads", json=_valid_payload())
    assert created.status_code == 200
    lead_id = created.json()["lead_id"]
    reread = requests.get(f"{BASE_URL}/api/leads/{lead_id}")
    assert reread.status_code == 200, "a lead reported as saved must be immediately readable"
