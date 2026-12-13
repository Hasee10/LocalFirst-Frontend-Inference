"""Preference intelligence (Phase B3) — local, private, append-only.

Every candidate selection/rejection is recorded in projects/<name>/feedback.jsonl (git-ignored) with:
brief hash, candidate spec features, deterministic score + checks, technical verification result,
human decision + reason, manual changes since generation, and time until acceptance.

`features()` is a clean, flat representation suitable for a FUTURE learned ranker. No model is trained
here: a trained ranker needs representative engineer feedback, which does not exist yet. Until then
the deterministic ranker (design_rules.score) orders candidates.
"""
from __future__ import annotations
import hashlib, json, os, time
from . import project as proj

FEATURE_VERSION = 1


def _lightness(hex_color: str) -> float:
    try:
        r, g, b = (int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5))
        return round((max(r, g, b) + min(r, g, b)) / 2, 3)
    except Exception:
        return -1.0


def features(spec: dict) -> dict:
    """Flat, model-ready features of a PageSpec (categoricals as strings, numerics as numbers)."""
    tok = spec.get("tokens", {})
    pal = tok.get("palette", {})
    secs = spec.get("sections", [])
    hero = next((s for s in secs if s.get("type") == "hero"), {})
    hc = hero.get("config", {}) if hero else {}
    scene = hc.get("scene") or {}
    f = {
        "v": FEATURE_VERSION,
        "direction": tok.get("direction") or "none",
        "display": tok.get("display"),
        "density": tok.get("density"),
        "surface_lightness": _lightness(pal.get("surface", "")),
        "accent_lightness": _lightness(pal.get("accent", "")),
        "dark_surface": _lightness(pal.get("surface", "#ffffff")) < 0.4,
        "n_sections": len(secs),
        "section_types": "|".join(s.get("type", "") for s in secs),
        "hero_layout": hc.get("layout"),
        "scene_kind": scene.get("kind") if scene.get("enabled") else "none",
        "scene_lighting": scene.get("lighting"),
        "n_dark_bands": sum(1 for s in secs if s.get("background") in ("ink", "panel")),
        "nav_links": len(spec.get("nav", {}).get("links", [])),
    }
    for s in secs:
        v = s.get("config", {}).get("variant")
        if v:
            f[f"variant_{s.get('type')}"] = v
    return f


def brief_hash(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()[:16]


def record(name: str, event: dict) -> str:
    """Append one decision record; returns the file path. Never overwrites earlier records."""
    path = os.path.join(proj.project_dir(name), "feedback.jsonl")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%S"), **event}, ensure_ascii=False) + "\n")
    return path


def load(name: str) -> list[dict]:
    path = os.path.join(proj.project_dir(name), "feedback.jsonl")
    if not os.path.isfile(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def diff_count(a, b) -> int:
    """Number of differing leaf values between two JSON values (manual-change magnitude)."""
    if isinstance(a, dict) and isinstance(b, dict):
        return sum(diff_count(a.get(k), b.get(k)) for k in set(a) | set(b))
    if isinstance(a, list) and isinstance(b, list):
        return sum(diff_count(x, y) for x, y in zip(a, b)) + abs(len(a) - len(b))
    return 0 if a == b else 1
