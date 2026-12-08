"""Shared helpers for the proposal scripts."""
import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
PROFILE_PATH = ROOT / "config" / "agency_profile.yaml"
SCHEMA_PATH = ROOT / "schemas" / "client_data.schema.json"
TEMPLATES_DIR = ROOT / "templates"
TMP_DIR = ROOT / ".tmp"
DELIVERABLES_DIR = ROOT / "deliverables"


def load_profile():
    with open(PROFILE_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def money(n, cur="$"):
    """$4,800 for whole amounts, $4,800.50 otherwise."""
    if n is None:
        return ""
    if abs(n - round(n)) < 0.005:
        return f"{cur}{round(n):,}"
    return f"{cur}{n:,.2f}"


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def initials(text):
    words = [w for w in re.split(r"[^A-Za-z0-9]+", text) if w and w.lower() not in {"and", "the", "of", "inc", "llc", "ltd"}]
    return "".join(w[0] for w in words[:3]).upper() or "X"


# ---------- colour helpers (theme contrast) ----------
def _hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _rgb_to_hex(rgb):
    return "#" + "".join(f"{max(0, min(255, round(c))):02X}" for c in rgb)


def luminance(h):
    def lin(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in _hex_to_rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def darken_until(color, against, target):
    """Darken `color` in small steps until it reaches `target` contrast against `against`."""
    rgb = _hex_to_rgb(color)
    for _ in range(60):
        h = _rgb_to_hex(rgb)
        if contrast(h, against) >= target:
            return h
        rgb = tuple(c * 0.96 for c in rgb)
    return _rgb_to_hex(rgb)
