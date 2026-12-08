"""Fetch a business website and extract contact details plus evidence snippets.

Usage: py execution/extract_site.py [--render] <url> [<url> ...]

Fetches the homepage and up to 5 same-domain pages (contact first, then about,
services, areas), then pulls emails and phones with regex/mailto/tel/JSON-LD only
(never guessed), and short text snippets mentioning services or service area.
--render loads each page in headless Chrome first so JavaScript-built content
(contact details injected by site builders) is included.
Full results go to .tmp/sites/<domain>.json; a compact summary is printed to stdout.
"""

import gzip
import json
import re
import shutil
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.request
import zlib
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse

OUT_DIR = Path(__file__).resolve().parent.parent / ".tmp" / "sites"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
TIMEOUT = 20
MAX_EXTRA_PAGES = 5
# Ordered by priority: contact pages are fetched first because that's where emails usually live
LINK_HINTS = ("contact", "about", "service", "area", "location", "commercial", "janitorial")
CONTACT_GUESSES = ("/contact", "/contact-us", "/contact/", "/contact-us/")

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
# "info [at] domain [dot] com" / "info(at)domain.com"
OBFUSCATED_EMAIL_RE = re.compile(r"([A-Za-z0-9._%+-]+)\s*[\[\(]\s*at\s*[\]\)]\s*([A-Za-z0-9-]+(?:\s*(?:[\[\(]\s*dot\s*[\]\)]|\.)\s*[A-Za-z0-9-]+)+)", re.I)
JSONLD_PHONE_RE = re.compile(r'"telephone"\s*:\s*"([^"]+)"')
PHONE_RE = re.compile(r"(?<!\d)(?:\+?1[\s.-]?)?\(?([2-9]\d{2})\)?[\s.-]?(\d{3})[\s.-]?(\d{4})(?!\d)")
JUNK_EMAIL = ("example.", "sentry", "wixpress", "domain.com", "email.com", "yourdomain", "godaddy", "@2x", ".png", ".jpg", ".jpeg", ".webp", ".svg", ".gif", ".js", ".css", "wordpress", "w3.org", "schema.org", "@sentry", "jquery", "bootstrap", "user@", "name@", "test@",
              # form placeholders seen on real sites
              "@company.com", "@mysite.", "john.smith@", "johndoe@", "john.doe@", "jane.doe@", "janedoe@", "your@", "youremail", "@test.")
CHROME_PATHS = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
)
RENDER = False  # set by --render
SERVICE_WORDS = ("commercial", "janitorial", "office cleaning", "medical", "industrial", "post-construction", "post construction", "warehouse", "carpet", "floor", "window", "disinfect", "residential", "franchise")
AREA_WORDS = ("los angeles", "l.a.", "la county", "serving", "service area", "we serve", "areas", "county", "southern california", "socal", "san fernando", "valley")


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.mailto, self.tel, self.text = [], [], [], []
        self.title = ""
        self._skip = 0
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "svg"):
            self._skip += 1
        if tag == "title":
            self._in_title = True
        attr_map = dict(attrs)
        if attr_map.get("data-cfemail"):
            self.mailto.append(decode_cfemail(attr_map["data-cfemail"]))
        if tag == "a":
            href = attr_map.get("href") or ""
            if "/cdn-cgi/l/email-protection#" in href:
                self.mailto.append(decode_cfemail(href.split("#", 1)[1]))
                return
            if href.lower().startswith("mailto:"):
                self.mailto.append(href[7:].split("?")[0])
            elif href.lower().startswith("tel:"):
                self.tel.append(href[4:])
            else:
                self.links.append(href)

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg") and self._skip:
            self._skip -= 1
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data.strip()
        elif not self._skip and data.strip():
            self.text.append(" ".join(data.split()))


def render(url):
    """Return the DOM after JavaScript runs, via headless Chrome. Empty string if unavailable."""
    chrome = next((p for p in CHROME_PATHS if Path(p).exists()), None)
    if not chrome:
        return ""
    profile = tempfile.mkdtemp(prefix="render-")
    try:
        r = subprocess.run(
            [chrome, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={profile}",
             f"--user-agent={USER_AGENT}", "--virtual-time-budget=8000", "--dump-dom", url],
            capture_output=True, timeout=90,
        )
        return r.stdout.decode("utf-8", errors="replace")
    except subprocess.TimeoutExpired:
        return ""
    finally:
        shutil.rmtree(profile, ignore_errors=True)


def fetch(url):
    """Static fetch (resolves redirects); with --render, the HTML is replaced by the rendered DOM when available."""
    try:
        final_url, html = fetch_static(url)
    except Exception:
        if not RENDER:
            raise
        final_url, html = url, ""  # e.g. HTTP 403 to scripts; a real browser may still get through
    if RENDER:
        rendered = render(final_url)
        if len(rendered) > len(html):
            html = rendered
    if not html:
        raise ValueError("empty page (static and rendered)")
    return final_url, html


def fetch_static(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept-Encoding": "gzip, deflate"})
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=TIMEOUT, context=ctx) as resp:
        charset = resp.headers.get_content_charset() or "utf-8"
        body = resp.read()
        # Some servers compress even when not asked; decode so the HTML is readable
        encoding = (resp.headers.get("Content-Encoding") or "").lower()
        if encoding == "gzip" or body[:2] == b"\x1f\x8b":
            body = gzip.decompress(body)
        elif encoding == "deflate":
            body = zlib.decompress(body, -zlib.MAX_WBITS)
        return resp.geturl(), body.decode(charset, errors="replace")


def decode_cfemail(hex_str):
    """Decode a Cloudflare-obfuscated email (data-cfemail attribute)."""
    try:
        key = int(hex_str[:2], 16)
        return "".join(chr(int(hex_str[i:i + 2], 16) ^ key) for i in range(2, len(hex_str), 2))
    except ValueError:
        return ""


def domain_of(url):
    host = urlparse(url).netloc.lower()
    return host[4:] if host.startswith("www.") else host


def normalize_phone(raw):
    m = PHONE_RE.search(raw)
    return f"({m.group(1)}) {m.group(2)}-{m.group(3)}" if m else None


def clean_emails(candidates):
    seen = []
    for e in candidates:
        e = e.strip().strip(".").lower()
        if EMAIL_RE.fullmatch(e) and not any(j in e for j in JUNK_EMAIL) and e not in seen:
            seen.append(e)
    return seen


def snippets(text, words, limit=8):
    out = []
    for chunk in re.split(r"(?<=[.!?])\s+|\s{2,}", text):
        low = chunk.lower()
        if 15 < len(chunk) < 300 and any(w in low for w in words) and chunk not in out:
            out.append(chunk)
        if len(out) >= limit:
            break
    return out


def extract(url):
    if not url.startswith("http"):
        url = "https://" + url
    result = {"input_url": url, "pages": [], "errors": []}
    try:
        final_url, html = fetch(url)
    except Exception as e:  # network/SSL/HTTP errors are reported, not raised
        result["errors"].append(f"{url}: {type(e).__name__}: {e}")
        return result

    domain = domain_of(final_url)
    result.update(final_url=final_url, domain=domain)
    pages = [(final_url, html)]

    home = PageParser()
    home.feed(html)
    seen = {final_url.rstrip("/")}
    extra = []
    for href in home.links:
        full = urljoin(final_url, href).split("#")[0]
        if domain_of(full) == domain and any(h in full.lower() for h in LINK_HINTS) and full.rstrip("/") not in seen:
            seen.add(full.rstrip("/"))
            extra.append(full)
    # Contact first, then about, then the rest (stable within each group)
    extra.sort(key=lambda u: 0 if "contact" in u.lower() else 1 if "about" in u.lower() else 2)
    if not any("contact" in u.lower() for u in extra):
        extra = [urljoin(final_url, g) for g in CONTACT_GUESSES[:2]] + extra
    for link in extra[:MAX_EXTRA_PAGES]:
        time.sleep(1)
        try:
            pages.append(fetch(link))
        except Exception as e:
            result["errors"].append(f"{link}: {type(e).__name__}: {e}")

    emails, phones, all_text = [], [], []
    for page_url, page_html in pages:
        p = PageParser()
        p.feed(page_html)
        text = " ".join(p.text)
        all_text.append(text)
        # Raw HTML is searched too: emails often sit in JSON-LD/script blocks the text parser skips
        obfuscated = [f"{m.group(1)}@{re.sub(r'\s*[\[\(]\s*dot\s*[\]\)]\s*', '.', m.group(2))}" for m in OBFUSCATED_EMAIL_RE.finditer(text)]
        page_emails = clean_emails(p.mailto + EMAIL_RE.findall(text) + EMAIL_RE.findall(page_html) + obfuscated)
        # Skip numbers labeled as fax in the text (e.g. "Fax: 714.879.6659")
        text_phones = [m.group(0) for m in PHONE_RE.finditer(text) if "fax" not in text[max(0, m.start() - 12):m.start()].lower()]
        page_phones = [ph for ph in (normalize_phone(t) for t in p.tel + text_phones + JSONLD_PHONE_RE.findall(page_html)) if ph]
        result["pages"].append({"url": page_url, "title": p.title, "emails": page_emails, "phones": list(dict.fromkeys(page_phones)), "chars": len(text)})
        emails += [e for e in page_emails if e not in emails]
        phones += [ph for ph in page_phones if ph not in phones]
        if page_url == final_url:
            result["title"] = p.title

    joined = " ".join(all_text)
    result.update(
        emails=emails,
        phones=phones,
        service_snippets=snippets(joined, SERVICE_WORDS),
        area_snippets=snippets(joined, AREA_WORDS),
        # Shows how the site presents email (address, "email us" form link, etc.) when none is extracted
        mail_snippets=snippets(joined, ("email", "e-mail", "@"), limit=5),
        total_chars=len(joined),
    )
    return result


def main(urls):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for url in urls:
        r = extract(url)
        name = r.get("domain") or domain_of(r["input_url"]) or "unknown"
        (OUT_DIR / f"{name}.json").write_text(json.dumps(r, indent=2), encoding="utf-8")
        print(f"=== {name} | {r.get('final_url', r['input_url'])}")
        print(f"title: {r.get('title', '')}")
        print(f"pages: {[pg['url'] for pg in r['pages']]}")
        print(f"emails: {r.get('emails', [])}")
        print(f"phones: {r.get('phones', [])[:4]}")
        print(f"chars: {r.get('total_chars', 0)}")
        for s in r.get("service_snippets", []):
            print(f"  [svc] {s}")
        for s in r.get("area_snippets", []):
            print(f"  [area] {s}")
        for s in r.get("mail_snippets", []):
            print(f"  [mail] {s}")
        for e in r["errors"]:
            print(f"  [error] {e}")
        print()


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--render" in args:
        RENDER = True
        args.remove("--render")
    if not args:
        sys.exit(__doc__)
    main(args)
