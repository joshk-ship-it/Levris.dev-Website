# Add proof (case study or testimonial) to the site

## Goal
Add real, approved social proof to the section directly under the hero (`#work` in `site/index.html`), so visitors can see Levris has done this before.

## Inputs
- The source material from the user: a client job, a review (e.g. Upwork feedback), screenshots, and/or a quote.
- What the client may be called on the site: name, business type only, or anonymous.
- The user's approval of the final wording.

## Steps
1. Collect the facts from the user or their source (e.g. Upwork job title, review text, date). Use only what is in the source. Never round up, combine, or invent numbers.
2. Screenshots: confirm lead names, phone numbers, emails and other private data are blurred before adding them to `site/assets/`. If unsure, ask.
3. Quotes: copy them word for word. Fix only obvious typos, and only with the user's OK. Attribute them exactly as the user allows (e.g. "Real estate agent, Upwork client").
4. Write the entry in the existing case-study layout (problem, what we built, quote, screenshot) or as a testimonial card. Keep it short.
5. Show the user the exact wording and get approval before it can be deployed.
6. Remove any `.ph` placeholders the new content replaces. Check desktop and mobile.

## Scripts used
- None. Edits `site/index.html` (and `site/assets/` for images).

## Outputs
- Updated `site/index.html`, plus any images in `site/assets/`.

## Defaults
- Real client work comes first. The user's own tools go lower on the page, with no result claims.
- If there is no quote, show the case study without one rather than inventing it.

## Needs approval
- The final wording of every case study and testimonial.
- Naming a client or showing their logo.

## Examples
- Good: User pastes an Upwork review → quote it word for word as "Upwork client, [job type]", after approval.
- Bad: "Say we saved them 20 hours a week." → Question it: is the number measured or stated by the client? If not, refuse.
- Unclear: A screenshot with readable customer emails → ask the user to blur it, or offer to crop it.

## Done when
- The proof is on the page, approved by the user, private data is hidden, and no placeholders remain for it.

## Learnings
