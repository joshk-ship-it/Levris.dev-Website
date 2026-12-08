"""Render a proposal: agency profile + client data + ROI -> HTML -> PDF.

Usage:
    py execution/render_proposal.py .tmp/<client-slug>/client_data.json [--html-only] [--font="DM Sans"]

Steps: validate -> calculate ROI -> fill template -> print to PDF with headless Chromium.
Outputs:
    .tmp/<client-slug>/proposal.html   (open in a browser to preview)
    .tmp/<client-slug>/roi.json
    .tmp/<client-slug>/proposal.pdf
    deliverables/Proposal - <Company> - <YYYY-MM-DD>.pdf   (the copy you send)
Fails (exit 1) if validation fails or any page's content overflows its page.
"""
import base64
import math
import json
import mimetypes
import shutil
import sys
from datetime import date, timedelta
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from calc_roi import calculate
from common import DELIVERABLES_DIR, ROOT, TEMPLATES_DIR, contrast, darken_until, initials, load_json, load_profile, money
from validate_client_data import validate

sys.stdout.reconfigure(encoding="utf-8")

STYLE = "modern_sans"
WORKFLOWS_PER_PAGE = 4


def fmt_date(d):
    return f"{d.day} {d:%b %Y}"


def data_uri(rel_path):
    if not rel_path:
        return ""
    p = (ROOT / rel_path).resolve()
    if not p.is_file():
        print(f"WARN  logo not found, using text instead: {rel_path}")
        return ""
    mime = mimetypes.guess_type(p.name)[0] or "image/png"
    return f"data:{mime};base64,{base64.b64encode(p.read_bytes()).decode()}"


def split_headline(headline, hi):
    if hi and hi in headline:
        i = headline.index(hi)
        return {"before": headline[:i], "hi": hi, "after": headline[i + len(hi):]}
    return {"before": headline, "hi": "", "after": ""}


ON_BLOCK = "#FFF8EC"  # cream text on accent blocks


def build_theme(client, profile, font_override=None):
    """Merge the agency default theme with the client's, and derive readable colour tokens.
    Accent text on the page and cream text on accent blocks are both forced to >= 4.5:1 contrast."""
    t = {**(profile.get("theme") or {}), **(client.get("theme") or {})}
    font = font_override or t.get("font", "Manrope")
    accent, bg = t.get("accent", "#D9612B"), t.get("bg", "#F7F0DF")
    block = darken_until(accent, ON_BLOCK, 4.5)
    tokens = {
        "--bg": bg,
        "--accent": darken_until(accent, bg, 4.5),
        "--block": block,
        "--rule-accent": accent if contrast(accent, bg) >= 1.8 else darken_until(accent, bg, 1.8),
        "--on-block": ON_BLOCK,
        "--on-block-muted": "rgba(255,248,236,.85)",
        "--font": f"'{font}','Helvetica Neue',Arial,sans-serif",
    }
    return {"font": font, "font_param": font.replace(" ", "+"), "tokens": tokens}


def months(n):
    if n is None:
        return "Not within a year"
    if n < 1:
        return "Under 1 mo"
    return f"{n:g} mo"


def build_context(client, profile, font_override=None):
    cur = profile["proposal"]["currency_symbol"]
    defaults = profile["defaults"]
    pick = lambda key: client.get(key) or defaults.get(key) or []

    prop_date = date.fromisoformat(client["proposal_date"]) if client.get("proposal_date") else date.today()
    valid_until = (date.fromisoformat(client["valid_until"]) if client.get("valid_until")
                   else prop_date + timedelta(days=profile["proposal"]["validity_days"]))
    kickoff = (date.fromisoformat(client["kickoff_date"]) if client.get("kickoff_date")
               else valid_until + timedelta(days=profile["proposal"]["kickoff_offset_days"]))
    number = client.get("proposal_number") or (
        f"{profile['proposal']['number_prefix']}-{prop_date:%Y%m%d}-{initials(client['client']['company'])}")

    options = []
    for o in client["options"]:
        note = o.get("price_note") or (
            f"setup, then {money(o['monthly_fee'], cur)} / month" if o["monthly_fee"] else "one-time project fee")
        options.append({"recommended": False, **o, "setup": o.get("display_price") or money(o["setup_fee"], cur),
                         "price_note": note})
    if len(options) == 1:
        options[0]["recommended"] = True
    if not any(o["monthly_fee"] for o in options) and not client.get("payment_terms"):
        print("WARN  No option has a monthly fee, but the default payment terms mention monthly billing. "
              "Set payment_terms in client_data.json.")

    raw_roi = calculate(client, profile)
    roi = None
    if raw_roi:
        f = raw_roi["featured"]
        roi = {
            "cost_rows": [{**r, "monthly": money(round(r["monthly"]), cur)} for r in raw_roi["cost_rows"]],
            "monthly_loss": money(round(raw_roi["monthly_loss"]), cur),
            "annual_loss": money(round(raw_roi["annual_loss"], -2), cur),
            "annual_recovered": money(round(raw_roi["annual_recovered"], -2), cur),
            "recovery_pct": f"{raw_roi['recovery_rate']:.0%}",
            "featured": {
                "name": f["name"],
                "year_one": money(f["year_one_cost"], cur),
                "multiple": f"{f['roi_multiple']:g}×" if f["roi_multiple"] is not None else "n/a",
                "payback": months(f["payback_months"]),
            },
        }

    featured_opt = next((o for o in options if o.get("recommended")), options[len(options) // 2])
    if featured_opt.get("display_price"):
        plan_value, plan_note = featured_opt["setup"], f"{featured_opt['name']}: {featured_opt['price_note']}"
    elif featured_opt["monthly_fee"]:
        plan_value = f"{featured_opt['setup']} + {money(featured_opt['monthly_fee'], cur)}/mo"
        plan_note = f"{featured_opt['name']}: setup fee plus monthly"
    else:
        plan_value, plan_note = featured_opt["setup"], featured_opt["name"]
    deal = [{"label": "Recommended plan" if len(options) > 1 else "Investment", "value": plan_value, "note": plan_note}]
    if roi:
        deal += [{"label": "Year-one return", "value": roi["featured"]["multiple"],
                  "note": f"{roi['annual_recovered']} a year recovered, conservatively"},
                 {"label": "Pays for itself in", "value": roi["featured"]["payback"], "note": "counting the setup fee"}]
    else:
        deal += [{"label": "Sign by", "value": fmt_date(valid_until), "note": "this proposal’s validity date"},
                 {"label": "Kickoff", "value": fmt_date(kickoff), "note": "first working session"}]

    about = profile.get("about") or {}
    show_about = bool(about.get("case_studies") or about.get("testimonials"))
    keys = ["summary", "today", "build", "scope", "investment"] + (["about"] if show_about else []) + ["next"]

    wfs = client["workflows"]
    contact = profile["contact"]
    agency = {**profile["agency"], "logo_uri": data_uri(profile["agency"].get("logo_path"))}
    urgency = (client.get("urgency_note") or "").strip()
    if urgency and urgency[-1] not in ".!?":
        urgency += "."

    team = profile.get("team") or [contact["name"]]
    # Balance workflows across pages instead of leaving a lone one on the last page.
    # The video block takes about one workflow's space on the last page.
    slots = len(client["workflows"]) + (1 if "video" in client else 0)
    n_pages = max(1, math.ceil(slots / WORKFLOWS_PER_PAGE))
    base, extra = divmod(len(client["workflows"]), n_pages)
    page_sizes = [base + (1 if i < extra else 0) for i in range(n_pages)]
    video = None
    if "video" in client:
        v = client["video"] or {}
        video = {
            "url": (v.get("url") or "").strip(),
            "heading": v.get("heading") or "We mapped out your build before applying",
            "text": v.get("text") or "Watch the 2-minute walkthrough of exactly what we’d build for you. It’s yours free, whether we work together or not.",
        }
        if not video["url"]:
            print("WARN  Video link is blank: the walkthrough block shows an empty line. Add video.url before sending.")
    return {
        "css": (TEMPLATES_DIR / "styles" / f"{STYLE}.css").read_text(encoding="utf-8"),
        "theme": build_theme(client, profile, font_override),
        "team_names": " & ".join(team) if len(team) <= 2 else ", ".join(team[:-1]) + " & " + team[-1],
        "agency": agency,
        "contact": contact,
        "contact_bits": [b for b in (contact.get("email"), contact.get("phone"), agency.get("booking_link") or agency.get("website")) if b],
        "client": {**client["client"], "logo_uri": data_uri(client["client"].get("logo_path"))},
        "proposal": {"number": number, "date": fmt_date(prop_date), "valid_until": fmt_date(valid_until),
                     "sign_by": fmt_date(valid_until), "kickoff": fmt_date(kickoff)},
        "call_date": fmt_date(date.fromisoformat(client["call"]["date"])),
        "source": ({"cite": "job post", "from": "your job post"} if client["call"].get("source") == "job_post"
                   else {"cite": "discovery call", "from": "our call"}),
        "headline": split_headline(client["headline"], client.get("headline_highlight")),
        "subheadline": client.get("subheadline", ""),
        "proof_line": client.get("proof_line", ""),
        "video": video,
        "executive_summary": client["executive_summary"],
        "outcomes": client.get("outcomes", []),
        "deal": deal,
        "current_state": client["current_state"],
        "roi": roi,
        "workflow_pages": [wfs[sum(page_sizes[:i]):sum(page_sizes[:i + 1])] for i in range(len(page_sizes))],
        "timeline": pick("timeline"),
        "included": pick("included"),
        "not_included": pick("not_included"),
        "client_responsibilities": pick("client_responsibilities"),
        "options": options,
        "payment_terms": client.get("payment_terms") or defaults["payment_terms"],
        "guarantee": client.get("guarantee") or defaults.get("guarantee", ""),
        "ai_terms": defaults.get("ai_terms", []),
        "about": about,
        "show_about": show_about,
        "urgency_note": urgency,
        "sec_no": {k: i + 1 for i, k in enumerate(keys)},
    }, raw_roi


def render_pdf(html_path, pdf_path, font):
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.emulate_media(media="print")
        page.goto(html_path.resolve().as_uri(), wait_until="networkidle")
        page.evaluate("document.fonts.ready.then(() => true)")
        page.evaluate("window.layoutReady ? window.layoutReady : true")  # page-filling spacing runs after fonts load
        fonts_ok = page.evaluate(f"document.fonts.check('600 16px \"{font}\"')")
        overflow = page.evaluate("""() => [...document.querySelectorAll('.sheet')].map((s, i) => {
            const pg = s.querySelector('.pg');
            return pg.scrollHeight > pg.clientHeight + 1 ? {page: i + 1, over_px: pg.scrollHeight - pg.clientHeight} : null;
        }).filter(Boolean)""")
        page.pdf(path=str(pdf_path), print_background=True, prefer_css_page_size=True,
                 margin={"top": "0", "right": "0", "bottom": "0", "left": "0"})
        pages = page.evaluate("document.querySelectorAll('.sheet').length")
        browser.close()
    return pages, overflow, fonts_ok


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        sys.exit("Usage: py execution/render_proposal.py <path/to/client_data.json> [--html-only]")
    data_path = Path(args[0])
    out_dir = data_path.parent
    client = load_json(data_path)
    profile = load_profile()

    errors, warnings = validate(client, profile)
    for w in warnings:
        print(f"WARN  {w}")
    if errors:
        for e in errors:
            print(f"ERROR {e}")
        sys.exit(1)

    font_override = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--font=")), None)
    ctx, raw_roi = build_context(client, profile, font_override)
    (out_dir / "roi.json").write_text(json.dumps(raw_roi, indent=2), encoding="utf-8")

    env = Environment(loader=FileSystemLoader(TEMPLATES_DIR), autoescape=True, undefined=StrictUndefined,
                      trim_blocks=True, lstrip_blocks=True)
    html = env.get_template("proposal.html.j2").render(**ctx)
    html_path = out_dir / "proposal.html"
    html_path.write_text(html, encoding="utf-8")
    print(f"Wrote {html_path}")
    if "--html-only" in sys.argv:
        return

    pdf_path = out_dir / "proposal.pdf"
    pages, overflow, fonts_ok = render_pdf(html_path, pdf_path, ctx["theme"]["font"])
    if not fonts_ok:
        print(f"WARN  {ctx['theme']['font']} did not load (offline or misspelled?). The PDF used a fallback font.")
    if overflow:
        for o in overflow:
            print(f"ERROR page {o['page']} overflows by {o['over_px']}px: shorten that page's text or split it")
        print(f"PDF written for inspection only: {pdf_path}")
        sys.exit(1)

    DELIVERABLES_DIR.mkdir(exist_ok=True)
    company = "".join(ch for ch in client["client"]["company"] if ch not in '<>:"/\\|?*').strip()
    final = DELIVERABLES_DIR / f"Proposal - {company} - {client.get('proposal_date') or date.today().isoformat()}.pdf"
    shutil.copyfile(pdf_path, final)
    print(f"Wrote {pdf_path} ({pages} pages)")
    print(f"Deliverable: {final}")


if __name__ == "__main__":
    main()
