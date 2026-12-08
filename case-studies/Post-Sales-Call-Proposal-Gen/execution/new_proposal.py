"""Start a new proposal folder for a client.

Usage:
    py execution/new_proposal.py "Halverson Plumbing & Heating"            # from a sales call
    py execution/new_proposal.py "Carlsbad B2B SaaS" --job-post            # from an Upwork job post
Creates .tmp/<client-slug>/ with (fill whichever you have, at least one):
    transcript.txt     the sales-call transcript
    job_post.txt       the client's Upwork listing
    notes.txt          Josh's notes on what the proposal should say (highest priority for emphasis)
    build_brief.md     written by the agent and approved by Josh before client_data.json is filled
    client_data.json   skeleton to fill in from the transcript (TODO values fail validation on purpose)
Refuses to overwrite an existing client_data.json.
"""
import json
import sys
from datetime import date

from common import TMP_DIR, slugify

sys.stdout.reconfigure(encoding="utf-8")

SKELETON = {
    "client": {"company": "", "contact_name": "TODO", "contact_title": "", "contact_email": "", "industry": "", "team_size": ""},
    "call": {"source": "call", "date": "", "attendees": []},
    "proposal_date": "",
    "headline": "TODO: the outcome in their words, under 70 characters",
    "headline_highlight": "",
    "subheadline": "TODO",
    "executive_summary": ["TODO: their problem, what we'll do, the result"],
    "outcomes": [],
    "current_state": {"summary": "TODO", "quote": {"text": "TODO", "speaker": "TODO"}, "stats": [], "tools": []},
    "cost_items": [],
    "workflows": [{"name": "TODO", "when": "TODO", "what_happens": "TODO", "result": "TODO"}],
    "options": [{"name": "TODO", "setup_fee": 0, "monthly_fee": 0, "includes": ["TODO"], "recommended": True}],
    "urgency_note": "",
    "internal": {"decision_makers": [], "budget_signals": "", "objections": [], "review_notes": []},
}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        sys.exit('Usage: py execution/new_proposal.py "Client Company Name" [--job-post]')
    company = args[0].strip()
    job_post = "--job-post" in sys.argv
    folder = TMP_DIR / slugify(company)
    folder.mkdir(parents=True, exist_ok=True)

    for name in ("transcript.txt", "job_post.txt", "notes.txt"):
        f = folder / name
        if not f.exists():
            f.write_text("", encoding="utf-8")

    data = folder / "client_data.json"
    if data.exists():
        sys.exit(f"{data} already exists. Edit it, or delete it to start over.")
    skel = json.loads(json.dumps(SKELETON))
    skel["client"]["company"] = company
    today = date.today().isoformat()
    skel["call"]["date"] = today
    skel["proposal_date"] = today
    if job_post:
        skel["call"] = {"source": "job_post", "date": today, "job_url": ""}
        skel["client"]["contact_name"] = "Hiring manager"
        skel["options"] = [{"name": "Hourly, ongoing", "setup_fee": 0, "monthly_fee": 0, "display_price": "TODO",
                            "price_note": "TODO", "includes": ["TODO"], "recommended": True}]
        skel["payment_terms"] = "TODO: hourly through Upwork"
        skel["guarantee"] = "TODO"
        skel["video"] = {"url": ""}  # Loom walkthrough block under "What we'll build"; blank line until Josh adds the link
    data.write_text(json.dumps(skel, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Created {folder}")
    print("  1. Save the inputs: transcript.txt (call), job_post.txt (Upwork listing), notes.txt (Josh's notes)")
    print("  2. Write build_brief.md and get Josh's OK")
    print(f"  3. Fill in {data.name}, validate, then: py execution/render_proposal.py {data.relative_to(TMP_DIR.parent).as_posix()}")


if __name__ == "__main__":
    main()
