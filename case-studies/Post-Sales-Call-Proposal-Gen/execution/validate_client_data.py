"""Check a client_data.json against the schema plus rules the schema can't express.

Usage:
    py execution/validate_client_data.py .tmp/<client-slug>/client_data.json
Exit code 0 = OK (warnings may still print), 1 = errors that must be fixed before rendering.
"""
import json
import re
import sys

from jsonschema import Draft202012Validator, FormatChecker

from common import SCHEMA_PATH, load_json, load_profile

sys.stdout.reconfigure(encoding="utf-8")

PLACEHOLDER = re.compile(r"TODO|TBD|\[[A-Z _]+\]|lorem ipsum|XXX", re.IGNORECASE)


def _walk_strings(obj, path=""):
    if isinstance(obj, str):
        yield path, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if k != "internal":
                yield from _walk_strings(v, f"{path}.{k}" if path else k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _walk_strings(v, f"{path}[{i}]")


def validate(client, profile):
    errors, warnings = [], []

    schema = load_json(SCHEMA_PATH)
    for e in Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(client):
        loc = "/".join(str(p) for p in e.absolute_path) or "(root)"
        errors.append(f"{loc}: {e.message}")
    if errors:
        return errors, warnings  # semantic checks assume a schema-valid shape

    for path, s in _walk_strings(client):
        if PLACEHOLDER.search(s):
            errors.append(f"{path}: still contains a placeholder ({s[:60]!r})")

    hl, hi = client["headline"], client.get("headline_highlight")
    if hi and hi not in hl:
        errors.append(f"headline_highlight {hi!r} is not part of the headline")

    opts = client["options"]
    rec = [o["name"] for o in opts if o.get("recommended")]
    if len(rec) > 1:
        errors.append(f"Only one option can be recommended (got {', '.join(rec)})")
    if len(opts) > 1 and not rec:
        warnings.append("Several options but none marked recommended: the middle one is used for the ROI box")
    names = [o["name"] for o in opts]
    if len(set(names)) != len(names):
        errors.append("Option names must be unique")

    if not client.get("cost_items"):
        warnings.append("No cost_items: the cost-of-inaction table and ROI box will be hidden")
    if not client.get("outcomes"):
        warnings.append("No outcomes: the summary page will show only the summary text and the deal box")
    if not client["current_state"].get("quote"):
        warnings.append("No quote from the call: proposals land better with the client's own words")

    a, c = profile["agency"], profile["contact"]
    if a["name"].strip().lower() == "your agency" or c["name"].strip().lower() == "your name":
        warnings.append("config/agency_profile.yaml still has placeholder agency/contact names")

    for n in (client.get("internal") or {}).get("review_notes", []):
        warnings.append(f"REVIEW: {n}")

    return errors, warnings


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: py execution/validate_client_data.py <path/to/client_data.json>")
    try:
        client = load_json(sys.argv[1])
    except json.JSONDecodeError as e:
        print(f"ERROR: not valid JSON: {e}")
        sys.exit(1)
    errors, warnings = validate(client, load_profile())
    for w in warnings:
        print(f"WARN  {w}")
    for e in errors:
        print(f"ERROR {e}")
    if errors:
        print(f"\n{len(errors)} error(s). Fix them before rendering.")
        sys.exit(1)
    print("OK: client data is valid.")


if __name__ == "__main__":
    main()
