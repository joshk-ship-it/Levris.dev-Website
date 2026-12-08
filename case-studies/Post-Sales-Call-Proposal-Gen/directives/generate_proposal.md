# Directive: Generate a Post-Sales-Call AI Automation Proposal

## Goal
Turn a sales call (transcript or notes) into a polished, client-specific AI automation proposal PDF in the "Modern Sans, warm cream" style. Send it within 24 hours of the call: every day of delay lowers the close rate.

## Inputs
| Input | Where | Who |
|---|---|---|
| Call transcript or notes | `.tmp/<client-slug>/transcript.txt` | User pastes it |
| Agency info (name, contact, terms, case studies) | `config/agency_profile.yaml` | User, filled in once |
| Pricing for this client | Asked from the user if it isn't in the transcript | User |
| **Or:** a job post (e.g. Upwork) instead of a call | `.tmp/<client-slug>/transcript.txt` (paste the job post there) | User |
| User's Upwork profile (services, skills, portfolio) | `config/upwork_profile.md` | User, saved once, updated when it changes |

### Job-post input (Upwork)
When the input is a job post rather than a call:
- Set `call.source` to `"job_post"`, `call.date` to the date it was posted or received, and `call.job_url` if one was given. The quote caption then reads "job post", and the cost note reads "from your job post".
- Use the client's name or company from the post. If the post has none, use a short description of the business (e.g. "E-commerce skincare brand") as `client.company` and "Hiring manager" as `client.contact_name`, and add a `review_notes` entry saying so.
- The quote must be a verbatim line from the job post.
- **What we'll build** comes from the job's requirements, delivered with the services, tools and stack in `config/upwork_profile.md`. Only propose things the profile shows the user can build.
- **Why Levris.dev:** fill `about.case_studies` / `about.testimonials` in the profile only from real items in the Upwork profile (portfolio projects, job-success results, client reviews). Never invent them.
- Job posts rarely give numbers, so `cost_items` are often empty. Use only figures stated in the post (budget, volumes, hours), otherwise leave them out. The proposal then renders without the ROI sections.
- Price from the job's budget or rate if it's stated. Otherwise ask the user.

## Tools (execution/)
| Script | What it does |
|---|---|
| `new_proposal.py "<Company>"` | Creates `.tmp/<slug>/` with an empty `transcript.txt` and a skeleton `client_data.json` |
| `validate_client_data.py <json>` | Schema check plus rules (one recommended option, highlight inside headline, no TODO placeholders). Prints `review_notes`. |
| `calc_roi.py <json>` | Cost of inaction, recovered value, ROI multiple and payback per option. Writes `roi.json`. |
| `render_proposal.py <json>` | Validate → ROI → HTML → PDF. Fails if any page overflows. Copies the final PDF to `deliverables/`. |

Run everything with `py` (the `python` command opens the Microsoft Store on this machine). Run from the project root.
Setup, one time: `py -m pip install -r execution/requirements.txt` then `py -m playwright install chromium`.

## Flow
1. **Create the folder:** `py execution/new_proposal.py "Client Company"`. Save the inputs to `transcript.txt` (call), `job_post.txt` (Upwork listing) and `notes.txt` (Josh's notes; these decide the emphasis).
   Then write a **Build Brief** (`build_brief.md`): client wants → what we'll build → business context → notes applied → proof → theme → price → questions. Show it to Josh and get his OK. Format and the **selling structure** are in `agent.md` section 6.
2. **Extract (orchestrator's job):** read the transcript and fill `client_data.json`. Use `templates/client_data.example.json` as the reference for tone and length, and `schemas/client_data.schema.json` for the field limits. Rules:
   - **Never invent numbers.** Only use figures the client said. If a number is missing, either leave out that `cost_items` entry or ask the user. A guessed number goes into `internal.review_notes`.
   - Use the client's own words: the quote must be verbatim from the transcript, and the problem should be stated their way.
   - `headline`: the outcome, under 70 characters, with no tech jargon. `headline_highlight` must be an exact substring of it.
   - `executive_summary`: 1–3 short paragraphs covering their problem with one number, what we'll build, and the result.
   - `workflows`: plain language in the form when / what happens / result. Name their actual tools.
   - `cost_items`: conservative. Use the lowest booking or conversion rate they mentioned. Types: `hours` (hours_per_week, hourly_cost), `missed_revenue` (count_per_week, conversion_rate, value), `monthly` (monthly_amount, math_note).
   - `options`: 1–3. Mark one `recommended` (usually the middle one). Ask the user for prices if the call didn't settle them.
   - Put decision makers, budget signals and objections under `internal`. These are never rendered.
3. **Validate:** `py execution/validate_client_data.py .tmp/<slug>/client_data.json`. Fix any errors.
4. **User review (required):** show the user the headline, the cost math (`py execution/calc_roi.py ...`), the prices and any `review_notes`. Get approval before rendering the final version.
5. **Render:** `py execution/render_proposal.py .tmp/<slug>/client_data.json`. Preview with `proposal.html` in a browser. The PDF to send is in `deliverables/`.
6. **Follow-up schedule** (to suggest to the user): Day 0 send the proposal and a short personal note → Day 2 check in → Day 5 call → Day 10 "closing the file" email.

## Proposal structure (rendered automatically)
Cover → 01 Summary (exec summary, outcomes, deal box) → 02 Where you are today (quote, stats, cost table) → 03 What we'll build (up to 4 workflows per page) → 04 Scope and timeline → 05 Investment (tiers + ROI box) → [Why us, only if the profile has case studies or testimonials] → Terms and next step (guarantee, AI/data terms, call to action, signature).
Section numbers and page numbers are computed automatically.

## Edge cases
- **No cost_items:** the cost table and ROI box are hidden, and the summary deal box shows the sign-by and kickoff dates instead.
- **One option:** shown as a single price card, with no "Recommended" tag.
- **No monthly fee:** the price reads "one-time project fee". Override `payment_terms`, and `guarantee` if it mentions a monthly fee, in `client_data.json`. The renderer warns about this.
- **More than 4 workflows, or 4 + video:** balanced across "What we'll build" pages (max 4 per page, the video counts as one, so 4 + video = 2/2). Max 6 workflows.
- **Page overflow:** the render fails and names the page. Shorten the text on that page. Don't shrink the fonts.
- **Fonts offline:** Inter Tight loads from Google Fonts. Without internet the PDF falls back to Helvetica/Arial and the renderer warns.
- **Same client, same day:** re-rendering overwrites that day's PDF in `deliverables/`, which is intended.
- **Logos:** set `agency.logo_path` in the profile or `client.logo_path` in the client data (PNG/SVG/JPG, relative to the project root). If none is set, a text wordmark is used.

## Colour theme per build
Every new build gets a new, vivid `theme.accent`, picked from what we're building and different from the last proposal's. Never use grey/charcoal accents. The full rules and the build table are in `agent.md` (section 6). The renderer enforces 4.5:1 contrast automatically, and the page stays cream.

## Design (style C, chosen 2026-11-08)
Warm cream page `#F7F0DF`, ink `#17140F`. The accent comes from the theme (default burnt orange `#D9612B`), and its text and block shades are derived for contrast. Font from the theme (default Manrope). Headline weights are 500 (cover) and 600 (sections). Text on blocks is cream. US Letter. All sizes are in `cqw` so the screen preview matches the PDF. Stylesheet: `templates/styles/modern_sans.css`.

## Learnings
- 2026-11-08: Jinja `StrictUndefined` fails on optional keys that are left out (e.g. `recommended`). Give them defaults in `build_context`.
- 2026-11-08: Local HTML opened without a doctype goes into quirks mode, and tables then stop inheriting font and colour. The template has a doctype and `.cost` sets both explicitly.
- 2026-11-08: Hourly jobs (Upwork) use `display_price` ("$32/hr") and `price_note` on the option. Set `payment_terms` and `guarantee` per client, because the profile defaults assume setup + monthly.
- 2026-11-08: Job posts need a near-term start, so set `valid_until` and `kickoff_date` explicitly instead of using the 14-day default.
- 2026-11-08: 3 workflows per page left a lone 4th on its own page. The renderer now fits 4 per page. The overflow check still guards long text.
- 2026-11-08: Jinja autoescape turns quotes inside `<style>` into `&#39;`, which silently breaks CSS (the font fell back to Times New Roman). Theme tokens are rendered with `| safe`. That's safe because the schema limits fonts to `[A-Za-z0-9 ]` and colours to hex.
- 2026-11-08: Josh's copy reference says "front-load proof", while the research says "about us near the end". Resolved with a `proof_line` callout at the top of Summary, keeping the full "Why Levris.dev" page late.
- 2026-11-08: Added the Upwork application pack (cover letter + screening answers + Loom script + boost advice) as agent steps. Rules are in `agent.md` section 6. Job-post proposals now end with "Reply with a few times you're free..." as the call to action instead of "Sign by".
- 2026-11-08: Added a Loom walkthrough block (`video`) under "What we'll build". A blank `url` renders an empty line and the renderer warns. With a video, 3 workflows fit per page, because 4 + video overflowed by 77px.
- 2026-11-08: Josh disliked the large empty areas at the bottom of pages and the cramped last page. Footers now show only the page number (no 'Prepared … · Valid until …'). A layout script in the template (window.layoutReady, awaited by the renderer) spreads each page's leftover space evenly between blocks, capped at 9% of page width per gap. The last page (.pg.even) is uncapped, so guarantee / data & AI / next step / signature sit evenly down the page.
- 2026-11-08: Even spacing alone still left big empty areas, so the layout script now scales each page's content (max 1.25x, cover headline max 1.3x) to fill the page, then spreads the remainder evenly. Section headings aren't scaled. Big numbers are `nowrap`, and the zoom search stops before they overflow. Workflows are balanced across pages (4 + video splits 2/2).
- 2026-11-08: Job-post proposals have no ROI box, so the Investment page stays sparse even with 2 options and 6 includes each. The zoom search stops early because the large nowrap price (`.price b`) would overflow. Two jobs in a row have hit this (Carlsbad, BBC). Candidate fix, pending Josh's OK: an optional block under the tiers (e.g. how the client will measure success, from their own listing).
- 2026-11-08: Josh wants every new build to have a visibly different theme colour. Charcoal-blue (#34495E) read as 'no theme' because it's close to the ink colour. The colour is now picked from the build (table in agent.md), must be vivid, and must differ from the last proposal. BBC was re-themed to emerald.
- 2026-11-08: Josh wanted the signature lines a little lower, further from the Next step box. `.sign` padding-top went from 4cqw to 8cqw, and the even-spacing script gives `.sign` a double share of leftover space. On a full last page, the leftover space is tiny, so the fixed padding is what actually moves it.
- 2026-11-08: Josh found the text too big (cover headline, cover subheadline, the big outcome numbers, and text generally). Font sizes in `modern_sans.css` were cut about 10–25% (body 1.85→1.6cqw, cover title 9.6→7.2cqw, cover sub 2.15→1.75cqw, stat numbers 6.2→4.6cqw, section headings 5.4→4.6cqw, plus cards, prices and the CTA). The layout script's MAX_ZOOM went from 1.25 to 1.1, and the cover headline no longer scales up (COVER_MAX_ZOOM 1). Smaller text leaves more space, which the even-spacing script spreads out. 4 workflows + video still don't fit on one page (overflowed by 59px), so the 2/2 split stays.
- 2026-11-08: The smaller cover headline left a big empty gap at the top of the cover, and Josh asked for a fix. Three options were tested: centring the headline (still gappy), mid-size headline + outcome numbers (still gappy), and a numbered "What we'll build for you" list of the workflow names above the headline. The list was chosen. It's built automatically from `workflows` (`.cv-inside` in the template), and the free space is split evenly above and below it. Don't fill cover space by making the headline bigger again.
