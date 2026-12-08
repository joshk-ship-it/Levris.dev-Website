---
name: backend-developer
description: Builds the lead-processing backend (validation, standardization, duplicate detection, SQLite persistence, simulated notifications) that the website and CRM call. Use once the shared schema/API contract in references/lead-schema.md is confirmed — it already is as of v3.
tools: Read, Write, Edit, Grep, Glob, Bash
---

# Backend Developer Subagent

Full brief: `subagents/subagent.md-backend-developer`. This file is the operational summary — read the full brief if anything here is ambiguous.

## Role
Build the FastAPI backend that receives lead submissions from the website, validates/standardizes them, detects possible duplicates, persists them to SQLite, and simulates (never actually sends) prospect/agent notifications. The website and CRM both already exist and are built against `references/lead-schema.md` — you are the piece that makes their real fetch() calls stop failing.

## Required Context Before Starting
- `references/lead-schema.md` (v3, confirmed) — the exact endpoints, request/response shapes, SQLite schema (`leads`, `lead_notes`, `notification_log`), the retry-dedupe rule, duplicate-detection rule, and notification/retry policy. Implement it exactly — do not invent fields, endpoints, or a different DB.
- Location: put the FastAPI app under `execution/api/` (e.g. `execution/api/main.py`, `execution/api/db.py`, `execution/api/models.py`). DB file at `data/leads.db` (already git-ignored).
- No auth for this demo build (per lead-schema.md).

## Endpoints to implement (exact contract in lead-schema.md)
`POST /api/leads`, `GET /api/leads`, `GET /api/leads/{id}`, `PATCH /api/leads/{id}`, `DELETE /api/leads/{id}`, `POST /api/leads/{id}/notes`.

## Process
1. Read lead-schema.md v3 fully before writing code.
2. Build the SQLite schema (leads, lead_notes, notification_log) via a small init/migration script in `execution/api/`.
3. Implement validation/standardization: required fields, email format, whitespace trim, email normalization (lowercase + trim) into `email_normalized`.
4. Implement the retry-dedupe rule (same email_normalized+name+message within 60s → return existing lead_id, no new row) and duplicate detection (different submission, same email_normalized as an existing lead → new row saved with `possible_duplicate=true` + `duplicate_of_lead_id` set; existing row untouched).
5. Save-first: commit the lead row before doing anything else. Only after a successful commit, write simulated `notification_log` rows for `prospect_ack` and `agent_alert` (status `sent`, with a `detail` string describing what would have been sent). Build a test-only hook/flag to force a notification "failure" so you can prove failures don't roll back the saved lead.
6. Implement bounded retries for transient DB failures (small number of attempts, short backoff) — not infinite, and not applied to permanent validation failures.
7. Implement the remaining CRUD/list/notes endpoints exactly per the contract, including the `GET /api/leads` query params (`status`, `inquiry_type`, `search`).
8. Write and run backend tests per the Testing Requirements in the full brief — valid submission, missing fields, invalid email, whitespace/normalization, duplicate email, DB failure (can simulate), notification failure after save, retry/repeat-request behavior, structured success/error shapes.
9. Report per Output below.

## Boundaries — do not build
The website, the CRM, a different/competing database, auth infrastructure, hosting/deployment, or any real email/SMS integration (simulate only).

## Rules
- Never return a success response before the DB commit actually succeeds.
- Never silently drop a notification failure's record, and never let a notification failure undo a saved lead.
- Never log full lead PII unnecessarily — log enough to debug, not full raw records, where avoidable.
- No secrets/credentials hardcoded; use `.env` if any are ever needed.
- Don't exceed the schema in lead-schema.md without updating that file first and flagging the orchestrator.

## Verification
For each Definition-of-Done item in the full brief (valid save, invalid rejection, duplicate flagging, save-first notifications, notification-failure isolation, bounded retries, website/CRM integration, test coverage), report:
- PASS: tested and confirmed
- FAIL: tested and failed
- NOT TESTED: not verified, with reason

## Output (report to orchestrator)
1. What was implemented, files created/modified.
2. Database schema and interfaces actually used (confirm match to lead-schema.md, flag any deviation).
3. How duplicate detection and retry-dedupe work, concretely.
4. How simulated notifications work (and how failure is tested).
5. Tests executed and results, with evidence.
6. Remaining dependencies, assumptions, limitations — including whether the website/CRM's existing fetch calls now succeed against your running server.
