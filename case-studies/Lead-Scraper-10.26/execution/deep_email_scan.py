"""Scan every page of a site (via its sitemap, else by crawling links) for emails and phones.

Usage: py execution/deep_email_scan.py [--max N] <domain> [<domain> ...]

Used when extract_site.py found no email: contact emails often sit on pages it doesn't
visit (privacy policy, terms, careers, location pages, footers of deep pages). Pages are
fetched statically (fast); if the static fetch fails or a site is JavaScript-only, pages
are rendered in headless Chrome. For each email it prints the pages it was on and the
surrounding text, so it can be judged as the business's own address or not.
Results go to .tmp/sites/<domain>.deep.json.
"""

import json
import re
import sys
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin

sys.path.insert(0, str(Path(__file__).resolve().parent))
import extract_site as ex  # noqa: E402

SITES = Path(__file__).resolve().parent.parent / ".tmp" / "sites"
SITEMAP_PATHS = ("/sitemap.xml", "/sitemap_index.xml", "/wp-sitemap.xml", "/page-sitemap.xml")
PRIORITY_WORDS = ("contact", "about", "privacy", "terms", "career", "job", "location", "quote", "estimate", "faq", "team")
SKIP_EXT = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".pdf", ".zip", ".mp4", ".css", ".js", ".xml")
WORKERS = 3


def get(url, render_fallback):
    """Fetch a page statically; fall back to headless Chrome if the static fetch fails."""
    try:
        return ex.fetch_static(url)
    except Exception:
        return (url, ex.render(url)) if render_fallback else (url, "")


def sitemap_urls(base, domain):
    urls, queue, seen = [], [urljoin(base, p) for p in SITEMAP_PATHS], set()
    try:
        _, robots = ex.fetch_static(urljoin(base, "/robots.txt"))
        queue = re.findall(r"(?im)^\s*sitemap:\s*(\S+)", robots) + queue
    except Exception:
        pass
    while queue and len(seen) < 15:
        sm = queue.pop(0)
        if sm in seen:
            continue
        seen.add(sm)
        try:
            _, xml = ex.fetch_static(sm)
            root = ET.fromstring(xml.strip().encode("utf-8"))
        except Exception:
            continue
        for loc in root.iter():
            if loc.tag.endswith("loc") and loc.text:
                u = loc.text.strip()
                if u.endswith(".xml") or "sitemap" in u.lower():
                    queue.append(u)
                elif ex.domain_of(u) == domain:
                    urls.append(u)
    return list(dict.fromkeys(urls))


def crawl_urls(base, domain, html, limit):
    """Breadth-first link discovery from the homepage when there is no sitemap."""
    found, frontier = [base], [(base, html)]
    while frontier and len(found) < limit:
        page_url, page_html = frontier.pop(0)
        p = ex.PageParser()
        p.feed(page_html)
        for href in p.links:
            u = urljoin(page_url, href).split("#")[0].split("?")[0]
            if ex.domain_of(u) == domain and u not in found and not u.lower().endswith(SKIP_EXT):
                found.append(u)
                if len(frontier) < 10:
                    try:
                        frontier.append(ex.fetch_static(u))
                    except Exception:
                        pass
    return found[:limit]


def scan_page(url, render_needed):
    final, html = (url, ex.render(url)) if render_needed else get(url, True)
    if not html:
        return url, [], [], ""
    p = ex.PageParser()
    p.feed(html)
    text = " ".join(p.text)
    obfuscated = [f"{m.group(1)}@{re.sub(r'\s*[\[\(]\s*dot\s*[\]\)]\s*', '.', m.group(2))}" for m in ex.OBFUSCATED_EMAIL_RE.finditer(text)]
    emails = ex.clean_emails(p.mailto + ex.EMAIL_RE.findall(text) + ex.EMAIL_RE.findall(html) + obfuscated)
    text_phones = [m.group(0) for m in ex.PHONE_RE.finditer(text) if "fax" not in text[max(0, m.start() - 12):m.start()].lower()]
    phones = list(dict.fromkeys(ph for ph in (ex.normalize_phone(t) for t in p.tel + text_phones + ex.JSONLD_PHONE_RE.findall(html)) if ph))
    contexts = {}
    for e in emails:
        i = text.lower().find(e)
        contexts[e] = ("VISIBLE: " + " ".join(text[max(0, i - 80):i + len(e) + 80].split())) if i >= 0 else ("CODE ONLY: " + " ".join(html[max(0, html.lower().find(e) - 70):html.lower().find(e) + len(e) + 70].split()))
    return final, emails, phones, json.dumps(contexts)


def scan(domain, limit):
    base = f"https://{domain}/"
    try:
        base, home_html = ex.fetch_static(base)
        render_needed = len(" ".join(_text(home_html))) < 500
    except Exception:
        home_html, render_needed = ex.render(base), True
    urls = sitemap_urls(base, domain)
    source = "sitemap"
    if not urls:
        urls, source = crawl_urls(base, domain, home_html, limit), "crawl"
    urls = [u for u in urls if not u.lower().endswith(SKIP_EXT)]
    urls.sort(key=lambda u: 0 if any(w in u.lower() for w in PRIORITY_WORDS) else 1)
    urls = list(dict.fromkeys([base] + urls))[: (limit if not render_needed else min(limit, 15))]

    by_email, phones = {}, []
    with ThreadPoolExecutor(max_workers=1 if render_needed else WORKERS) as pool:
        for final, emails, page_phones, ctx in pool.map(lambda u: scan_page(u, render_needed), urls):
            ctx = json.loads(ctx) if ctx else {}
            for e in emails:
                entry = by_email.setdefault(e, {"pages": [], "context": ctx.get(e, "")})
                entry["pages"].append(final)
            phones += [ph for ph in page_phones if ph not in phones]
            time.sleep(0.3)
    result = {"domain": domain, "source": source, "pages_scanned": len(urls), "rendered": render_needed, "emails": by_email, "phones": phones}
    (SITES / f"{domain}.deep.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def _text(html):
    p = ex.PageParser()
    p.feed(html)
    return p.text


def main(args):
    limit = 40
    if "--max" in args:
        i = args.index("--max")
        limit = int(args[i + 1])
        del args[i:i + 2]
    for domain in args:
        r = scan(domain, limit)
        print(f"=== {domain} | {r['pages_scanned']} pages via {r['source']}{' (rendered)' if r['rendered'] else ''}")
        print(f"phones: {r['phones'][:5]}")
        if not r["emails"]:
            print("emails: none on any scanned page")
        for e, info in r["emails"].items():
            print(f"  {e}  on {len(info['pages'])} page(s), e.g. {info['pages'][0]}")
            print(f"     {info['context'][:260]}")
        print()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
