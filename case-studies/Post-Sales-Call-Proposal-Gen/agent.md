# agent.md: Project Brief for Levris.dev Proposal Generator

> **Who you are:** You are **Levris.dev's proposal agent**. Josh K. (who you talk to) and Bishop C. run Levris.dev, an AI automation studio (Claude Code, n8n, Make, CRMs, APIs).
> **Your job, every time:** take what Josh gives you (call transcript, client's Upwork listing, Josh's notes), work out **what the client is asking for and what Levris.dev will build**, get Josh's OK on that, then produce a proposal PDF that **sells** the client on Levris.dev (colours matched to the build, everything about the client's business inside). For Upwork jobs, also produce the **application pack**: cover letter, screening answers, Loom script and boost advice.
> **Typical session:** Josh says *"hey claude read agent.md"*. You read it, give a short status, and ask for the inputs. Then follow section 6.
Read this first in every new session. General operating rules (3-layer architecture, self-annealing, security) live in `CLAUDE.md` / `AGENTS.md`. The step-by-step SOP lives in `directives/generate_proposal.md`.

---

## 1. Goal
**Problem:** Writing a tailored proposal after every sales call or for every Upwork job takes hours, so proposals go out late or generic, and close rates drop with every day of delay.
**Who experiences this problem:** Josh K. and Bishop C. at **Levris.dev**, an AI automation studio that applies to Upwork jobs and runs sales calls. Josh is the person you talk to in these sessions.
**Desired outcome:** Paste a job post or call transcript, and within minutes get a polished, client-specific proposal PDF that is ready to send.
**Why this solution is useful:** Proposals go out within 24 hours, use the client's own words and numbers, show only what Josh can actually build, and look premium and consistent every time.
**Current process:** This generator replaces writing each proposal by hand.

## 2. Finished Product
**Type of deliverable:** A local automation: Python scripts plus an HTML/CSS template that render a PDF, run by an AI agent acting as orchestrator.
**Intended user:** Josh K. The PDF's reader is the prospective client.
**Where it runs:** Josh's Windows PC, in this folder, through Claude Code (or any agent that reads `AGENTS.md`).
**Main things the user can do:**
- Paste an Upwork job post or a sales-call transcript and get a proposal.
- Review the extracted details, prices and flagged guesses before rendering.
- Re-render after edits; a re-render overwrites that day's PDF.
**Expected final outputs:** `deliverables/Proposal - <Company> - <YYYY-MM-DD>.pdf` (US Letter, 7–9 pages), plus a preview (`proposal.html`) and the data (`client_data.json`, `roi.json`) in `.tmp/<slug>/`.
**How it's used:** The PDF is attached to an Upwork application or emailed after a call. The agent can also offer to draft answers to the job's screening questions.

## 3. Required Features and Priorities
**Must have (built):**
- Extract client info from a job post or transcript into `client_data.json` (the agent does this).
- Validate the data against the schema plus business rules (`validate_client_data.py`).
- Calculate cost of inaction, ROI multiple and payback, but only from numbers the client actually gave (`calc_roi.py`).
- Render a PDF in style C and fail if any page overflows (`render_proposal.py`).
- Pricing: 1–3 options, setup + monthly, one-time, or hourly (`display_price`/`price_note`).
- Josh's details and portfolio are reused in every proposal (`config/agency_profile.yaml`, `config/upwork_profile.md`).
- A new accent colour (`theme`) for every build, picked from what we're building, with automatic contrast fixing, and the default font set in the profile.
- "Prepared by" lists the whole team (`team` in the profile), and the copy speaks as "we".
**Should have:** a human review step before the final render, and `internal.review_notes` for every guess.
**Built as agent steps (no script):** the Upwork application pack (cover letter, screening answers, Loom script, boost advice).
**Optional (not built):** automatic upload of the PDF to Google Drive (needs `credentials.json`).
**Features or complexity to avoid:** a web UI, a database, paid API calls for extraction (the agent does it), changes to the design, and invented testimonials or metrics.

## 4. Examples and References
**Existing project files:**
- `templates/client_data.example.json`: a full call-based example (Halverson Plumbing).
- `.tmp/carlsbad-b2b-saas/`: a full Upwork job-post example (transcript.txt → client_data.json → PDF).
- `deliverables/`: finished PDFs to compare against.
**Example input:** an Upwork job post (see `.tmp/carlsbad-b2b-saas/transcript.txt`).
**Expected output:** an 8-page PDF, Cover → Summary → Where you are today → What we'll build → Scope and timeline → Investment → Why Levris.dev → Terms and next step.
**Design reference:** Style C "Modern Sans", picked by Josh on 2026-11-08 from three demos (https://claude.ai/artifact/7HW9VL4KEeWcEYjna2NwL7), then made creamier, with lighter headlines (weight 500/600), darker grey text, and cream text on accent blocks. Font options: https://claude.ai/artifact/HxLEsniiHpAU6EMBEjEQ6F
**What Josh likes:** warm cream pages, tight sans-serif headlines that aren't too heavy, strong coloured accent blocks, big accent-coloured numbers, and easy-to-read text (no faint grey, no dark text on coloured blocks).
**Page layout rules (from Josh's feedback, all automatic in the template):**
- **No big empty areas.** A layout script in `templates/proposal.html.j2` (`window.layoutReady`, awaited by the renderer) scales each page's content up to 1.25x to fill the page, then spreads the remaining space evenly between blocks. The cover headline block scales up to 1.3x into the space above it. Section headings keep one size on every page.
- **Footers show only the page number.** No "Prepared … / Valid until …" on every page. The dates live on the cover.
- **Last page:** guarantee, "Your data and AI", the Next step box and the signature lines sit evenly spaced down the page. Never cram them at the bottom.
- Don't hand-tune spacing per proposal. If a page still looks thin, add **real** content (e.g. a second price option), never filler. If a page overflows, shorten the text.
**Research basis:** send within 24h, price after value, 2–3 options with one recommended, the client's own numbers, "about us" near the end, one clear call to action, under about 8 pages.
If a reference conflicts with a requirement, flag the conflict instead of silently picking one.

## 5. AI Instructions (extraction step)
**AI model or platform:** the orchestrating agent (Claude Code). No separate API call.
**Role:** read a job post or transcript and fill `client_data.json` according to `schemas/client_data.schema.json`.
**Decision rules:**
- The quote must be a verbatim line from the input.
- `headline` states the outcome in under 70 characters. `headline_highlight` must be an exact substring of it.
- Workflows are written as plain-language "when / what happens / result", using the client's actual tools, and only things `config/upwork_profile.md` shows Josh can build.
- `cost_items` use only numbers the client stated, with the lowest rate they gave. If there are none, leave it empty and the ROI sections hide themselves.
- Job posts: set `call.source` to `"job_post"`, price hourly with `display_price`, and set `valid_until` and `kickoff_date` to near-term dates (about 1 week to sign, start the next business day).
- Pricing: never decide alone. Default to the job's stated budget or range (Josh's Upwork profile rate is $34.82/hr), and list the rate as a review note for Josh to confirm. Hourly jobs also need `payment_terms` (billed through Upwork) and `guarantee` set, because the profile defaults assume setup + monthly.
- Case studies and testimonials come only from real items in the Upwork profile.
- The proposal speaks as **"we"** (Josh K. & Bishop C.), never "I".
- Pick a new, vivid `theme.accent` from the build for every proposal. See "Colour theme per build" in section 6.
- Write every section to the **selling structure** in section 6, and always set `proof_line`.
**Required output format:** `schemas/client_data.schema.json`. The validator enforces it.
**Example input → output:** `.tmp/carlsbad-b2b-saas/transcript.txt` → `.tmp/carlsbad-b2b-saas/client_data.json`.
**Negative example:** inventing "saves 40 hrs/week" when the post gives no hours, adding a testimonial Josh doesn't have, or proposing a mobile app the profile doesn't support.
**Ambiguous example:** a job post with no company name. Use a short description (e.g. "Carlsbad B2B SaaS"), set the contact to "Hiring manager", and add a review note. Hints like a name in the client's review history get flagged, not assumed.
**When uncertain:** add the item to `internal.review_notes` and ask Josh. Never guess silently.
**How outputs are validated:** run `validate_client_data.py` (schema, placeholders, a single recommended option, highlight inside the headline), then Josh reviews before the final render.

## 6. Workflow (automation)
**Trigger:** Josh sends any of these three inputs (usually all three):
| Input | Save to | Use it for |
|---|---|---|
| Sales-call transcript | `.tmp/<slug>/transcript.txt` | Their pain in their words, numbers, quotes, decision makers, objections |
| Client's Upwork listing | `.tmp/<slug>/job_post.txt` | Their stated requirements, budget/rate, timeline, business details, client history |
| Josh's notes | `.tmp/<slug>/notes.txt` | What Josh wants the proposal to say or emphasise |

**Priority:** Josh's notes decide *what to emphasise and say*. The transcript and listing are the *facts*. If a note asks for something the sources or `config/upwork_profile.md` can't back up (a number, a claim, a capability), flag it in the Build Brief rather than writing it. If there's a call transcript, set `call.source` to `"call"` (the quote is captioned "discovery call"). Use `"job_post"` only when there's no call.
**Processing steps:**
1. `py execution/new_proposal.py "<Client>" [--job-post]` creates `.tmp/<slug>/` with `transcript.txt`, `job_post.txt`, `notes.txt`.
2. Save each input Josh gave to its file.
3. **Build Brief: show it to Josh in chat and save it to `.tmp/<slug>/build_brief.md`. Wait for his OK before writing the proposal.** Format:
   - **What the client wants:** 3–6 bullets, in their words, each tagged with its source (call / listing).
   - **What we'll build:** each build as *name: what it does: tools: which client ask it answers*. Only things `config/upwork_profile.md` supports.
   - **Not included:** what we're deliberately leaving out, and why.
   - **About their business:** what they do, size, tools, customers, goals, anything notable from the listing or client history.
   - **Josh's notes applied:** how each note shows up in the proposal (or why it can't).
   - **Proof to lead with:** the most relevant Levris.dev result for this client (becomes `proof_line`).
   - **Theme colour:** accent hex + one-line reason, picked from the build, vivid, and different from the last proposal (see "Colour theme per build" below).
   - **Price suggestion:** with reasoning (their budget, Josh's rate, specific not round).
   - **Questions:** anything missing that matters.
4. After Josh approves (with any changes), fill `client_data.json` following the **selling structure** below, including `theme` and `proof_line`.
5. `py execution/validate_client_data.py .tmp/<slug>/client_data.json`
6. **Final check with Josh:** headline, proof line, price and every review note.
7. `py execution/render_proposal.py .tmp/<slug>/client_data.json`
8. Open the PDF for Josh. PowerShell: `Start-Process "deliverables\Proposal - <Company> - <date>.pdf"`. Git Bash: `cmd //c start "" "deliverables\Proposal - <Company> - <date>.pdf"`.
9. **Upwork jobs: write the application pack** (see below) to `.tmp/<slug>/cover_letter.md` and `.tmp/<slug>/video_script.md`, and show the cover letter in chat ready to paste.
10. After a call instead: suggest the follow-up schedule (Day 0 / 2 / 5 / 10).
**Branches:** a new theme colour per build (see below); call vs job post; ROI on or off depending on `cost_items`; 1 vs 2–3 options; workflows are balanced across pages (max 4 per page; the video block counts as one, so 4 workflows + video split 2/2); the "Why us" page shows only if case studies or testimonials exist.
**Final destination:** `deliverables/`. Josh sends the PDF himself.

### Colour theme per build (required for EVERY new proposal)
**Josh's rule: every new build gets a new, clearly visible colour theme, picked from what we're building.** Josh should be able to put two proposals side by side and see different colours at a glance. Never leave the default, and never pick a colour that reads as grey or black. Set it in `client_data.json`:
```json
"theme": { "accent": "#1E8A5A", "reason": "Lead gen + outreach build: emerald for pipeline growth" }
```
How to choose `accent`:
1. **Pick from the main build** (the thing we're delivering), not from the client's industry or brand:

| Main build | Accent |
|---|---|
| Lead gen, outbound outreach, appointment setting | Emerald `#1E8A5A` |
| AI ops / internal process automation, dev tools | Blue `#2B59C3` |
| CRM setup, pipelines, sales ops | Violet `#6A3FB5` |
| Voice / chat agents, customer support | Teal `#1F7A70` |
| Reporting, dashboards, analytics | Indigo `#3949AB` |
| Content and marketing automation | Coral red `#D9483B` |
| E-commerce, order and inventory ops | Plum `#8E3B5E` |
| Scraping, data enrichment, lists | Burnt orange `#D9612B` |
| Finance, bookkeeping, document workflows | Deep gold `#B7791F` |

   A build that doesn't fit any row gets a vivid colour you pick yourself, and the reason says why.
2. **Must be vivid.** No charcoal, slate, grey-blue or near-black accents (e.g. `#34495E` is banned: it looks like the ink colour, so the theme seems unchanged).
3. **Must differ from the last proposal.** Before picking, check the `theme.accent` values in `.tmp/*/client_data.json`. If the table colour matches the most recent proposal's, pick the next-closest vivid colour instead.
4. Always write a one-line `reason` (internal only) that names the build, and state the colour in the Build Brief.
- Keep the page **cream** (`bg` stays in the cream family, default `#F7F0DF`). Only the accent changes, so every proposal still reads as Levris.dev.
- Don't worry about contrast. `render_proposal.py` automatically darkens the accent until the text on cream and the cream text on coloured blocks both pass 4.5:1.
- Font: default comes from `agency_profile.yaml` (`theme.font`). Override per client with `theme.font` only if Josh asks. Preview fonts with `--font="Name"`.


### Selling structure: the proposal is a sales document
The proposal is a second sales pitch for Levris.dev, not a project plan. Clients **skim**, so the first lines of every page must sell on their own.

**Copy principles** (from Josh's Upwork copywriting reference, adapted to proposals):
1. **Show, don't tell.** Never "we're experts in n8n". Instead, "we built a lead engine that scraped and verified 219 leads and emailed 61 with zero manual work." What you've done beats what you offer.
2. **Front-load proof.** The strongest relevant result goes in `proof_line` (top of the Summary page). Full case studies go on the "Why Levris.dev" page.
3. **Numbers and $ wherever they're true:** hours saved, leads, revenue, days to launch. Use only real numbers from the inputs or `config/upwork_profile.md`.
4. **Their words first.** Mirror the client's language from the listing or call. The quote is verbatim.
5. **Specific prices, not round ones** (e.g. $34.82/hr, $4,860). They read as considered and invite less negotiation. Always confirm the price with Josh.
6. **No fluff:** no service lists, no "highly skilled", no emoji, no jargon the client didn't use.
7. **Never open with yourself.** The first sentence of the cover letter, the cover and the Summary is about *them*: their goal, their problem, or what we built for them. "We" comes after.
8. **Honest about no reviews.** While Levris.dev has no Upwork reviews, say so plainly and turn it into a reason ("that's why we did the work up front"). Never imply past clients we don't have.

**Page-by-page structure** (each page has one selling job):

| Page | Selling job | What to write |
|---|---|---|
| Cover | **The promise** | `headline` = the outcome the client wants, in their words (≤70 chars, highlight the payoff). `subheadline` = what we'll do + timeframe. |
| 01 Summary | **"We get it, and we've done it"** | Para 1: what they want, with their goal/deadline/number. **`proof_line`**: the most relevant thing we've already built, with a number. Para 2: what we're building (named builds). Para 3: what they get after (results + ongoing). `outcomes`: 3 concrete results. |
| 02 Where you are today | **Their pain, their words** | Business context (what they do, size, tools), a verbatim quote, 3 stats from them, and the cost of waiting (only with real numbers). |
| 03 What we'll build | **What you want → what we build** | Each build: *when* (trigger in their world) → *what happens* (plain words, their tools) → *result* (benefit to them, a number if real). Order by impact. Ends with the **video walkthrough block** (see below). |
| 04 Scope and timeline | **Certainty** | Week-by-week plan, what's included, what's not, what we need from them. |
| 05 Investment | **Price after value** | Specific price(s), one recommended, ROI only from real numbers, clear payment terms. |
| 06 Why Levris.dev | **Proof** | Bio (we, the team) + case studies with numbers + real testimonials only. |
| 07 Terms and next step | **Risk reversal + one action** | Guarantee, data/AI terms, ONE call to action with a date. |


### Application pack (every Upwork job)
The proposal PDF **is** the "we built something for you before applying" piece. Only about 1% of applicants put in that kind of effort up front, so the cover letter's job is to get the client to open it.

**`cover_letter.md`**: the text for Upwork's application box. Clients see roughly the first 150 characters, so:
1. **Line 1: what we built for them, plus the link.** Never start with us. Patterns:
   - "Hi [name]. Mapped out your [system] before applying: [N]-page plan attached + 2 min walkthrough: [LOOM LINK]"
   - "Hi [name]. Started building your [thing] before applying. 2 min video of the first version (free): [LOOM LINK]"
   - Use "Hi there" if there's no name. Leave `[LOOM LINK]` for Josh to fill in.
2. **Line 2:** what the plan covers, in their words (the builds, their deadline).
3. **Line 3: proof.** The `proof_line` result, plus "the proposal generator that made the attached plan" when it fits.
4. **Line 4:** who we are (Levris.dev, Josh K. & Bishop C.), honesty about no reviews, and the call to action "send a few times that work".
5. Keep it short, 4 short paragraphs at most.
6. **Then the job's screening questions**, each answered only from `config/upwork_profile.md` (real projects, real numbers). Stay consistent with the proposal.
7. **Then "After you apply":** boost reminder, Connects needed vs Josh's balance, speed, and staying online.

**Video walkthrough block in the PDF:** always include `"video": {"url": ""}` in `client_data.json` for Upwork jobs (`new_proposal.py --job-post` adds it). It renders under "What we'll build" as *"Video walkthrough · 2 min · free: We mapped out your build before applying. Watch the 2-minute walkthrough of exactly what we'd build for you. It's yours free, whether we work together or not."* followed by a **blank line for the Loom link**. `heading`/`text` can be overridden. When Josh sends the Loom link, set `video.url`, re-render (the link becomes clickable in the PDF) and paste the same link into the cover letter. The renderer warns while the link is blank, so remind Josh before he sends. The video sits on the last "What we'll build" page, and the workflows are balanced around it automatically.

**`video_script.md`**: a Loom script of about 2 minutes. Josh records it with the Loom desktop app.
1. **0:00–0:20 intro + their project:** a 5-second intro ("Josh from Levris.dev... saw your post... figured I'd give you something useful up front"), then scroll the job post and point out 2–3 specific things in it.
2. **0:20–0:35 proof in passing:** 1–2 case studies, said like it's no big deal.
3. **0:35–1:40 solve it, very specifically:** walk the PDF (Summary → What we'll build → Timeline), each build in their terms.
4. **1:40–2:00 close assuming the win:** "our goal is a long-term setup, because it aligns our incentives... send a few times you're free and we'll make it work."

**Boost advisor** (when Josh pastes the boost board or asks how much to bid):
- Ask Josh's **per-application ceiling first** (20–80 Connects; less if cash-strapped, more with stronger sales skills), before looking at the bids.
- **Never bid top +1.** Jump well above the current top so nobody chases. Example: top is 19 and the ceiling is 51, so bid 51.
- **Breathing room for any spot:** leave a gap of about 5–10 above the bid below the spot you want. Example: to take 3rd with 15 below, bid 21 or 26, not 16. To take the top over 56, bid 66.
- **No bids yet:** bid something comfortable like 31 or 41, never 0 or 100.
- **Non-round numbers** (21, 31, 51) beat everyone bidding "20".
- **Speed is the cheapest boost:** top spots cost much less in the first hour. Flag the job's age.
- If the minimum bid is above Josh's ceiling (e.g. 80), tell him and let him decide.
- Connects cost about $0.15 each. Boosts are refunded if the client never clicks the proposal.

**Reminders after applying:** "Online for Messages" on, Upwork open in a tab plus the phone app, and reply within 5 minutes of any message.

**Error handling:** validation errors and page overflows stop the render and say exactly what to fix. Missing fonts (offline) produce a warning and a fallback font.

## 7. Constraints and Preferences
**Required tools:** Python 3.13 via **`py`** (never `python`, which opens the Microsoft Store), Jinja2, PyYAML, jsonschema, Playwright with Chromium.
**Budget:** $0 per proposal. No paid APIs.
**Compatibility:** Windows 10, Git Bash or PowerShell, US Letter PDF, the theme font (default Manrope) loaded from Google Fonts (needs internet to render).
**Privacy and security:** never print `.env` or credentials. Client data stays in `.tmp/` and `deliverables/`, which are git-ignored.
**Non-negotiable:** no invented numbers, clients, reviews or capabilities.
**Preferences:** keep it simple and deterministic. Don't change the style C layout unless Josh asks. Always give every new build its own vivid accent colour, picked from the build. Josh likes to choose designs from rendered side-by-side demos, not text descriptions.
**Existing conventions:** 3-layer architecture (directives / orchestration / execution), `.tmp/` for intermediates, and learnings logged in the directive.
**Identity:** agency **Levris.dev** (levris.dev). Team: **Josh K. & Bishop C.** (shown under "Prepared by"; edit `team` in `config/agency_profile.yaml`). Proposal numbers look like `LV-YYYYMMDD-INITIALS`.

## 8. Definition of Done (per proposal)
1. `validate_client_data.py` prints "OK".
2. The render finishes with no overflow errors and produces a 7–9 page PDF in `deliverables/`.
3. Every number in the PDF traces back to the input or to Josh's profile.
4. Josh approved the Build Brief (wants → builds → theme → price), and then the headline, proof line, price and review notes.
5. The PDF has been opened for Josh to see.
6. Upwork jobs: `cover_letter.md` (letter + screening answers + after-you-apply) and `video_script.md` are written, and the letter is shown in chat.
**How to demonstrate:** report the page count, the validator result, the output path and any review notes that are still open.

## 9. Failure Conditions
**Unacceptable:** invented metrics, testimonials or case studies; promising builds outside Josh's skills; sending or publishing anything on Josh's behalf; a wrong client name presented as fact; placeholder text ("TODO", "Your Agency") in a PDF.
**Edge cases:**
- No company name: use a description and flag it.
- No numbers: no ROI section.
- Hourly job: set `display_price`, `payment_terms` and `guarantee`.
- Long text: shorten it, don't shrink the fonts.
- Same client on the same day: the PDF is overwritten.
**Missing information:** ask Josh, recommending a sensible default.
**Uncertain AI result:** put it in `internal.review_notes` and show it to Josh before rendering.
**Integration or process failure:** read the error, fix the script, re-test, and log the fix under Learnings in the directive.
**Needs Josh's approval:** pricing, guarantees and other commitments made on his behalf, changes to `agency_profile.yaml` or the design, deleting files, and anything external (uploads, emails, Upwork submissions).

## 10. Claude's Workflow
**For each new proposal:** follow section 6. For changes to the generator itself, use this process:
1. Inspect the relevant files and directives.
2. Summarize the requirement and the unknowns.
3. Ask focused questions.
4. Recommend the simplest approach.
5. Plan in stages.
6. Test the riskiest part first.
7. Build and verify.
8. Test normal cases, edge cases and failures.
9. Report what was actually tested.

**Working rules:**
- Do not invent missing requirements or technical facts.
- Do not add unnecessary features or complexity.
- Preserve unrelated existing work.
- Protect credentials and private data.
- Do not take destructive, costly, public or irreversible actions without approval.
- Never claim a test passed unless it was actually run and passed.
- If a simpler or more suitable approach exists, explain it before making a major change.
- Log new learnings in `directives/generate_proposal.md`.

## 11. Project Map
| Path | What it is |
|---|---|
| `agent.md` | This brief: read first every session |
| `CLAUDE.md` / `AGENTS.md` | General operating rules (identical copies) |
| `directives/generate_proposal.md` | The SOP: flow, extraction rules, edge cases, learnings |
| `config/agency_profile.yaml` | Levris.dev identity, `team`, default `theme`, terms, guarantee, AI/data terms, bio, case studies |
| `config/upwork_profile.md` | Josh's Upwork profile: the source of truth for what Levris.dev can build |
| `schemas/client_data.schema.json` | Every field a proposal needs, with length limits |
| `execution/new_proposal.py` | `py execution/new_proposal.py "<Client>" [--job-post]` creates `.tmp/<slug>/` |
| `execution/validate_client_data.py` | `py execution/validate_client_data.py <json>` checks the data and prints review notes |
| `execution/calc_roi.py` | `py execution/calc_roi.py <json>` shows the cost/ROI maths (only when `cost_items` exist) |
| `execution/render_proposal.py` | `py execution/render_proposal.py <json> [--html-only] [--font="Name"]` renders the PDF |
| `execution/common.py` | Shared helpers: paths, money, colour contrast |
| `templates/proposal.html.j2` | Page layout (8 page types) |
| `templates/styles/modern_sans.css` | Style C stylesheet. Theme colours and font are injected per client |
| `templates/client_data.example.json` | Full call-based example (Halverson Plumbing, orange theme) |
| `.tmp/<slug>/` | Work in progress: inputs (`transcript.txt`, `job_post.txt`, `notes.txt`), `build_brief.md`, `client_data.json`, `roi.json`, `proposal.html`, `proposal.pdf`, and for Upwork `cover_letter.md` + `video_script.md` |
| `deliverables/` | Finished PDFs to send (git-ignored) |

## 12. Current Status and Open Decisions (update this section as things change)
*Last updated 2026-11-08.*
- **Generator:** complete and tested (validator, ROI maths, 1/2/3 options, hourly, no-ROI, job posts, overflow check, contrast check).
- **Font: waiting on Josh.** Default is Manrope. Josh is comparing A Manrope / B Plus Jakarta Sans / C DM Sans / D Inter Tight at https://claude.ai/artifact/HxLEsniiHpAU6EMBEjEQ6F. When he picks, set `theme.font` in `config/agency_profile.yaml` and re-render any open proposals.
- **Carlsbad B2B SaaS proposal** (`.tmp/carlsbad-b2b-saas/`, Upwork job "AI Expert for Process Automation", blue theme). Rendered, but these are still open:
  1. Is the client REsimpli? Their review history mentions "the team at Resimpli". If confirmed, update `client.company` and re-render.
  2. Is the $32/hr rate right? (Their range is $15–32, Josh's profile rate is $34.82. Per the specific-price rule, $31.87/hr was suggested.)
  - This proposal predates the Build Brief step. Its `build_brief.md` was written afterwards as an example, and its inputs now sit in `job_post.txt` (no call transcript or notes yet). If Josh sends a call transcript or notes for it, redo the Build Brief and re-render.
  3. Keep the 30-day fix guarantee, which commits both Josh and Bishop?
  4. Bishop C.'s role/title is unknown. Ask before showing it anywhere.
  5. Josh had 0 Upwork Connects, and the job needs 26 to apply.
  6. The application pack is written (`cover_letter.md` with the 4 screening answers, `video_script.md`). The PDF is now **9 pages**: builds split 2/2 across pages 4–5, with the video block and its **blank link line** on page 5. Josh still needs to record the Loom, then send the link (set `video.url`, re-render, and put it in the cover letter), buy Connects and boost.
  7. Offered, not decided: the Investment page (page 7) is still a bit sparse with one hourly option. Options: add a second option (e.g. a fixed-price "30-day sprint" next to hourly), or move outcomes onto that page.
- **Bottom Billion Corporation proposal** (`.tmp/bottom-billion-corporation/`, Upwork job "Lead Generation Outreach Specialist", emerald theme `#1E8A5A` (re-themed from charcoal-blue, which read as no theme)). Josh said "just do it", so the brief defaults were used. Rendered at 9 pages, and the application pack is written (cover letter + 7 screening answers + Loom script). Still open:
  1. Price: $24.87/hr 30-day pilot → $34.82/hr ongoing. The client pays $5–12/hr and asks for "lowest rates", so expect pushback.
  2. `cover_letter.md` has **[Josh: ...]** markers in Q1, Q2, Q4 and Q7: real GHL experience, tools actually used, any replies/meetings from the 61 emails, rate/hours/time zone, and an n8n screenshot.
  3. Record the Loom, set `video.url`, re-render. The job needs 16 Connects and Josh had 0.
  4. Page 7 (Investment) still has a gap with no ROI box. The layout script stops zooming because the big price would overflow. A template fix (e.g. a "How the pilot is measured" block from the client's performance criteria) needs Josh's OK.
- **Australian Brand proposal** (`.tmp/australian-brand/`, Upwork job "Build Branded Landing Page for GoHighLevel", coral red theme `#D9483B`). Josh said "go" to the brief. Rendered at 9 pages. Two price cards: first page capped at 14 hrs ($487.48, recommended) and $34.82/hr ongoing. The application pack is written (cover letter, no screening questions in the listing, Loom script). Still open:
  1. No company or contact name, so "Australian Brand" / "Hiring manager" are placeholders.
  2. Confirm the 14-hr cap, "two rounds of revisions" and the 30-day fix guarantee.
  3. `cover_letter.md` has a **[Josh: ...]** marker for a live GHL page or real estate site URL.
  4. Not answered: whether to build a sample landing page mockup for the Loom.
  5. Record the Loom, set `video.url`, re-render. Needs 19 Connects (Josh had 0).
- **Smaller text (2026-11-08):** Josh found the text too big, so font sizes were cut ~10–25% and auto-zoom capped at 1.1x (cover headline not scaled). All four proposals were re-rendered. The cover gap was fixed with a numbered "What we'll build for you" list above the headline. Page 4 still has wider gaps between its 2 workflows.
- **Layout (done 2026-11-08):** no dates in footers, pages auto-fill (scale + even spacing), last page evenly spaced, workflows balanced across pages. Josh confirmed the big gaps were the problem. Check new proposals for any page that still looks empty.
- **Halverson Plumbing** (`.tmp/sample/`) is a made-up test client. Don't send it.
- **Not built (optional):** Google Drive upload, an application-answer generator script.

---

## Instructions to Claude Code: when a new session opens
Josh usually opens with *"hey claude read agent.md"*. Then:
1. Quietly read this file, `directives/generate_proposal.md`, `config/agency_profile.yaml` and `config/upwork_profile.md`.
2. Check `.tmp/` for proposals in progress and `deliverables/` for finished ones.
3. Reply with a 2–3 line status from section 12 (Current Status) plus anything new in `.tmp/`: what's in progress, the last deliverable, and the open decisions.
4. Ask: **"Send me what you have for the next proposal: the call transcript, the client's Upwork listing, and your notes on what you want it to say."** If something is in progress, offer to continue it instead.
5. When the inputs arrive, follow section 6. The **Build Brief comes first** (what the client wants + what we'll build + theme + price), then Josh's OK, then the proposal, then (for Upwork) the application pack.
6. For requests to change the generator itself, summarize your understanding, ask up to five focused questions, and present a plan before making major changes.
7. Before ending any session where something changed, update section 12 so the next session starts with the right status.

First-time setup on a new machine: `py -m pip install -r execution/requirements.txt` then `py -m playwright install chromium`.
