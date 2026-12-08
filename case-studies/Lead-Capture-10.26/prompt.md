# prompt.md — Lead-Capture-10.26 build spec

This is where the specific build for the current client/run goes — CLAUDE.md / AGENTS.md hold the operating rules that stay the same across every client instance; this file holds what changes per build. Read CLAUDE.md first, then fill in / read this.

## Client / run
Real estate agent — Adam Rapoport (adamrapoport.com). Build from scratch, no third-party CRM/prebuilt lead tools.

## Problem
No existing lead-capture system: needs a public website that converts buyer/seller interest into captured, routed leads, built entirely in-house (custom website + custom backend/CRM), not on an off-the-shelf platform.

## Goal
This helps Adam Rapoport capture buyer/seller inquiries from his website so they're reliably recorded, routed, and followed up on without manual tracking.

## Platform / stack
Confirmed 2026-10-25, fully custom, no CRM/builder:
- Frontend: static HTML/CSS/vanilla JS (`website/`).
- Backend/lead-processing: Python FastAPI (`execution/api/`) — not yet built, needs its own subagent.
- Storage: SQLite (`data/leads.db`) standing in for a real CRM — this build is a demo on fake/demo content, no real money spent, nothing goes live publicly.
- Shared API contract/data schema: `references/lead-schema.md` (v1 draft, set by orchestrator to unblock website-developer).

## Expected output
Multi-component system, one subagent per component — **all three built, integrated, and verified working together end-to-end:**
- Public website (Home, Credentials, About Me, Testimonials, Lead Inquiry) — complete: dark theme (AgentVet/Codesync-inspired), real content throughout (Adam's real bio, all 9 real testimonials in an auto-flowing hover-reactive marquee, real contact info), form integration verified end-to-end. See `.claude/agents/website-developer.md`.
- Mini-CRM (Dashboard, All Leads, Follow-ups, Settings, Lead Details) — complete: dark Effix-inspired theme, same shared token system as the website, functionally unchanged (already fully tested). See `.claude/agents/crm-developer.md`.
- Lead-processing backend (`execution/api/`) — complete: validation, email normalization, duplicate detection, 60s retry-dedupe, save-first simulated notifications, bounded retries. See `.claude/agents/backend-developer.md`.
- Notifications — simulated only, owned by the backend subagent (no real email/SMS for this demo).
- **Orchestrator integration**: added a `/crm` static mount to `execution/api/main.py` so all three run as one connected app locally; personally ran the full stack through a real browser and confirmed the complete flow (submit → saved → appears in CRM → status/notes/follow-up → duplicate flagging → delete → refresh-persistence → mobile layout). Found and fixed one real bug in this process (CRM not refreshing "Last updated" after a status/follow-up change). 29/29 automated tests pass (17 backend unit + 12 orchestrator integration).

## Inputs / sources
- Agent bio/credentials/testimonials content: https://adamrapoport.com/ (factual only, no fabrication).
- Visual design references (main site + lead-inquiry section): **not yet supplied** — required before website-developer can finalize visual design.
- Lead inquiry form fields: name, email, phone, inquiry type (buy/sell), property of interest (if applicable), message — draft only, needs confirmation as the shared data schema before any subagent builds against it.

## Definition of Done (this run)
- [ ] Website live with all 5 sections, matching approved visual references, factual content only.
- [ ] Lead inquiry form submits into a real (not stubbed) lead-processing interface with true success/failure states.
- [ ] Each subagent's component integrates on the agreed data schema/API with no competing data models.

## Notes
- Orchestration model: see CLAUDE.md section 8. Each subagent's raw brief lives in `subagents/subagent.md-[role]`; invokable definitions live in `.claude/agents/<role>.md`.
- Open blockers: (1) visual references for main site + lead inquiry still not supplied, (2) CRM dashboard screenshot referenced in the crm-developer brief also not supplied. Both subagents build structure/content/functionality now against written descriptions and restyle once references arrive. Tech stack and lead schema/API contract (v2, now covers CRM too) are resolved — see `references/lead-schema.md`.
- Demo context: entire build is a demo on fake/demo content — no real money spent, nothing goes live publicly. Factual-accuracy rules for the agent's real credentials/testimonials (sourced from adamrapoport.com) still apply as-is.
