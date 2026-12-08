"""
main.py — FastAPI app for the Lead-Capture backend.

Contract: references/lead-schema.md (v3). Implements exactly:
    POST   /api/leads
    GET    /api/leads
    GET    /api/leads/{id}
    PATCH  /api/leads/{id}
    DELETE /api/leads/{id}
    POST   /api/leads/{id}/notes

No authentication (per lead-schema.md's Auth section — demo, single
tenant, no real deployment).

Note on request parsing: endpoints that take a JSON body parse it manually
via `await request.json()` rather than a Pydantic request model. This is
deliberate — it keeps every error response in the exact
{"status": "error", "message": ..., "fields": {...}} shape the contract
defines, instead of FastAPI/Pydantic's default 422 validation-error shape,
which the contract does not define and the website does not expect.
"""

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from . import db, notifications, repo, service

PROJECT_ROOT = Path(__file__).resolve().parents[2]
WEBSITE_DIR = PROJECT_ROOT / "website"
CRM_DIR = PROJECT_ROOT / "crm"


@asynccontextmanager
async def _lifespan(app: FastAPI):
    db.init_db()
    yield


app = FastAPI(title="Lead-Capture-10.26 API", lifespan=_lifespan)

# Demo-only: permissive CORS so the already-built website/CRM can call this
# API during local development regardless of how they're served. Tighten
# (or drop in favor of same-origin-only, per form.js's own stated
# deployment assumption) before any real/public deployment.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def _no_stale_static(request: Request, call_next):
    """Without a Cache-Control header, browsers heuristically cache the static
    website/CRM files and keep showing old content after an edit (e.g. a
    changed crm/js/config.js). `no-cache` makes the browser revalidate via
    ETag on every load — still cheap (304s), never stale."""
    response = await call_next(request)
    if not request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-cache"
    return response


def _error(status_code: int, message: str, fields: Optional[dict] = None) -> JSONResponse:
    body = {"status": "error", "message": message}
    if fields:
        body["fields"] = fields
    return JSONResponse(status_code=status_code, content=body)


async def _read_json_object(request: Request):
    """Returns (payload_dict, error_response). error_response is None on
    success. Never raises — malformed JSON / non-object bodies become a
    clean 400 instead of an unhandled exception."""
    try:
        payload = await request.json()
    except Exception:
        return None, _error(400, "Request body must be valid JSON.")
    if not isinstance(payload, dict):
        return None, _error(400, "Request body must be a JSON object.")
    return payload, None


# ---------------------------------------------------------------------------
# POST /api/leads
# ---------------------------------------------------------------------------

@app.post("/api/leads")
async def create_lead(request: Request):
    payload, err = await _read_json_object(request)
    if err:
        return err

    try:
        result = service.submit_lead(payload)
    except service.ValidationError as exc:
        return _error(400, exc.message, exc.fields)
    except service.TransientDBError:
        return _error(500, "something went wrong, try again")
    except Exception:
        return _error(500, "something went wrong, try again")

    # Save-first: notifications only ever run after the commit above
    # succeeded. A retry-dedupe hit re-returns the original lead_id without
    # re-notifying (the original submission already triggered notifications).
    if not result["deduped"]:
        try:
            notifications.process_notifications(result["lead_row"])
        except Exception:
            # process_notifications already guards internally; this is a
            # last-resort guard so a notification bug can never turn a
            # successfully saved lead into a failed response.
            pass

    return {"status": "ok", "lead_id": result["lead_id"]}


# ---------------------------------------------------------------------------
# GET /api/leads
# ---------------------------------------------------------------------------

@app.get("/api/leads")
def list_leads(status: Optional[str] = None, inquiry_type: Optional[str] = None, search: Optional[str] = None):
    try:
        leads = repo.list_leads(status=status, inquiry_type=inquiry_type, search=search)
    except Exception:
        return _error(500, "something went wrong, try again")
    return {"status": "ok", "leads": leads}


# ---------------------------------------------------------------------------
# GET /api/leads/{id}
# ---------------------------------------------------------------------------

@app.get("/api/leads/{lead_id}")
def get_lead(lead_id: str):
    try:
        lead = repo.get_lead(lead_id)
    except Exception:
        return _error(500, "something went wrong, try again")
    if lead is None:
        return _error(404, "lead not found")
    return {"status": "ok", "lead": lead}


# ---------------------------------------------------------------------------
# PATCH /api/leads/{id}
# ---------------------------------------------------------------------------

@app.patch("/api/leads/{lead_id}")
async def patch_lead(lead_id: str, request: Request):
    payload, err = await _read_json_object(request)
    if err:
        return err

    errors, clean = service.validate_patch_payload(payload)
    if errors:
        return _error(400, "Please fix the highlighted fields and try again.", errors)
    if not clean:
        return _error(400, "No valid fields were provided to update.")

    try:
        lead = repo.update_lead(lead_id, clean)
    except Exception:
        return _error(500, "something went wrong, try again")
    if lead is None:
        return _error(404, "lead not found")
    return {"status": "ok", "lead": lead}


# ---------------------------------------------------------------------------
# DELETE /api/leads/{id}
# ---------------------------------------------------------------------------

@app.delete("/api/leads/{lead_id}")
def delete_lead(lead_id: str):
    try:
        deleted = repo.delete_lead(lead_id)
    except Exception:
        return _error(500, "something went wrong, try again")
    if not deleted:
        return _error(404, "lead not found")
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# POST /api/leads/{id}/notes
# ---------------------------------------------------------------------------

@app.post("/api/leads/{lead_id}/notes")
async def add_note(lead_id: str, request: Request):
    payload, err = await _read_json_object(request)
    if err:
        return err

    note_text = payload.get("note_text")
    note_text = note_text.strip() if isinstance(note_text, str) else None
    if not note_text:
        return _error(400, "note_text is required.", {"note_text": "Note text is required."})
    if len(note_text) > service.MAX_LONG_FIELD_LEN:
        return _error(400, "note_text is too long.", {"note_text": "Note text is too long."})

    try:
        note = repo.add_note(lead_id, note_text)
    except Exception:
        return _error(500, "something went wrong, try again")
    if note is None:
        return _error(404, "lead not found")
    return {"status": "ok", "note": note}


# ---------------------------------------------------------------------------
# Local-dev / integration-testing convenience (orchestrator-added): serve the
# already-built static website AND CRM at the same origin as the API, so both
# frontends' same-origin relative fetch() calls work for real local
# verification without changing either frontend's code. Read-only — nothing
# in website/ or crm/ is modified by this. /crm is mounted BEFORE the root "/"
# website mount, since a root Mount matches any path prefix and would
# otherwise shadow it; both are registered after every /api/* route so
# neither can shadow the API.
# ---------------------------------------------------------------------------
if CRM_DIR.is_dir():
    app.mount("/crm", StaticFiles(directory=str(CRM_DIR), html=True), name="crm")
if WEBSITE_DIR.is_dir():
    app.mount("/", StaticFiles(directory=str(WEBSITE_DIR), html=True), name="website")
