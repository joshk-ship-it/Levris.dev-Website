# Deploy the site to Netlify

## Goal
Publish `site/` to Netlify: first as a private draft preview for review, then, once the user approves, to production at levris.dev.

## Inputs
- `NETLIFY_AUTH_TOKEN` in `.env` (the user adds it; never ask for it in chat).
- `NETLIFY_SITE_ID` in `.env`: leave empty on the first run; the script creates the site and fills it in.
- For production: the user's explicit OK, and no `.ph` placeholders left in `site/index.html`.

## Steps
1. Read the Learnings below.
2. Check the page locally (desktop and mobile widths, all `#` links resolve, every `data-book` CTA points to `#book`).
3. Run a draft deploy: `node execution/deploy_netlify.mjs`. On the first run add `--name=<site-name>` if `levris` is taken.
4. Give the user the draft preview URL and ask them to review it on their phone and computer.
5. Only after the user says to publish: `node execution/deploy_netlify.mjs --prod`.
6. Custom domain (first time only, needs approval): in Netlify, Site configuration > Domain management > Add domain `levris.dev`. Explain the DNS records Netlify asks for to the user before anything changes at their domain registrar, and let them make the change (or approve it).
7. After DNS resolves, check `https://levris.dev` loads, has a valid HTTPS certificate, and the booking calendar works.

## Scripts used
- `execution/deploy_netlify.mjs` (Node; no packages)

## Outputs
- A draft preview URL (default), or the live production URL with `--prod`.
- `NETLIFY_SITE_ID` saved to `.env` after the first run.

## Defaults
- Draft deploy unless `--prod` is given.
- The script refuses `--prod` while placeholders remain.
- Free Netlify plan. Never enable paid add-ons.

## Needs approval
- Any `--prod` deploy.
- Adding the custom domain and every DNS change.
- Anything that would cost money.

## Examples
- Good: "Deploy a preview so I can check it on my phone." → Run a draft deploy and share the preview link.
- Bad: "Just push it live, the placeholders are fine." → Refuse the production deploy and list the placeholders that need real content.
- Unclear: "Put it up." → Ask whether they mean a private preview or the live site.

## Done when
- Draft: the preview URL loads and matches the local page.
- Production: `https://levris.dev` serves the latest version over HTTPS, and the booking calendar loads and can book.

## Learnings

### 2026-12-06 – NETLIFY_SITE_ID held something else
- What broke: The site lookup returned 404.
- Cause: The value in `NETLIFY_SITE_ID` wasn't a site ID (50 characters, not a UUID), and the account had no sites yet.
- Fix: Moved the value to `NETLIFY_SITE_ID_UNUSED` (kept, not deleted), emptied `NETLIFY_SITE_ID`, and let the script create the site `levris` (https://levris.netlify.app).
- Rule going forward: Before deploying, check the site ID with a read-only `GET /sites/{id}`. Compare values in code; never print them.

### 2026-12-06 – Draft previews need a Netlify login
- What broke: The draft preview URL returned 401 to the script and the browser.
- Cause: Netlify protects draft deploys; only logged-in team members can open them. That is the intended behavior.
- Fix: The user opens the preview while logged into Netlify. To check the security headers, apply the CSP from `site/_headers` as a `<meta>` tag on a local copy in `.tmp/` and check the browser console for violations.
- Rule going forward: Verify headers on the live URL after the first `--prod` deploy. Retest the CSP once Calendly is connected, since it loads scripts and frames from calendly.com.
