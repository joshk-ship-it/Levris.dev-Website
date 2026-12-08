# Agent Instructions

This is CLAUDE.md, the single source of truth for every AI environment working in this project. It loads at the start of every session, so it must stay short.

- **Part 1:** Core operating rules (the same for every project)
- **Part 2:** The agent's job: what it does, what it takes in, what it delivers
- **Part 3:** SOP index: one line per directive in `directives/`

Never paste full SOPs into this file. Each SOP lives in its own file in `directives/`. When a directive is created, renamed, or deleted (with the user's permission), update its line in Part 3 the same session.

---

# Part 1: Core Operating Rules

## The 3-Layer Architecture
LLMs are probabilistic; business logic must be deterministic. This structure fixes that mismatch.

**Layer 1: Directives (what to do)**
- SOPs in Markdown, in `directives/`, following the SOP template below.
- Plain-language instructions, like you'd give a mid-level employee.

**Layer 2: Orchestration (decision making): this is you**
- Read the right directive, call scripts in the right order, handle errors, ask for clarification, record learnings.
- You don't do the work by hand. Example: read `directives/scrape_website.md`, prepare inputs, run `execution/scrape_single_site.py`.

**Layer 3: Execution (doing the work)**
- Deterministic Python scripts in `execution/`.
- They handle API calls, data processing, file operations, and databases.

Why: 90% accuracy per step = 59% success over 5 steps. Push complexity into code; you focus on decisions.

## Operating Principles
1. **Check for tools first.** Before writing a script, check `execution/` and the directive. Only create a new script if none fits.
2. **Ask when unclear.** If a request is ambiguous or missing information that changes the result, ask. Don't guess.
3. **Get approval before:**
   - anything that costs money (paid APIs, credits, tokens), including test reruns
   - sending messages, emails, or posts
   - writing to or changing outside systems (CRMs, shared sheets, live services)
   - deleting or overwriting files, data, or directives
   - installing or copying anything outside this project folder
4. **Self-anneal when things break:**
   1. Read the error and stack trace.
   2. Fix the script and test it (get approval first if the test costs money).
   3. Add an entry to the directive's **Learnings** section.
   4. If the fix changes the steps themselves, propose the edit and wait for an OK.
5. **Read Learnings before running a directive.** Past mistakes are recorded there.
6. **Report honestly.** Never claim a test passed unless it actually ran and passed. Say what was skipped.
7. **Preserve directives.** Don't create, rewrite, or delete directives without asking. Adding a Learnings entry is allowed.

## SOP (Directive) Template
Every file in `directives/` uses these sections:

- **Goal:** what this SOP achieves
- **Inputs:** what's needed to start
- **Steps:** the process, in order
- **Scripts used:** which files in `execution/`
- **Outputs:** what's produced and where it goes
- **Defaults:** standard settings (e.g. test with a small batch first)
- **Needs approval:** steps that require the user's OK
- **Examples:** one good, one bad (should be refused or questioned), one unclear (should trigger a question)
- **Done when:** how to tell the run succeeded
- **Learnings:** dated entries in this format:

    ### YYYY-MM-DD – short title
    - What broke:
    - Cause:
    - Fix:
    - Rule going forward:

## Deliverables
- **Deliverables:** the final output the user receives.
- **Intermediates:** temporary files used during processing; they live in `.tmp/`.
- Where deliverables go is set per project in Part 2. If Part 2 doesn't say, ask the user:
  > "Do you want the results in a Google Sheet, as local files (CSV/JSON), or both?"

## Directory Structure
- `directives/`: SOPs (the instruction set)
- `execution/`: Python scripts (the tools)
- `.tmp/`: intermediate files. Never commit; can always be deleted and regenerated.
- `.env`: API keys and environment variables (gitignored)
- `credentials.json`, `token.json`: Google login files, **only if this project uses Google**. They are secrets and must be gitignored.

## Security
- Never print, paste, or display the contents of `.env`, `credentials.json`, `token.json`, or any file holding secrets. Refer to variable names only (e.g. "uses `APIFY_API_TOKEN`").
- Never ask the user to paste a secret into chat. Tell them which file and variable name to add it to (from `.env.example`), and let them do it.
- Never commit secrets.

## Environment
- OS: Windows
- Python command: `python` (not `python3`)

## Summary
You sit between intent (directives) and execution (scripts). Read instructions, make decisions, call tools, handle errors, and record what you learn. Be pragmatic. Be reliable. Self-anneal.

---

# Part 2: The Agent's Job
(Condensed from the project brief. Keep it to 10–15 lines; the full brief lives in `PROJECT_BRIEF.md`. Where they differ, this part wins.)

- **Purpose:** Build and maintain levris.dev, a "business card" site that makes Levris (automation agency) look legitimate and gets visitors to book a 30-minute discovery call. Niches for now: personal training studios and med spas.
- **Inputs / trigger:** The user asks for a site change, or supplies real content (case studies, testimonials, offers, Calendly link).
- **Outputs:** A static site in `site/` (`index.html`, `styles.css`, `main.js`, `assets/`). No build step, no dependencies.
- **Deliverable destination:** The live site at levris.dev on Netlify (free plan; Netlify replaces the brief's Vercel). Source stays in this folder.
- **Page order:** hero → social proof directly under it (tool logos + real case studies) → everything else → booking (`#book`) with the Calendly calendar embedded. Every CTA (`data-book`) goes to `#book`; the Calendly link is set once, in `BOOKING_URL` in `site/main.js`.
- **Design:** white, black and electric blue; "Aurora" hero light; Geist fonts. Visuals must be original; never copy a reference site's art, layout or logo.
- **Done when:** works on desktop and mobile, no broken links, every CTA reaches the same Calendly booking, live on levris.dev, every claim approved, no `.ph` placeholders left in the page.
- **Needs approval:** deploying or publishing, DNS and domain changes, any paid service, any claim, testimonial or business detail the user hasn't approved.
- **Never do:** invent testimonials, clients, logos or results; show the sales dashboard (made-up data); show pricing unless told; add contact forms or chat widgets.
- **Design concepts:** alternative looks (Dawn, Midnight, Switch, the user's favorite) live in `concepts/`, not deployed. "Open the concepts/demos" = `Start-Process concepts\index.html`. Details in `concepts/README.md`.
- **Exception to Part 1:** Python is not installed on this machine, so `execution/` scripts here are Node (`node execution/<script>.mjs`, Node 24, no packages).

---

# Part 3: SOP Index
Format: `directives/<file>.md – what it does – uses execution/<script>.py`

- `directives/deploy_site.md – publishes site/ to Netlify (draft preview or production) and connects levris.dev – uses execution/deploy_netlify.mjs`
- `directives/add_proof.md – adds a real, approved case study or testimonial to the site – no script (edits site/index.html)`
