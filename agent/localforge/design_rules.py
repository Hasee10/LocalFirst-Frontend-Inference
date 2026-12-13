"""Deterministic visual intelligence (Phase B2/C/D) — zero inference tokens.

The local model decides brand, story, palette, art DIRECTION and per-section content. This module turns
those decisions into a coherent COMPOSITION using explicit, inspectable rules, so the 4B model never
spends tokens on layout arithmetic:
  - direction fallback (when absent) from the brief's words and the display family;
  - per-section composition variants that suit the direction AND the content shape (item counts);
  - background rhythm (no two adjacent tinted/dark bands, confident dark close);
  - scene-family upgrade for legacy 'primitive' scenes from brief semantics;
  - design candidates: alternative directions/compositions of the SAME content (0 extra tokens);
  - a transparent heuristic quality score used to rank candidates (NOT an aesthetic judgement).
Mandatory structure (section count/order/types from the brief) is never changed here.
"""
from __future__ import annotations
import copy, re
from .modes import contrast

DIRECTIONS = ["swiss", "cinematic", "editorial", "architectural", "luxe", "technical"]

# Ordered preferences per direction (first = default; candidates walk further down the lists).
RULES = {
    "swiss": {"hero": ["monumental", "offset", "fullbleed"], "feature-grid": ["index", "bento", "cards"],
              "editorial": ["statement", "column"], "showcase": ["alternating", "cinematic", "gallery"],
              "process": ["timeline", "list"], "metrics": ["ruled", "row"], "cta": ["split", "banner"],
              "scene": ["framed", "fullbleed"], "hero_bg": None},
    "cinematic": {"hero": ["fullbleed", "offset", "monumental"], "feature-grid": ["bento", "cards", "index"],
                  "editorial": ["statement", "column"], "showcase": ["cinematic", "gallery", "alternating"],
                  "process": ["timeline", "list"], "metrics": ["ruled", "row"], "cta": ["monumental", "split"],
                  "scene": ["fullbleed", "framed"], "hero_bg": "ink"},
    "editorial": {"hero": ["offset", "split-left", "editorial-centered"], "feature-grid": ["index", "cards", "bento"],
                  "editorial": ["statement", "column"], "showcase": ["alternating", "gallery", "cinematic"],
                  "process": ["list", "timeline"], "metrics": ["row", "ruled"], "cta": ["banner", "split"],
                  "scene": ["framed", "fullbleed"], "hero_bg": None},
    "architectural": {"hero": ["monumental", "fullbleed", "offset"], "feature-grid": ["index", "bento", "cards"],
                      "editorial": ["statement", "column"], "showcase": ["gallery", "cinematic", "alternating"],
                      "process": ["timeline", "list"], "metrics": ["ruled", "row"], "cta": ["split", "monumental"],
                      "scene": ["fullbleed", "framed"], "hero_bg": None},
    "luxe": {"hero": ["editorial-centered", "fullbleed", "offset"], "feature-grid": ["cards", "index", "bento"],
             "editorial": ["column", "statement"], "showcase": ["cinematic", "alternating", "gallery"],
             "process": ["list", "timeline"], "metrics": ["row", "ruled"], "cta": ["monumental", "banner"],
             "scene": ["fullbleed", "framed"], "hero_bg": None},
    "technical": {"hero": ["split-right", "offset", "monumental"], "feature-grid": ["bento", "cards", "index"],
                  "editorial": ["column", "statement"], "showcase": ["gallery", "alternating", "cinematic"],
                  "process": ["timeline", "list"], "metrics": ["ruled", "row"], "cta": ["banner", "split"],
                  "scene": ["framed", "fullbleed"], "hero_bg": "panel"},
}
# Contrasting alternatives for candidate exploration (different structure + typography, same content).
ALTERNATIVES = {
    "swiss": ["architectural", "editorial", "cinematic"], "cinematic": ["technical", "luxe", "swiss"],
    "editorial": ["luxe", "swiss", "architectural"], "architectural": ["swiss", "cinematic", "technical"],
    "luxe": ["editorial", "cinematic", "swiss"], "technical": ["swiss", "cinematic", "architectural"],
}
_KEYWORDS = [("swiss", r"\bswiss\b|\binternational style\b|\bgrid[- ]based\b"),
             ("architectural", r"\barchitect\w*|\bblueprint\b|\bstructural\b"),
             ("editorial", r"\beditorial\b|\bmagazine\b|\bjournal\b|\bstorytelling\b"),
             ("luxe", r"\bluxury\b|\bluxe\b|\bboutique\b|\bcouture\b|\bhospitality\b"),
             ("cinematic", r"\bcinematic\b|\bimmersive\b|\bdark mode\b|\bnoir\b"),
             ("technical", r"\bdeveloper\b|\bapi\b|\binfrastructure\b|\bdevtools?\b|\btechnical\b")]
_FAMILY_HINTS = [("assembly", r"\bhardware\b|\bdevice\b|\bindustrial\b|\bmanufactur\w*|\bcomponent\b|\brobot\w*"),
                 ("monolith", r"\barchitect\w*|\bstudio\b|\bspatial\b|\bbuilding\b|\breal estate\b"),
                 ("orbital", r"\bdata\b|\bai\b|\bnetwork\b|\borbit\w*|\bspace\b|\bplatform\b")]


def _lightness(h: str) -> float:
    try:
        r, g, b = (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
        return (max(r, g, b) + min(r, g, b)) / 2
    except Exception:
        return 1.0


def infer_direction(brief: str, display: str) -> tuple[str, str]:
    low = (brief or "").lower()
    for d, rx in _KEYWORDS:
        if re.search(rx, low):
            return d, f"brief keyword ({d})"
    return {"serif": "editorial", "mono": "technical"}.get(display, "swiss"), f"display family ({display})"


def _pick(options: list[str], ok, offset: int) -> str:
    valid = [o for o in options if ok(o)]
    return valid[offset % len(valid)] if valid else options[0]


def compose(page: dict, brief: str = "", offset: int = 0, direction: str | None = None) -> tuple[dict, dict]:
    """Return (new_page, decisions). `offset` walks each preference list (used for candidates)."""
    page = copy.deepcopy(page)
    tokens = page.setdefault("tokens", {})
    src = "model plan"
    d = direction or tokens.get("direction")
    if direction:
        src = "candidate strategy"
    if d not in RULES:
        d, src = infer_direction(brief, tokens.get("display", "grotesk"))
    tokens["direction"] = d
    R = RULES[d]
    decisions = {"direction": d, "direction_source": src, "variants": {}, "backgrounds": {}}

    secs = page.get("sections", [])
    for s in secs:
        c, t = s.get("config", {}), s.get("type")
        if t == "hero":
            scene_on = bool((c.get("scene") or {}).get("enabled"))
            model_layout = c.get("_model_layout") or c.get("layout")
            c["_model_layout"] = model_layout
            ok = lambda o: scene_on or o != "fullbleed"  # noqa: E731
            if offset == 0 and model_layout in R["hero"] and ok(model_layout):
                c["layout"] = model_layout          # the model's choice fits this direction: keep it
            else:
                c["layout"] = _pick(R["hero"], ok, offset)
            sc = c.get("scene") or {}
            if sc.get("enabled") and sc.get("kind") == "primitive":
                for fam, rx in _FAMILY_HINTS:
                    if re.search(rx, (brief or "").lower()):
                        sc["kind"] = fam; break
            if sc.get("enabled"):
                sc.setdefault("lighting", "noir" if d == "cinematic" else "dusk" if d in ("luxe", "editorial") else "studio")
                sc.setdefault("framing", "wide" if c["layout"] == "fullbleed" else "close")
                sc.setdefault("interaction", "both")
            decisions["variants"][s["id"]] = c["layout"]
            continue
        n_items = len(c.get("items") or c.get("steps") or [])
        if t == "feature-grid":
            c["variant"] = _pick(R["feature-grid"], lambda o: (o != "bento" or 4 <= n_items <= 6), offset)
        elif t == "showcase":
            c["variant"] = _pick(R["showcase"], lambda o: (o != "cinematic" or n_items >= 2), offset)
        elif t in ("editorial", "process", "metrics", "cta", "scene"):
            c["variant"] = _pick(R[t], lambda o: True, offset)
        if "variant" in c:
            decisions["variants"][s["id"]] = c["variant"]

    # Background rhythm: hero per direction; CTA dark; tints never adjacent; no two dark bands touch.
    # A "dark" band must be dark RELATIVE to the palette: on a dark-surface palette the surface already is
    # the dark band, and 'ink' would be the LIGHT one (KESTREL 2026-12-13: cinematic hero rendered light).
    pal = tokens.get("palette", {})
    dark_surface = _lightness(pal.get("surface", "#ffffff")) < 0.4
    prev = None
    for i, s in enumerate(secs):
        t = s.get("type")
        if t == "hero":
            bg = R["hero_bg"]
            if dark_surface and bg in ("ink", "panel"):
                bg = None
        elif t == "cta":
            bg = "panel" if prev == "ink" else "ink"
        elif t in ("data-table", "form"):
            bg = None
        elif (t in ("feature-grid", "editorial", "metrics", "process")) and prev in (None, "surface") and i % 2 == 0:
            bg = "tint"
        else:
            bg = None
        if bg and bg == prev:
            bg = None
        if bg:
            s["background"] = bg
        else:
            s.pop("background", None)
        decisions["backgrounds"][s["id"]] = bg or "surface"
        prev = bg or "surface"
    decisions["summary"] = (f"direction={d} ({src}); " +
                            ", ".join(f"{k}:{v}" for k, v in decisions["variants"].items()))
    return page, decisions


def candidates(page: dict, brief: str = "", n: int = 3) -> list[dict]:
    """n meaningfully different compositions of the SAME content: the model's direction first, then
    contrasting directions (different type system, hero composition, section variants, rhythm)."""
    base = page.get("tokens", {}).get("direction") or infer_direction(brief, page.get("tokens", {}).get("display", "grotesk"))[0]
    dirs = [base] + [d for d in ALTERNATIVES.get(base, DIRECTIONS) if d != base]
    out = []
    for k, d in enumerate(dirs[:n]):
        p, dec = compose(page, brief, offset=0 if k == 0 else k, direction=d if k else None)
        out.append({"index": k + 1, "direction": d, "page": p, "decisions": dec, "score": score(p)})
    return out


def _words(s) -> int:
    return len(str(s or "").split())


def score(page: dict) -> dict:
    """Deterministic heuristic checks (each pass/fail with points). Used ONLY to rank candidates; it does
    not measure beauty — human review decides."""
    checks = []
    def add(name, ok, pts, detail=""):
        checks.append({"check": name, "ok": bool(ok), "points": pts if ok else 0, "max": pts, "detail": detail})
    pal = page.get("tokens", {}).get("palette", {})
    try:
        c1 = contrast(pal["ink"], pal["surface"]); c2 = contrast(pal["accentInk"], pal["accent"])
        add("text contrast ink/surface >= 7:1 (AAA body)", c1 >= 7, 10, f"{c1:.1f}:1")
        add("accent button contrast >= 4.5:1 (AA)", c2 >= 4.5, 10, f"{c2:.1f}:1")
    except Exception as e:  # malformed palette
        add("palette parseable", False, 20, str(e))
    secs = page.get("sections", [])
    layouts = [(s.get("type"), s.get("config", {}).get("variant") or s.get("config", {}).get("layout")) for s in secs]
    variety = len(set(layouts)) / max(1, len(layouts))
    add("composition variety (distinct section layouts)", variety >= 0.8, 15, f"{variety:.2f}")
    bgs = [s.get("background") or "surface" for s in secs]
    adj = any(a == b and a != "surface" for a, b in zip(bgs, bgs[1:]))
    add("background rhythm (no adjacent identical bands)", not adj, 10, ",".join(bgs))
    hero = next((s for s in secs if s.get("type") == "hero"), None)
    if hero:
        hc = hero.get("config", {})
        strong = (hc.get("scene") or {}).get("enabled") or hc.get("layout") in ("monumental", "fullbleed", "offset")
        add("hero has a 3D scene or a strong composition", strong, 10, hc.get("layout", ""))
        add("hero title <= 9 words", _words(hc.get("title")) <= 9, 5, str(_words(hc.get("title"))))
    ctas = [i for i, s in enumerate(secs) if s.get("type") == "cta"]
    add("closing CTA in the last two sections", bool(ctas) and ctas[-1] >= len(secs) - 2, 10)
    long_paras = [p for s in secs for p in (s.get("config", {}).get("body") or []) if isinstance(p, str) and _words(p) > 90]
    add("editorial paragraphs <= 90 words", not long_paras, 10, str(len(long_paras)))
    nav = len(page.get("nav", {}).get("links", []))
    add("navigation has 2-5 links", 2 <= nav <= 5, 10, str(nav))
    scenes = sum(1 for s in secs if (s.get("config", {}).get("scene") or {}).get("enabled"))
    add("at most two WebGL scenes (performance)", scenes <= 2, 10, str(scenes))
    total = sum(c["points"] for c in checks); mx = sum(c["max"] for c in checks)
    return {"score": round(100 * total / mx), "checks": checks,
            "note": "deterministic heuristic for ranking; not an aesthetic or human-review score"}
