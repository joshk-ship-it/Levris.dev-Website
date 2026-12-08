# Lead Generation: Commercial Cleaning Companies, LA County

## Goal
Build a Google Sheet of independent commercial cleaning companies that serve Los Angeles County.
The user then validates the sheet with an n8n workflow they build themselves (guided, not built for them).

## Division of labor (decided 2026-10-26)
- **Claude (orchestration):** discovers leads with its own web search, extracts fields with `execution/extract_site.py`, writes the Google Sheet.
- **User (n8n):** builds a validation workflow that reads the sheet, checks each lead, and writes validation results back.
- Keep it simple. No paid discovery APIs. GPT/OpenAI API is optional; only add it if the user approves the cost.

## Target definition
- **Area:** Los Angeles County (all 88 cities + unincorporated areas). A company based outside the county counts only if its own site says it serves LA County or LA-area cities.
- **Include:** independent/local/regional businesses offering commercial cleaning (office, janitorial, medical, industrial, post-construction, retail, etc.). Mixed residential + commercial is OK.
- **Exclude:** franchises and franchise-model brands (e.g. Jan-Pro, Coverall, Jani-King, Anago, Vanguard, Stratus, System4, Office Pride, ServiceMaster, City Wide, Bonus Building Care, Image One), residential-only / maid services, directories and lead marketplaces (Yelp, Thumbtack, Angi, BBB, Yellow Pages).

## Fields (one row per business)
| Column | Source | Rule |
|---|---|---|
| Business Name | business's own site | as written on the site |
| Website URL | business's own site | homepage URL |
| City / Service Area | site text | only what the site states; blank if not stated |
| Services Offered | site text | short comma list from the site |
| Business Email | `extract_site.py` regex/mailto | blank if none found; never guess |
| Business Phone | `extract_site.py` regex/tel: | blank if none found; never guess |
| Source URL | page the data came from | the business page(s) scraped |
| Domain | derived | lowercase, no `www.`; used as the duplicate key |
| Lead Status | Claude | `Qualified` or `Needs Review` |
| Qualification Notes | Claude | why, or what is uncertain |
| Date Found | Claude | YYYY-MM-DD |
| Validation Status / Validation Notes / Last Validated | n8n | left blank by Claude; filled by the user's workflow |

## Process
1. **Discover:** web search by service term x LA County city (e.g. "commercial cleaning company Pasadena CA", "janitorial services Long Beach"). Keep only business-owned websites.
2. **Dedupe:** by Domain before extracting. One row per domain.
3. **Extract:** `py execution/extract_site.py --render <url> [<url> ...]` → prints emails, phones, service/area/mail snippets; full JSON saved to `.tmp/sites/<domain>.json`. Always use `--render` (headless Chrome; ~1 min per site) — the plain fetch missed 7 emails on the first run. Run 6-8 sites per background batch, several batches in parallel. Run batches of ~10 URLs in parallel. For multi-location companies, pass the LA location page URL (e.g. `/locations/los-angeles/`) so the Source URL and local phone come from it.
4. **Qualify:** from the snippets only. Commercial service + LA County service stated → `Qualified`. Area or service unclear, or possible franchise → `Needs Review` with a note. Not commercial / outside area / franchise → excluded list with reason.
5. **Record judgments:** write `.tmp/lead_judgments.json` (name/area/services/status/notes per domain, plus `excluded` list). Override `email`/`phone` only to blank out a wrong value (e.g. a testimonial's email); `build_leads.py` rejects any value not actually scraped.
6. **Deep scan blanks:** for every lead still missing an email, run `py execution/deep_email_scan.py <domain> ...` — it reads the site's sitemap (or crawls links) and checks up to 40 pages. On 2026-10-26 this found 5 more emails, all on pages the extractor never visits: privacy policy (3), FAQ (1), careers/job listing (1). `build_leads.py` merges its results automatically.
7. **Check contacts:** for every lead missing an email/phone, or whose email is off-domain, run `py execution/email_context.py <domain> ...` — it shows whether each email is VISIBLE on the page or CODE ONLY (and in what: business data vs. author/analytics metadata), and whether the site's "Email" link is really a contact form. Record "No email published - contact form only" etc. in notes so blanks are explained.
8. **Build:** `py execution/build_leads.py` → `.tmp/leads.csv` + `.tmp/excluded.csv`. Without an override it prefers an email on the business's own domain.
9. **Upload:** Google Drive `create_file` with `contentMimeType: text/csv` converts to a Google Sheet (one tab per file, so Excluded is a separate sheet). The Drive connector can't edit an existing sheet's cells — to correct a sheet, upload a new one and rename the old one "(OLD ...)" rather than deleting it (the user may have edited it).
10. **Verify:** export the sheet back as CSV and diff against `.tmp/leads.csv` (row-by-row) before reporting done.

## Deliverables (2026-10-26 run, corrected same day)
- Leads: https://docs.google.com/spreadsheets/d/1skr_Zl0l5xQZQ-cHHJ_NumXSI8iwnOm_aBpnsAY0dJo (46 leads: 38 Qualified, 8 Needs Review; 30 with email, 45 with phone)
- Excluded: https://docs.google.com/spreadsheets/d/1B6nw0T4sKObtZvyVEo5Am97Sml52Ybhzy43AetcHkJA (13, with reasons)
- Superseded first version (missed 7 emails): https://docs.google.com/spreadsheets/d/1FbYwxNS5LXosiXl0nsEIHM3_YpG9vBODyzNh1x4rosM, renamed "(OLD - replaced, missing emails)"

## Edge cases
- Site down / blocks requests → drop or mark `Needs Review` with note "site unreachable"; never fill fields from search snippets alone.
- Multiple emails/phones → keep the main business one (contact page / header), not vendor/developer addresses.
- JavaScript-only sites may return little text → `Needs Review`.

## Learnings
- Python is invoked with `py` (not `python`) on this machine. `bs4` and `openpyxl` are not installed; scripts use the standard library only.
- Some servers gzip responses even when not asked (jjjanitorial.com) → extractor now decompresses gzip/deflate.
- Many sites hide emails behind Cloudflare (`[email protected]`, `data-cfemail`) → extractor decodes these; this recovered 4 emails.
- Numbers preceded by "Fax" are skipped automatically.
- Testimonials can contain other companies' emails — check the email domain matches the business before trusting it.
- Franchise tells on a company's own site: "franchise owners", "Unit Franchises", "independently owned and operated" with hundreds of locations.
- Dead leads seen: DNS failure, expired domain redirecting to a domain-sale site, HTTP 403 bot blocking.
- **Why emails were missed on the first pass (user caught it):** (1) only 3 extra pages were fetched and they weren't the contact page — now contact pages are fetched first, up to 5 pages; (2) emails in `<script>` JSON-LD business data were skipped — raw HTML is now searched; (3) JavaScript-built sites (Wix/Duda/React) need `--render`.
- HTTP 403 sites (magicmaintenanceinc.com) often load fine in headless Chrome.
- Headless Chrome stdout is only captured via Python `subprocess` — PowerShell's `&` capture returns nothing. Use a temp `--user-data-dir` per run.
- Call tracking: a site can show a different phone in the browser than in its page source (longbeachjanitorial.com) — use the rendered (what visitors see) number and note the other.
- Not every email in page code is a contact: WordPress `pagePostAuthor` / `twitter:data1` author fields hold the web developer's login (blueantinc.com). Placeholder emails in forms (`john@company.com`, `example@mysite.com`, `you@company.com`, `john.smith@mail.com`) are filtered.
- Many sites publish no email at all — their "Email" link jumps to a form (`#contact-form`). Leave blank and say so in notes.
