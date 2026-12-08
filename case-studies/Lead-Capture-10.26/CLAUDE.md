# CLAUDE.md — Lead-Capture-10.26

This is the single source of truth for operating rules and architecture on this project — any agent working here reads this file for its SOP.

## 1. Critical Rules
- Work only inside this project folder (`Lead-Capture-10.26`).
- Never delete or modify files outside the workspace.
- Keep credentials in `.env`; never print or hardcode them.
- Ask permission before spending money, publishing, sending messages, deploying, or deleting data.
- Never add features outside the approved scope.
- Ask questions when requirements are unclear.
- Never claim completion without verification evidence.
- Do not modify this file's rules (sections 1, 5–10) without approval — but do keep it updated with new lessons (section 11) and references as the build evolves.

## 2. Project Objective
Project: Lead-Capture-10.26 — a reusable, parameterized lead-capture template for multiple client businesses.

The specific build for the current client/run — the exact problem, platform choice, inputs, and expected output — lives in **`prompt.md`**, not in this file. Read `prompt.md` before starting any work. This file (CLAUDE.md) holds the operating rules and architecture that stay constant across every client instance; `prompt.md` holds what changes per build.

Conceptual anchor (so decisions stay oriented even before `prompt.md` is filled in): a lead-capture system catches a lead's contact info the instant they show interest (form fill, ad click, call, text, etc.), standardizes it, routes it into one central CRM, fires an instant auto-response + internal alert, and hands off to follow-up — the "front door" stage of a Capture → Qualify → Nurture → Convert pipeline. Because this is a reusable template, build it so client-specific values (business name, forms, CRM pipeline IDs, messaging copy, etc.) are parameters/config, not hardcoded — see `prompt.md` for which client values are in play for the current run.

## 3. Definition of Done
Defined per run in `prompt.md`. At minimum, every run must satisfy:
- [ ] Works for the specific client/business detailed in `prompt.md`.
- [ ] Reusable: client-specific values are isolated as config/parameters, not hardcoded into scripts or directives.
- [ ] Verified with real evidence (see section 6), not just "looks right."

Failure conditions: hardcoding a single client's details into shared logic; claiming completion without verification evidence; silently expanding scope beyond what `prompt.md` approved.

## 4. Project Files
- `prompt.md` — the current build's specific objective, scope, and deliverable (fill this in per client/run).
- `directives/` — SOPs in Markdown: the instruction set (Layer 1, see section 5 architecture). Living documents — update as lessons are learned, but never create or overwrite one without asking unless explicitly told to.
- `execution/` — deterministic Python scripts (Layer 3): the reliable, testable, fast tools that do the actual work (API calls, data processing, file/DB operations).
- `.tmp/` — all intermediate files (scraped data, temp exports, dossiers). Never commit; always regenerated. Safe to delete at any time.
- `references/` — examples, designs, API documentation.
- `tests/` — automated verification for `execution/` scripts.
- `plan.md` — approved implementation plan (created per non-trivial task, see section 5 — needs approval before major implementation).
- `progress.md` — completed stages and next steps.
- `.claude/agents/` — specialized subagents, when used.
- `subagents/` — raw subagent briefs for this build, one per role, named `subagent.md-[role]` (see section 8).
- `website/` — the static frontend deliverable (website-developer subagent).
- `crm/` — the static mini-CRM deliverable (crm-developer subagent).
- `data/` — deliverable data stores for this demo build (e.g. `leads.db`) — not `.tmp/`, since this is the data of record, not a regenerable intermediate. Git-ignored (contains lead PII).
- `.env` — environment variables and API keys. Never printed, never hardcoded, never committed.
- `credentials.json`, `token.json` — OAuth credentials, created when a given integration needs them. Required files for those integrations; always in `.gitignore`.

Read only the files relevant to the current task.

## 5. The 3-Layer Architecture

This system separates concerns because LLMs are probabilistic but most business logic needs to be deterministic and consistent. Push complexity into code; keep the model focused on decision-making.

**Layer 1 — Directive (what to do):** SOPs written in Markdown, in `directives/`. Define goals, inputs, which execution scripts to use, outputs, and edge cases. Natural-language instructions, like you'd give a mid-level employee.

**Layer 2 — Orchestration (decision-making):** This is the AI agent's job: intelligent routing. Read the relevant directive, call execution scripts in the right order, handle errors, ask for clarification, update directives with learnings. The agent is the glue between intent and execution — e.g. it doesn't scrape a website itself, it reads `directives/scrape_website.md`, works out inputs/outputs, and runs `execution/scrape_single_site.py`.

**Layer 3 — Execution (doing the work):** Deterministic Python scripts in `execution/`. Handle API calls, data processing, file operations, database interactions. Reliable, testable, fast — use scripts instead of manual work.

Why this works: if the agent does everything itself freeform, errors compound (90% accuracy per step = 59% success over 5 steps). Pushing complexity into deterministic code fixes that.

**Deliverables vs. intermediates:** Deliverables are the real outputs the client/user can access (Google Sheets, Slides, CRM records, etc. — wherever the live system actually lives). Intermediates are temporary processing files and belong in `.tmp/` only. Everything in `.tmp/` can be deleted and regenerated; deliverables live in the actual cloud/CRM service, not as local files.

## 6. Required Development Process
For non-trivial work in this project, follow this sequence:

1. Understand the problem and definition of done (read `prompt.md` + section 3).
2. Review available references and real sample data (`references/`).
3. Research up to 3 suitable approaches.
4. Ask up to 5 clarifying questions if necessary.
5. Create `plan.md` and identify unnecessary scope.
6. Wait for approval before major implementation.
7. Prove the riskiest requirement first.
8. Build in small, independently testable stages.
9. Verify each stage with real evidence.
10. Request independent review when appropriate.
11. Test security and important edge cases.
12. Update `progress.md` and report results.

Before writing a new script, check `execution/` per the relevant directive — only create a new script if none exists for the job.

## 7. Task → Do → Verify
Every implementation follows:

**TASK:** Define the exact requested outcome.

**DO:** Implement only the approved functionality.

**VERIFY:**
- Run relevant tests.
- Compare output against references.
- Inspect actual behavior.
- Fix confirmed problems.
- Repeat until acceptance criteria pass.

Report PASS, FAIL, or NOT TESTED with evidence.

## 8. Subagents
**Orchestrator role (this build):** for this build, the primary agent acts as the orchestrator of multiple specialized subagents — one per build component (e.g. website, CRM, backend). Each subagent's brief is archived in `subagents/` as `subagent.md-[role]` (the raw prompt as given), and mirrored as a harness-invokable definition in `.claude/agents/<role>.md` (with proper frontmatter: `name`, `description`, `tools`, `model`) that the orchestrator dispatches via the Agent tool. The orchestrator is responsible for coordinating subagents, keeping their work within their assigned brief, and ensuring their outputs integrate correctly with the rest of the project — all per the rules below and the wider rules in this file.

The orchestrator's own expanded role brief for this build (stack selection, shared architecture, integration/testing responsibility) is archived at `references/main-agent-brief.md` — not under `subagents/`, since it describes the orchestrator itself and is never dispatched via the Agent tool. Key standing rule from it: **do not assume a component works merely because its subagent reports completion — inspect the code, run it, and test actual end-to-end behavior before calling anything done.**

Use subagents when:
- Research would consume significant context.
- Independent review would improve reliability.
- Tasks can be safely performed in parallel.

Start with one agent. Add a fresh verifier before adding more workers. Avoid unnecessary multi-agent complexity.

For parallel work: assign non-overlapping responsibilities, prevent simultaneous edits to shared files, and return concise findings to the main agent.

(Reusable Claude Skills are not set up for this project yet — use `directives/` + `execution/` for repeatable procedures in the meantime.)

## 9. Context and Cost Management
- Keep instructions concise.
- Load detailed references only when needed.
- Prefer scripts for exact, repeatable operations.
- Use cost-effective models for routine research.
- Reserve stronger models for difficult decisions.
- Test small before running expensive batches.
- Stop and report repeated tool failures.

## 10. Self-Annealing
Errors are learning opportunities. When something breaks:

1. Read the error message and stack trace; identify the root cause.
2. Fix the script (unless the fix requires paid tokens/credits — check with the user first) and test it again.
3. Verify the fix actually works.
4. Update the relevant directive with what was learned (API limits, timing, edge cases) — write it as a specific, positive instruction.
5. Review lessons for duplicates or contradictions.
6. Record a reusable lesson in section 11 below if it's likely to recur.

Example: hit an API rate limit → look into the API → find a batch endpoint → rewrite the script to use it → test → update the directive. The system is now stronger.

## 11. Communication
Keep responses concise and specific.

After each stage, report:
- Completed
- Verification evidence
- Failed or untested items
- Next step
- Decisions requiring approval

## 12. Lessons Learned
(Add verified, reusable lessons here as they're discovered.)
