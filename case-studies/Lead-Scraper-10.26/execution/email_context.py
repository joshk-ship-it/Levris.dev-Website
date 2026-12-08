"""Show where each extracted email/phone sits on a site, to judge if it's the business's own.

Usage: py execution/email_context.py <domain> [<domain> ...]

Reads .tmp/sites/<domain>.json (from extract_site.py), re-renders each page that had
emails, and prints the surrounding text plus whether the email is visible to a reader
or only present in page code (scripts/meta/structured data). For pages with no emails,
it also looks for spaced-out forms like "info @ site.com" or "info at site dot com".
"""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import extract_site as ex  # noqa: E402

ex.RENDER = True
SITES = Path(__file__).resolve().parent.parent / ".tmp" / "sites"
SPACED_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+\s+@\s*[A-Za-z0-9-]+\s*\.\s*[A-Za-z]{2,}\b|\b[A-Za-z0-9._%+-]+\s+at\s+[A-Za-z0-9-]+\s+dot\s+[A-Za-z]{2,}\b", re.I)


def visible_text(html):
    p = ex.PageParser()
    p.feed(html)
    return " ".join(p.text)


def context(haystack, needle, width=90):
    i = haystack.lower().find(needle.lower())
    if i < 0:
        return None
    return " ".join(haystack[max(0, i - width):i + len(needle) + width].split())


def main(domains):
    for domain in domains:
        data = json.loads((SITES / f"{domain}.json").read_text(encoding="utf-8"))
        print(f"=== {domain}")
        pages = data.get("pages", [])
        targets = [pg for pg in pages if pg["emails"]] or pages[:3]
        for pg in targets:
            try:
                _, html = ex.fetch(pg["url"])
            except Exception as e:
                print(f"  {pg['url']}: {type(e).__name__}: {e}")
                continue
            text = visible_text(html)
            print(f"  -- {pg['url']}")
            for email in pg["emails"]:
                where = context(text, email)
                if where:
                    print(f"     {email} VISIBLE: ...{where}...")
                else:
                    print(f"     {email} CODE ONLY: ...{context(html, email, 70)}...")
            for m in SPACED_EMAIL_RE.finditer(text):
                print(f"     spaced candidate: {m.group(0)!r} ...{context(text, m.group(0))}...")
            if not pg["emails"]:
                m = re.search(r"e-?mail", text, re.I)
                print(f"     no email; first 'email' mention: ...{context(text, m.group(0)) if m else 'none'}...")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
