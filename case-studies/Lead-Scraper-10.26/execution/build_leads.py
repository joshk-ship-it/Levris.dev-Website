"""Build the leads CSV from Claude's judgments plus scraped site data.

Usage: py execution/build_leads.py [judgments.json]

Reads .tmp/lead_judgments.json (name/area/services/status/notes per domain) and the
matching .tmp/sites/<domain>.json from extract_site.py. Email and phone are taken
ONLY from the scraped data; an override in the judgments file must either be blank
or appear in the scraped list, otherwise the script stops. Writes .tmp/leads.csv
and .tmp/excluded.csv.
"""

import csv
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
TMP = ROOT / ".tmp"
LEAD_COLUMNS = [
    "Business Name", "Website URL", "City / Service Area", "Services Offered",
    "Business Email", "Business Phone", "Source URL", "Domain",
    "Lead Status", "Qualification Notes", "Date Found",
    "Validation Status", "Validation Notes", "Last Validated",
]


def pick(field, lead, scraped_values):
    """Use the override if given (must be blank or scraped), else the best scraped value.

    For email, an address on the business's own domain wins over free-mail/other domains.
    """
    if field in lead:
        value = lead[field]
        if value and value not in scraped_values:
            sys.exit(f"{lead['domain']}: {field} override '{value}' was not found on the site")
        return value
    if field == "email":
        own = [e for e in scraped_values if e.split("@")[-1].endswith(lead["domain"])]
        if own:
            return own[0]
    return scraped_values[0] if scraped_values else ""


def main(judgments_path):
    data = json.loads(Path(judgments_path).read_text(encoding="utf-8"))
    rows, seen = [], set()
    for lead in data["leads"]:
        domain = lead["domain"]
        if domain in seen:
            sys.exit(f"duplicate domain in judgments: {domain}")
        seen.add(domain)
        site_file = TMP / "sites" / f"{domain}.json"
        site = json.loads(site_file.read_text(encoding="utf-8")) if site_file.exists() else {}
        # Merge whole-site results from deep_email_scan.py (privacy/FAQ/careers pages etc.)
        deep_file = TMP / "sites" / f"{domain}.deep.json"
        if deep_file.exists():
            deep = json.loads(deep_file.read_text(encoding="utf-8"))
            site["emails"] = site.get("emails", []) + [e for e in deep["emails"] if e not in site.get("emails", [])]
            site["phones"] = site.get("phones", []) + [p for p in deep["phones"] if p not in site.get("phones", [])]
        final_url = site.get("final_url") or f"https://{domain}/"
        parsed = urlparse(final_url)
        rows.append({
            "Business Name": lead["name"],
            "Website URL": f"{parsed.scheme}://{parsed.netloc}/",
            "City / Service Area": lead["area"],
            "Services Offered": lead["services"],
            "Business Email": pick("email", lead, site.get("emails", [])),
            "Business Phone": pick("phone", lead, list(dict.fromkeys(site.get("phones", [])))),
            "Source URL": final_url,
            "Domain": domain,
            "Lead Status": lead["status"],
            "Qualification Notes": lead["notes"],
            "Date Found": data["date_found"],
            "Validation Status": "", "Validation Notes": "", "Last Validated": "",
        })

    with open(TMP / "leads.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=LEAD_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    with open(TMP / "excluded.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["Business Name", "Domain", "Reason", "Date Checked"])
        writer.writeheader()
        for ex in data["excluded"]:
            writer.writerow({"Business Name": ex["name"], "Domain": ex["domain"], "Reason": ex["reason"], "Date Checked": data["date_found"]})

    statuses = {}
    for r in rows:
        statuses[r["Lead Status"]] = statuses.get(r["Lead Status"], 0) + 1
    print(f"leads: {len(rows)} {statuses}")
    print(f"with email: {sum(1 for r in rows if r['Business Email'])}, with phone: {sum(1 for r in rows if r['Business Phone'])}")
    print(f"excluded: {len(data['excluded'])}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else TMP / "lead_judgments.json")
