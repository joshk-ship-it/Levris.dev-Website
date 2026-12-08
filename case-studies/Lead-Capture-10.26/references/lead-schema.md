# Lead Data Schema & API Contract (v3)

Shared interface between the `website-developer` subagent (frontend), the `crm-developer` subagent, and the `backend-developer` subagent. Any subagent touching lead data must match this exactly — if it needs to change, update this file first and notify the orchestrator so all sides stay in sync.

v2 changes (added for the CRM): `status`, `source`, `next_follow_up_date` fields on a lead; a notes sub-resource; list/detail/update/delete endpoints. v1's `POST /api/leads` is unchanged.

v3 changes (added for the backend/lead-processing subagent): duplicate-detection fields on a lead (`possible_duplicate`, `duplicate_of_lead_id`); a `notification_log` table for simulated prospect/agent notifications; a same-request-retry dedupe rule on `POST /api/leads` (distinct from duplicate detection — see below). No existing field or endpoint shape changed.

## Stack
- Frontend (website): static HTML/CSS/vanilla JS (`website/`).
- Frontend (CRM): static HTML/CSS/vanilla JS (`crm/`) — same stack, for consistency.
- Backend: Python FastAPI (`execution/api/`) — not yet built; a dedicated backend subagent owns this.
- Storage: SQLite file at `data/leads.db` (not `.tmp/` — this is deliverable data, not an intermediate). `data/` is git-ignored (contains real PII even in demo mode).

### Why this stack (orchestrator decision, see `references/main-agent-brief.md` section 1)
- **Static HTML/CSS/vanilla JS for both frontends** — no build step, no framework lock-in, nothing to install to view/edit either site; appropriate for two mostly-static UIs (a 5-section marketing site, a sidebar CRUD dashboard) that don't need client-side routing or heavy state management.
- **Python FastAPI for the backend** — request/response validation via typed models catches malformed input before it reaches persistence logic; free auto-generated OpenAPI docs double as a live, always-current reference alongside this file; async-capable if load ever matters; consistent with CLAUDE.md's existing convention that `execution/` logic is deterministic Python.
- **SQLite for storage** — a real, queryable relational database (so duplicate-email lookups and filtering are actual SQL, not hand-rolled file parsing) with zero hosting/setup cost and a single portable file, appropriate for a single-tenant demo. Swappable for Postgres later without touching the website or CRM, since both only ever talk to the FastAPI layer, never to the database directly.
- **Single backend as sole source of truth** — the backend is the only writer to `leads.db`; the website and CRM are both pure HTTP clients of the one contract in this file. This is what prevents the "competing databases / conflicting schemas" failure mode the main-agent brief warns about.

## Auth (demo decision)
No authentication for this demo build — single agent, single tenant, fake/demo content, no real money or public deployment. The CRM's "Settings" section should not build a login/permissions system. If this ever becomes a real deployment, auth must be added before going live — flagged here so it isn't silently forgotten.

## Lead statuses (confirmed)
`New` | `Contacted` | `Viewing Scheduled` | `Closed` — used as-is from the CRM brief. Any subagent needing more statuses must propose it here first.

## Endpoints

### `POST /api/leads` — submit an inquiry (used by website)

### Request body (JSON)
```json
{
  "name": "string, required",
  "email": "string, required, valid email format",
  "phone": "string, required",
  "inquiry_type": "\"buy\" | \"sell\", required",
  "property_of_interest": "string, optional",
  "message": "string, optional"
}
```

### Success response — `200 OK`
```json
{
  "status": "ok",
  "lead_id": "string (uuid)"
}
```

### Validation / error response — `400 Bad Request`
```json
{
  "status": "error",
  "message": "human-readable summary",
  "fields": { "email": "invalid email format" }
}
```

### Server error — `500 Internal Server Error`
```json
{
  "status": "error",
  "message": "something went wrong, try again"
}
```

### Retry-dedupe rule for `POST /api/leads` (not client-visible, backend-internal)
Before inserting, the backend checks for an existing lead with the same `email_normalized` + `name` + `message` whose `submitted_at` is within the last 60 seconds. If found, treat this as a retry of the same request: return `200 OK` with that lead's existing `lead_id` instead of inserting a new row. This is separate from duplicate detection below (which is about a *different* inquiry from a returning prospect, potentially minutes/days later) — this rule only catches the same submission being retried quickly (e.g. after a network blip), with no need for the frontend to send an idempotency key.

### Duplicate detection (on successful save)
After inserting a genuinely new lead, the backend checks for any *other* existing lead with the same `email_normalized`. If one exists, the new lead is saved with `possible_duplicate: true` and `duplicate_of_lead_id` set to the earlier lead's id. The earlier lead is left untouched. Nothing is merged or rejected — this is a review flag for the CRM, exposed via `GET /api/leads` and `GET /api/leads/{id}`.

### `GET /api/leads` — list leads (used by CRM: All Leads, Dashboard metrics)
Query params (all optional): `status`, `inquiry_type`, `search` (matches name/email/phone).
Response `200 OK`: `{ "status": "ok", "leads": [ <lead summary>, ... ] }` — each lead summary includes every column in the storage contract below except notes (notes are fetched per-lead).

The CRM computes its dashboard metrics (total leads, new leads, leads needing follow-up, viewings scheduled) by filtering this response client-side — there is no separate metrics endpoint in v2. An empty list is a valid response and must render an empty state, not fabricated numbers.

### `GET /api/leads/{id}` — lead detail (used by CRM: Lead Details)
Response `200 OK`: `{ "status": "ok", "lead": <full lead incl. notes array> }`. `404` with `{ "status": "error", "message": "lead not found" }` if missing.

### `PATCH /api/leads/{id}` — update status / edit lead fields / set follow-up (used by CRM)
Request body: any subset of `{ "status", "name", "email", "phone", "inquiry_type", "property_of_interest", "message", "next_follow_up_date" }`.
Response `200 OK`: `{ "status": "ok", "lead": <updated lead, WITHOUT a notes array> }`. `400` on validation failure (same shape as the submit endpoint's 400).

**Resolved (orchestrator decision, 2026-10-25):** only `GET /api/leads/{id}` includes the `notes` array. `PATCH`'s response omits it, for a lighter payload on a pure status/field update. Any client that needs an up-to-date notes list after a PATCH (e.g. the CRM's Lead Details view) should follow up with a `GET /api/leads/{id}` — a cheap, always-correct refetch, rather than the backend nesting notes into every PATCH response. `next_follow_up_date` is currently accepted as any non-empty trimmed string (no strict ISO-8601 enforcement) — acceptable for this demo; tighten later if the CRM needs stricter validation.

### `DELETE /api/leads/{id}` — delete a lead (used by CRM, after client-side confirmation)
Response `200 OK`: `{ "status": "ok" }`. Deleting a lead also deletes its notes.

### `POST /api/leads/{id}/notes` — add a note (used by CRM: Notes and Follow-ups)
Request body: `{ "note_text": "string, required" }`.
Response `200 OK`: `{ "status": "ok", "note": { "id": "uuid", "lead_id": "uuid", "note_text": "string", "created_at": "ISO 8601" } }`.

## Frontend contract
- Any form (website inquiry, CRM edit/status/notes) must only show a success message on an actual success response from the server — never fake it.
- Field-level validation errors from a `400` response must be shown next to the relevant field.
- A `500` or network failure shows a generic retry-able error — never a success state.
- Until the real backend exists, both website and CRM should call these endpoints for real and surface whatever happens (including connection failure) rather than mocking fake data or fake success.

## Storage contract (for the future backend subagent)

SQLite table `leads`:
| column | type | notes |
|---|---|---|
| id | TEXT (uuid) | primary key |
| name | TEXT | required |
| email | TEXT | required |
| phone | TEXT | required |
| inquiry_type | TEXT | `buy` or `sell` |
| property_of_interest | TEXT | nullable |
| message | TEXT | nullable |
| status | TEXT | one of the confirmed statuses above, default `New` |
| source | TEXT | e.g. `website`, default `website` |
| next_follow_up_date | TEXT (ISO 8601 date) | nullable |
| email_normalized | TEXT | lowercased + trimmed email, indexed, used for retry-dedupe and duplicate detection |
| possible_duplicate | INTEGER (bool) | default `false` |
| duplicate_of_lead_id | TEXT (uuid) | nullable, foreign key → leads.id |
| submitted_at | TEXT (ISO 8601) | server-set, immutable |
| updated_at | TEXT (ISO 8601) | server-set on every change |

SQLite table `lead_notes`:
| column | type | notes |
|---|---|---|
| id | TEXT (uuid) | primary key |
| lead_id | TEXT (uuid) | foreign key → leads.id, cascade delete |
| note_text | TEXT | required |
| created_at | TEXT (ISO 8601) | server-set |

SQLite table `notification_log` (simulated notifications — no real email/SMS is ever sent):
| column | type | notes |
|---|---|---|
| id | TEXT (uuid) | primary key |
| lead_id | TEXT (uuid) | foreign key → leads.id, cascade delete |
| channel | TEXT | `prospect_ack` or `agent_alert` |
| status | TEXT | `sent` (simulated) or `failed` |
| detail | TEXT | human-readable description of what would have been sent |
| attempt | INTEGER | attempt number, starting at 1 |
| created_at | TEXT (ISO 8601) | server-set |

## Notification & retry policy (backend-internal, confirmed)
- Save-first: a lead is only ever returned as successfully submitted after the DB insert/commit succeeds. Notifications are simulated and logged only after that.
- Notification failures never undo or affect the saved lead row; failures are rows in `notification_log`, not errors returned to the website.
- Bounded retries: up to 3 attempts for a transient DB failure during save (short backoff), and up to 3 simulated attempts per notification channel if a simulated attempt is marked failed. No infinite retries on permanent failures (e.g. invalid data) — those return a `400` immediately instead.
- The backend subagent should support injecting a forced notification failure in its own tests (e.g. an internal test flag/hook) specifically to prove "notification failure doesn't undo a saved lead" — this is a backend-internal test aid, not part of the public API.

## Implementation notes (backend, as built — informational, not a contract change)
- `execution/api/` has no `models.py`: request bodies are parsed manually (`await request.json()` + hand-written validation) instead of Pydantic request models, specifically so every validation error stays in this file's exact `{"status":"error","message":...,"fields":{...}}` shape rather than FastAPI's own auto-422 shape, which `website/js/form.js` doesn't expect.
- `execution/api/main.py` optionally static-mounts `website/` (read-only, unmodified) purely as a local-dev convenience so `form.js`'s same-origin relative `/api/leads` call can be exercised for real during verification. This is not a hosting/deployment decision — orchestrator-approved as dev-only.
- Run locally from the project root: `py -m uvicorn execution.api.main:app --port 8000` (after `pip install -r execution/api/requirements.txt`). DB path is configurable via `LEADS_DB_PATH` (defaults to `data/leads.db`).

## Status
v3, confirmed working end-to-end: backend-developer's own 17 tests pass, and the orchestrator independently re-ran `tests/test_integration_e2e.py` (12/12) against a freshly started server as a second, self-report-independent check — same result. A real browser round-trip against the actual built website also confirmed a true success state. `website-developer` and `backend-developer` are both complete; `crm-developer` is still in progress. Visual design references for both the website and the CRM are still pending separately (see `prompt.md`).
