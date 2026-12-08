"""Cost-of-inaction and ROI maths for a proposal.

Usage:
    py execution/calc_roi.py .tmp/<client-slug>/client_data.json
Writes .tmp/<client-slug>/roi.json next to the input and prints a summary.

Returns roi = None when the client data has no cost_items; the template then hides every ROI section.
"""
import json
import sys
from pathlib import Path

from common import load_profile, money, load_json

sys.stdout.reconfigure(encoding="utf-8")


def _fmt_num(n):
    return f"{n:g}" if n != int(n) else f"{int(n)}"


def cost_item(item, weeks_per_month, cur):
    t = item["type"]
    if t == "hours":
        monthly = item["hours_per_week"] * weeks_per_month * item["hourly_cost"]
        math = (f"{_fmt_num(item['hours_per_week'])} hrs/wk × {weeks_per_month:g} wk × "
                f"{money(item['hourly_cost'], cur)}/hr")
    elif t == "missed_revenue":
        unit = item.get("count_label", "per week")
        conv = item.get("conversion_label", "that convert")
        monthly = item["count_per_week"] * weeks_per_month * item["conversion_rate"] * item["value"]
        math = (f"{_fmt_num(item['count_per_week'])} {unit}/wk × {weeks_per_month:g} wk × "
                f"{item['conversion_rate'] * 100:g}% {conv} × {money(item['value'], cur)}")
    elif t == "monthly":
        monthly = item["monthly_amount"]
        math = item.get("math_note", "")
    else:
        raise ValueError(f"Unknown cost item type: {t}")
    return {"label": item["label"], "math": math, "monthly": round(monthly, 2)}


def option_roi(opt, annual_recovered, monthly_recovered):
    year_one_cost = opt["setup_fee"] + 12 * opt["monthly_fee"]
    multiple = annual_recovered / year_one_cost if year_one_cost else None
    net_monthly = monthly_recovered - opt["monthly_fee"]
    if opt["setup_fee"] == 0:
        payback = 0.0 if net_monthly > 0 else None
    else:
        payback = opt["setup_fee"] / net_monthly if net_monthly > 0 else None
    return {
        "name": opt["name"],
        "year_one_cost": year_one_cost,
        "roi_multiple": round(multiple, 1) if multiple is not None else None,
        "payback_months": round(payback, 1) if payback is not None else None,
    }


def featured_option(options):
    """The option the ROI box is about: the recommended one, else the only one, else the middle one."""
    for o in options:
        if o.get("recommended"):
            return o
    return options[len(options) // 2]


def calculate(client, profile):
    items = client.get("cost_items") or []
    if not items:
        return None
    wpm = profile["proposal"]["weeks_per_month"]
    cur = profile["proposal"]["currency_symbol"]
    rate = client.get("recovery_rate", profile["roi"]["recovery_rate"])

    rows = [cost_item(i, wpm, cur) for i in items]
    monthly_loss = sum(r["monthly"] for r in rows)
    monthly_recovered = monthly_loss * rate
    annual_recovered = monthly_recovered * 12
    per_option = [option_roi(o, annual_recovered, monthly_recovered) for o in client["options"]]
    featured = featured_option(client["options"])["name"]

    return {
        "cost_rows": rows,
        "monthly_loss": round(monthly_loss, 2),
        "annual_loss": round(monthly_loss * 12, 2),
        "recovery_rate": rate,
        "monthly_recovered": round(monthly_recovered, 2),
        "annual_recovered": round(annual_recovered, 2),
        "options": per_option,
        "featured": next(o for o in per_option if o["name"] == featured),
    }


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: py execution/calc_roi.py <path/to/client_data.json>")
    path = Path(sys.argv[1])
    client = load_json(path)
    profile = load_profile()
    roi = calculate(client, profile)
    out = path.with_name("roi.json")
    out.write_text(json.dumps(roi, indent=2), encoding="utf-8")

    if roi is None:
        print("No cost_items: ROI sections will be hidden.")
        return
    cur = profile["proposal"]["currency_symbol"]
    for r in roi["cost_rows"]:
        print(f"  {r['label']:<36} {money(round(r['monthly']), cur):>10}/mo   ({r['math']})")
    print(f"  {'Total loss':<36} {money(round(roi['monthly_loss']), cur):>10}/mo   {money(round(roi['annual_loss']), cur)}/yr")
    print(f"  Recovered at {roi['recovery_rate']:.0%}: {money(round(roi['annual_recovered']), cur)}/yr")
    for o in roi["options"]:
        pb = f"{o['payback_months']} mo" if o["payback_months"] is not None else "never (monthly fee exceeds recovered value)"
        print(f"  {o['name']:<10} year one {money(o['year_one_cost'], cur):>9}  ROI {o['roi_multiple']}×  payback {pb}")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
