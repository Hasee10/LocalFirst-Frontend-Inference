"""V3 COMPOSE (multi-section): the local model plans a page, then fills one section at a time.

Two steps keep every call small enough for the 4096-ctx 4B model and make refinement per-section:
  1. PagePlan  — brand, business context, global tokens, and an ordered list of {id,type,intent}.
  2. SectionSpec (one call per section) — the config for that section type, guided by compact design
     knowledge for that type (requirement #5: guidance actually reaches the model and is recorded).

Deterministic code validates every response independently (enums, hex, AA contrast, bounded lists),
assembles the Claude-authored section renderers, wires nav/footer/CTA hrefs, and writes a typed
PageSpec (src/generated/pageSpec.ts). The model never writes JSX/CSS/Three.js. One explicit, logged,
bounded corrective retry per call (disabled when allow_corrective is False); a hard total-call budget
is enforced by the client. Refinement regenerates ONE section without touching the others.
"""
from __future__ import annotations
import json, os, re
from .agent import LocalForgeAgent
from .core import validate_fileops, SafetyError
from . import requirements as rq
from .modes import (ComposeError, complete_palette, approx_tokens,
                    _s, _href, _short_label, _clamp_words, LAYOUTS, MOTIONS, GEOMETRIES, DISPLAYS)

GENERATED_PAGE_PATH = "src/generated/pageSpec.ts"
SECTION_TYPES = list(rq.ALL_TYPES)          # every registered renderer type
DENSITIES = ["compact", "comfortable", "spacious"]
SCENE_KINDS = ["none", "primitive", "orbital", "assembly", "monolith"]
SCENE_MATERIALS = ["metal", "satin", "matte", "ceramic"]
SCENE_LIGHTING = ["studio", "dusk", "noir"]
DIRECTIONS = ["swiss", "cinematic", "editorial", "architectural", "luxe", "technical"]

# Compact, actionable design guidance injected into each section's generation call (not whole skills).
SECTION_GUIDANCE = {
    "hero": "One strong idea; a punchy <=8-word title, a 1-2 sentence lede, one primary CTA. Choose a "
            "layout and (optionally) a 3D scene. Include a short technical meta panel only if it fits.",
    "feature-grid": "3-6 crisp capabilities. Each: a 2-4 word title + one concrete sentence. No filler, no icons.",
    "editorial": "A short narrative: 1-3 tight paragraphs and optionally one memorable pull-quote. Specific, not generic.",
    "showcase": "2-3 product/use-case rows. Each: a one-word tag, a concrete title, one sentence, and the visual "
                "that best explains it (interface, architecture, assembly, signal, bars, nodes).",
    "process": "3-5 ordered steps. Each: an imperative title + one sentence. Logical progression.",
    "metrics": "3-4 headline numbers with short labels. Use real, specific figures from the brief; never invent.",
    "cta": "One clear action and a single compelling sentence. Confident, not salesy.",
    "scene": "A caption that frames a 3D moment in one sentence. Choose motion that suits the brand.",
    "data-table": "4-6 columns and 5-8 rows of clearly EXAMPLE data that matches the domain. Keep cells short.",
    "form": "3-6 fields an operator would really need; label each plainly; mark required fields.",
}

# ---------------------------------------------------------------- plan ------------------------------
# V4 planning (MONOLITH fix): MANDATORY structure comes from the brief (requirements.analyze, zero
# tokens) and is enforced by the schema itself; the model only makes the CREATIVE decisions (brand
# voice, tokens, art direction, ids, intents, nav labels). Shapes, chosen per brief:
#   explicit numbered list -> fixed slots s1..sN, each type a single-value enum (count/order/types locked)
#   marketing, no list     -> required `hero` object + `sections` content list (hero excluded from enum)
#   application interface  -> `sections` list of application types (no marketing hero forced)
# (Probed on Ollama 0.40.16: fixed slots and min/maxItems are enforced — evidence/demos/monolith_fix.)

PAGE_PLAN_SYSTEM = (
    "You are an art director planning a complete website for a brand. You do NOT write code. Return ONE "
    "JSON plan: the brand, a one-line tagline, global colors (a confident surface, a strongly contrasting "
    "ink, and a deep accent that white or near-black text sits on), a display family, an art direction, a "
    "density, a primary link, and the sections. Follow the REQUIRED STRUCTURE exactly when one is given. "
    "For each section give a short id, a one-line 'intent' describing what it should say, and an optional "
    "1-word 'nav' label. Art directions: swiss (grotesk, strict grid, oversized type), cinematic (dark, "
    "full-bleed), editorial (serif magazine), architectural (uppercase, blueprint grid), luxe (light serif, "
    "calm), technical (mono, data-forward)."
)

_STR = {"type": "string"}


def _tokens_schema() -> dict:
    return {"type": "object", "properties": {
        "surface": _STR, "ink": _STR, "accent": _STR,
        "display": {"type": "string", "enum": DISPLAYS},
        "direction": {"type": "string", "enum": DIRECTIONS},
        "density": {"type": "string", "enum": DENSITIES}},
        "required": ["surface", "ink", "accent", "display", "direction", "density"]}


def _sec_item(types: list[str]) -> dict:
    return {"type": "object", "properties": {
        "id": _STR, "type": {"type": "string", "enum": types}, "intent": _STR, "nav": _STR},
        "required": ["id", "type", "intent"]}


def build_plan_schema(req: "rq.Requirements | None" = None) -> dict:
    req = req or rq.Requirements()
    props = {"brand": _STR, "tagline": _STR, "primary_href": _STR, "nav_cta": _STR,
             "tokens": _tokens_schema()}
    required = ["brand", "tagline", "primary_href", "tokens"]
    if req.slots:
        props["slots"] = {"type": "object",
                          "properties": {f"s{s.slot}": _sec_item([s.type]) for s in req.slots},
                          "required": [f"s{s.slot}" for s in req.slots]}
        required.append("slots")
    elif req.kind == "marketing":
        props["hero"] = {"type": "object", "properties": {"id": _STR, "intent": _STR, "nav": _STR},
                         "required": ["id", "intent"]}
        n = (req.count - 1) if req.count else None
        content = [t for t in rq.MARKETING_TYPES if t != "hero"]
        props["sections"] = {"type": "array", "items": _sec_item(content),
                             "minItems": n or 3, "maxItems": n or 6}
        required += ["hero", "sections"]
    else:
        n = req.count
        props["sections"] = {"type": "array", "items": _sec_item(rq.APP_TYPES + ["hero"]),
                             "minItems": n or 2, "maxItems": n or 6}
        required.append("sections")
    return {"type": "object", "properties": props, "required": required}


# Backwards-compatible default (unconstrained marketing brief).
PAGE_PLAN_SCHEMA = build_plan_schema()


def _slug(s: str, fallback: str) -> str:
    v = re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")
    return v[:24] or fallback


def _raw_sections(raw: dict) -> list:
    """Flatten any accepted plan shape (slots / hero+sections / legacy list) into an ordered list."""
    if isinstance(raw.get("slots"), dict):
        slots = raw["slots"]
        keys = sorted((k for k in slots if re.fullmatch(r"s\d+", k)), key=lambda k: int(k[1:]))
        return [slots[k] for k in keys]
    out = []
    if isinstance(raw.get("hero"), dict):
        out.append({**raw["hero"], "type": "hero"})
    secs = raw.get("sections")
    if isinstance(secs, list):
        out.extend(secs)
    return out


def reconcile_sections(sections: list[dict], req: "rq.Requirements", notes: list[str]) -> list[dict]:
    """Make the plan satisfy the brief's mandatory structure WITHOUT another inference call, when that
    is safe (never contradicting the brief); otherwise raise ComposeError with a precise diagnostic."""
    allowed = req.allowed_types() + (["hero"] if req.kind == "application" else [])
    if req.slots:
        want = req.slots
        if len(sections) == len(want):
            for s, w in zip(sections, want):
                if s["type"] != w.type:
                    notes.append(f"slot s{w.slot} '{s['id']}': type {s['type']!r} -> {w.type!r} "
                                 f"(brief requires: {w.text!r})")
                    s["type"] = w.type
        else:
            # Align by type in brief order; synthesize a missing slot from the engineer's own words
            # (the section content is generated by its own call later, so no invented content here).
            pool, out = list(sections), []
            for w in want:
                j = next((k for k, s in enumerate(pool) if s["type"] == w.type), None)
                if j is None:
                    sid = _slug(w.text.split()[0] if w.text else w.type, f"s{w.slot}")
                    out.append({"id": sid, "type": w.type, "intent": w.text, "nav": ""})
                    notes.append(f"slot s{w.slot} missing from plan -> added {w.type!r} from the brief ({w.text!r})")
                else:
                    out.append(pool.pop(j))
            for extra in pool:
                notes.append(f"dropped unrequested section '{extra['id']}' ({extra['type']}); brief fixes {len(want)} sections")
            sections = out
        for s, w in zip(sections, want):
            s["brief"] = w.text
            if w.scene:
                s["scene"] = w.scene
        return sections

    if req.kind == "marketing":
        heroes = [i for i, s in enumerate(sections) if s["type"] == "hero"]
        if not heroes:
            cand = next((i for i, s in enumerate(sections) if s["id"] == "hero" or s["type"] == "scene"), 0)
            notes.append(f"'{sections[cand]['id']}' type {sections[cand]['type']!r} -> 'hero' (marketing plan had no hero)")
            sections[cand]["type"] = "hero"
            heroes = [cand]
        for i in heroes[1:]:
            notes.append(f"duplicate hero '{sections[i]['id']}' -> 'editorial' (a page has one hero)")
            sections[i]["type"] = "editorial"
        h = heroes[0]
        if h != 0:
            notes.append(f"hero '{sections[h]['id']}' moved to first position")
            sections.insert(0, sections.pop(h))
        if req.wants_cta and not any(s["type"] == "cta" for s in sections):
            label = req.cta_label or "the primary action"
            sections.append({"id": "cta", "type": "cta", "intent": f"Primary call to action: {label}", "nav": ""})
            notes.append(f"brief requests a CTA ({label!r}) but plan had none -> appended a 'cta' section")
        if req.wants_3d and sections[0]["type"] == "hero":
            sections[0]["scene"] = req.scene_family or "orbital"
    bad = [s["type"] for s in sections if s["type"] not in allowed]
    if bad:
        raise ComposeError(f"section types {bad} are not allowed for a {req.kind} page; allowed: {allowed}.")
    if req.count is not None and len(sections) != req.count:
        raise ComposeError(f"the brief requires exactly {req.count} sections; plan has {len(sections)} "
                           f"({[s['type'] for s in sections]}) and they cannot be reconciled safely.")
    return sections


def validate_and_complete_plan(raw: dict, req: "rq.Requirements | None" = None, brief: str = "") -> dict:
    req = req or rq.Requirements()
    if not isinstance(raw, dict):
        raise ComposeError("plan is not an object.")
    brand = _s(raw, "brand", 40, "brand", clamp=True)
    tagline = _s(raw, "tagline", 120, "tagline", clamp=True)
    primary = raw.get("primary_href")
    if req.cta_href and re.match(r"^(https?://|mailto:|#|/)", req.cta_href):
        primary = req.cta_href                      # the engineer's explicit URL is mandatory
    if isinstance(primary, str) and re.fullmatch(r"#[0-9a-fA-F]{3,8}", primary.strip()) and req.kind == "application":
        primary = "#main"           # a colour is not a link (NEXORA-KPI plan emitted primary_href '#0A192F')
    if not isinstance(primary, str) or not re.match(r"^(https?://|mailto:|#|/)", primary.strip()):
        raise ComposeError("primary_href is required (http(s)/mailto/#/relative).")
    primary = primary.strip()[:200]
    nav_cta = (req.cta_label[:24] if req.cta_label else
               (_s(raw, "nav_cta", 24, "nav_cta", clamp=True) if raw.get("nav_cta") else "Get started"))
    if req.kind == "application" and not req.wants_cta:
        nav_cta = None          # an internal tool has no marketing CTA unless the brief asks for one
    tk = raw.get("tokens") or {}
    palette = complete_palette(tk.get("surface"), tk.get("ink"), tk.get("accent"))
    if tk.get("display") not in DISPLAYS:
        raise ComposeError(f"tokens.display must be one of {DISPLAYS}.")
    if tk.get("density") not in DENSITIES:
        raise ComposeError(f"tokens.density must be one of {DENSITIES}.")
    direction = tk.get("direction") if tk.get("direction") in DIRECTIONS else None
    display = tk["display"]
    if req.kind == "application":
        # NEXORA-KPI (2026-12-14): an enterprise dashboard was given 'luxe' + serif. Application pages use
        # application-appropriate directions unless the brief explicitly names a marketing direction.
        low = (brief or "").lower()
        if direction in ("luxe", "editorial", "cinematic") and not re.search(rf"\b{direction}\b", low):
            direction = "technical" if re.search(r"\b(?:mono|developer|infrastructure|ops|console)\b", low) else "swiss"
        if re.search(r"\bsans[- ]?serif\b|\bsans\b", low) and display != "grotesk":
            display = "grotesk"
    secs_in = _raw_sections(raw)
    if not isinstance(secs_in, list) or not (2 <= len(secs_in) <= 8):
        raise ComposeError("the plan must contain 2-8 sections.")
    notes: list[str] = []
    seen, sections = set(), []
    for i, s in enumerate(secs_in):
        if not isinstance(s, dict):
            raise ComposeError(f"sections[{i}] is not an object.")
        t = rq.normalize_type(s.get("type"))
        if t is None:
            raise ComposeError(f"sections[{i}].type {s.get('type')!r} is not a registered section type "
                               f"{SECTION_TYPES} (and no known alias).")
        if t != s.get("type"):
            notes.append(f"sections[{i}] type alias {s.get('type')!r} -> {t!r}")
        sid = _slug(s.get("id", ""), f"s{i+1}")
        while sid in seen:
            sid += "-x"
        seen.add(sid)
        sections.append({"id": sid, "type": t,
                         "intent": _s(s, "intent", 160, f"sections[{i}].intent", clamp=True),
                         "nav": _clamp_or_empty(s.get("nav"))})
    sections = reconcile_sections(sections, req, notes)
    # Navigation labels read as words in Title Case (models often emit lowercase ids as labels).
    for s in sections:
        if s.get("nav") and s["nav"] == s["nav"].lower():
            s["nav"] = s["nav"].replace("-", " ").replace("_", " ").title()
    # Navigation: when the model gave no labels, derive them from section ids (deterministic, 0 tokens).
    if not any(s.get("nav") for s in sections):
        for s in sections:
            if s["type"] not in ("hero", "cta") and sum(1 for x in sections if x.get("nav")) < 4:
                s["nav"] = s["id"].replace("-x", "").replace("-", " ").title()[:18]
    if not (3 <= len(sections) <= 8) and req.kind == "marketing":
        raise ComposeError(f"a marketing page needs 3-8 sections (got {len(sections)}).")
    return {"brand": brand, "tagline": tagline, "primary_href": primary, "nav_cta": nav_cta,
            "palette": palette, "display": display, "density": tk["density"], "direction": direction,
            "kind": req.kind, "sections": sections, "normalized": notes}


def _clamp_or_empty(v) -> str:
    return _short_label({"x": v}, "x", "nav") if isinstance(v, str) and v.strip() else ""


# ------------------------------------------------------------- sections -----------------------------

def _str(obj, key, maxlen, label, clamp=True):
    return _s(obj, key, maxlen, label, clamp=clamp)


def _list(obj, key, lo, hi, label, notes=None):
    """Too few items (or not a list) is rejected — padding would mean inventing content. Too many is a
    recoverable defect: keep the first `hi` in the model's own order and log it (zero extra tokens).
    Seen 2026-12-24: a showcase got 5 items because the brief listed 5 practice areas."""
    v = obj.get(key)
    if not isinstance(v, list) or len(v) < lo:
        raise ComposeError(f"{label} must be a list of {lo}-{hi} items (got {len(v) if isinstance(v,list) else 'none'}).")
    if len(v) > hi:
        if notes is not None:
            notes.append(f"{label}: {len(v)} items trimmed to the layout's maximum of {hi}")
        return v[:hi]
    return v


def _scene(kind, geometry, motion, accent, material=None, lighting=None):
    k = kind if kind in SCENE_KINDS else "none"
    spec = {"enabled": k != "none", "kind": "primitive" if k in ("none", "primitive") else k,
            "geometry": geometry if geometry in GEOMETRIES else "icosahedron",
            "color": accent, "wireframe": False, "motion": motion if motion in MOTIONS else "calm"}
    if material in SCENE_MATERIALS:
        spec["material"] = material
    if lighting in SCENE_LIGHTING:
        spec["lighting"] = lighting
    return spec


VISUALS = ["interface", "architecture", "assembly", "signal", "bars", "nodes"]
HERO_LAYOUTS = LAYOUTS + ["fullbleed", "monumental", "offset"]


def section_schema(stype: str, required_scene: str | None = None, forbid_3d: bool = False) -> dict:
    """Schema for one section call. `required_scene` (from the brief) narrows the scene enum to the
    requested family so a requested interactive 3D scene cannot be dropped by the model; `forbid_3d`
    (the brief says "no 3D") narrows it to "none" so the model cannot add one."""
    S = lambda **p: {"type": "object", "properties": p, "required": list(p.keys())}  # noqa: E731
    STR = {"type": "string"}
    scene_enum = ["none"] if forbid_3d else ([required_scene] if required_scene else SCENE_KINDS)
    scene_props = {"sceneKind": {"type": "string", "enum": scene_enum},
                   "sceneMotion": {"type": "string", "enum": MOTIONS},
                   "sceneMaterial": {"type": "string", "enum": SCENE_MATERIALS},
                   "sceneLighting": {"type": "string", "enum": SCENE_LIGHTING}}
    if stype == "hero":
        return {"type": "object", "properties": {
            "eyebrow": STR, "title": STR, "lede": STR, "ctaLabel": STR, "secondaryLabel": STR,
            "layout": {"type": "string", "enum": HERO_LAYOUTS},
            **scene_props,
            "sceneGeometry": {"type": "string", "enum": GEOMETRIES},
            "metaLabel": STR,
            "metaItems": {"type": "array", "items": S(k=STR, v=STR), "maxItems": 4}},
            "required": ["title", "lede", "ctaLabel", "layout"] + (["sceneKind"] if required_scene else [])}
    if stype == "feature-grid":
        return {"type": "object", "properties": {
            "eyebrow": STR, "title": STR, "intro": STR, "columns": {"type": "integer", "enum": [2, 3]},
            "align": {"type": "string", "enum": ["left", "center"]},
            "items": {"type": "array", "items": S(title=STR, body=STR), "minItems": 3, "maxItems": 6}},
            "required": ["title", "items"]}
    if stype == "editorial":
        return {"type": "object", "properties": {
            "kicker": STR, "title": STR, "pullquote": STR,
            "align": {"type": "string", "enum": ["left", "center"]},
            "body": {"type": "array", "items": STR, "minItems": 1, "maxItems": 3}}, "required": ["title", "body"]}
    if stype == "showcase":
        return {"type": "object", "properties": {
            "eyebrow": STR, "title": STR, "alternate": {"type": "boolean"},
            "items": {"type": "array", "items": {"type": "object", "properties": {
                "tag": STR, "title": STR, "body": STR,
                "visual": {"type": "string", "enum": VISUALS}},
                "required": ["title", "body"]}, "minItems": 2, "maxItems": 3}},
            "required": ["items"]}
    if stype == "process":
        return {"type": "object", "properties": {
            "eyebrow": STR, "title": STR, "orientation": {"type": "string", "enum": ["vertical", "horizontal"]},
            "steps": {"type": "array", "items": S(title=STR, body=STR), "minItems": 3, "maxItems": 5}},
            "required": ["title", "steps"]}
    if stype == "metrics":
        return {"type": "object", "properties": {
            "eyebrow": STR, "title": STR, "columns": {"type": "integer", "enum": [2, 3, 4]},
            "items": {"type": "array", "items": S(value=STR, label=STR), "minItems": 2, "maxItems": 4}},
            "required": ["items"]}
    if stype == "cta":
        return {"type": "object", "properties": {
            "title": STR, "body": STR, "ctaLabel": STR,
            "align": {"type": "string", "enum": ["left", "center"]}}, "required": ["title", "ctaLabel"]}
    if stype == "scene":
        sp = dict(scene_props)
        sp["sceneKind"] = {"type": "string", "enum": [required_scene] if required_scene
                           else ["orbital", "assembly", "monolith"]}
        return {"type": "object", "properties": {"eyebrow": STR, "title": STR, "caption": STR, **sp},
                "required": ["caption", "sceneKind"]}
    if stype == "data-table":
        return {"type": "object", "properties": {
            "eyebrow": STR, "title": STR, "intro": STR,
            "columns": {"type": "array", "minItems": 3, "maxItems": 6, "items": S(
                key=STR, label=STR, kind={"type": "string", "enum": ["text", "number", "status"]})},
            "rows": {"type": "array", "minItems": 4, "maxItems": 8, "items": {"type": "array", "items": STR}}},
            "required": ["title", "columns", "rows"]}
    if stype == "form":
        return {"type": "object", "properties": {
            "eyebrow": STR, "title": STR, "intro": STR, "submitLabel": STR,
            "fields": {"type": "array", "minItems": 2, "maxItems": 6, "items": {"type": "object", "properties": {
                "label": STR, "type": {"type": "string", "enum": ["text", "email", "number", "select", "textarea"]},
                "required": {"type": "boolean"}, "options": {"type": "array", "items": STR, "maxItems": 6},
                "placeholder": STR}, "required": ["label", "type"]}}},
            "required": ["title", "fields", "submitLabel"]}
    raise ComposeError(f"unknown section type {stype!r}")


_IDENT = re.compile(r"^[A-Za-z0-9]+(?:_[A-Za-z0-9]+)+$")
_TOKEN_KEYS = {"surface", "ink", "accent", "muted", "panel", "display", "density", "direction", "palette",
               "accentink", "panelink", "font", "color", "colour"}


def _clean_copy(raw: dict, notes: list | None) -> dict:
    """Deterministic semantic cleanup of model copy (0 tokens), logged: identifier-style strings
    ("01_STUDIO_MANIFESTO") become words; design-token dumps are not content."""
    out = dict(raw)
    for k, v in raw.items():
        if isinstance(v, str) and _IDENT.match(v.strip()):
            words = [w for w in v.strip().split("_") if w]
            if words and words[0].isdigit():
                words = words[1:] or words
            nv = " ".join(words).title() if v.isupper() else " ".join(words)
            out[k] = nv
            if notes is not None:
                notes.append(f"{k}: identifier-style {v!r} -> {nv!r}")
    for lk in ("items", "steps"):
        lst = raw.get(lk)
        if isinstance(lst, list):
            out[lk] = [_clean_copy(it, notes) if isinstance(it, dict) else it for it in lst]
    items = raw.get("metaItems")
    if isinstance(items, list):
        kept = [it for it in items if isinstance(it, dict)
                and str(it.get("k", "")).strip().lower().replace("_", "") not in _TOKEN_KEYS
                and not re.fullmatch(r"#[0-9a-fA-F]{3,8}", str(it.get("v", "")).strip())]
        if len(kept) != len(items) and notes is not None:
            notes.append(f"metaItems: dropped {len(items) - len(kept)} design-token entr(y/ies) (not content)")
        out["metaItems"] = kept
    return out


def validate_section(stype: str, raw: dict, ctx: dict) -> dict:
    if isinstance(raw, dict):
        raw = _clean_copy(raw, ctx.setdefault("notes", []) if isinstance(ctx, dict) else None)
    href, accent = ctx["primary_href"], ctx["accent"]
    if stype == "hero":
        cfg = {"title": _str(raw, "title", 90, "title"), "lede": _str(raw, "lede", 240, "lede"),
               "cta": {"label": _str(raw, "ctaLabel", 40, "ctaLabel"), "href": href},
               "layout": raw["layout"] if raw.get("layout") in LAYOUTS else "split-right"}
        if raw.get("eyebrow"):
            cfg["eyebrow"] = _str(raw, "eyebrow", 60, "eyebrow")
        if raw.get("secondaryLabel"):
            cfg["secondary"] = {"label": _clamp_or_empty(raw["secondaryLabel"]) or "Learn more", "href": "#"}
        items = raw.get("metaItems")
        if isinstance(items, list) and items:
            cfg["meta"] = {"label": _short_label(raw, "metaLabel", "metaLabel") if raw.get("metaLabel") else "Details",
                           "items": [{"k": _str(it, "k", 24, "k"), "v": _str(it, "v", 40, "v")}
                                     for it in items[:5] if isinstance(it, dict)]}
        cfg["motion"] = raw.get("sceneMotion") if raw.get("sceneMotion") in MOTIONS else "calm"
        kind = raw.get("sceneKind", "orbital")
        req_scene = ctx.get("required_scene")
        if req_scene and kind != req_scene:
            ctx.setdefault("notes", []).append(f"hero sceneKind {kind!r} -> {req_scene!r} (brief requires 3D)")
            kind = req_scene
        if ctx.get("forbid_3d") and kind != "none":
            # The validator's own default ("orbital" when the model omits sceneKind) must not override
            # an explicit "no 3D" in the brief (2026-12-24: four law-firm pages got 3D they forbade).
            ctx.setdefault("notes", []).append(f"hero sceneKind {kind!r} -> 'none' (brief forbids 3D)")
            kind = "none"
        cfg["scene"] = _scene(kind, raw.get("sceneGeometry"), raw.get("sceneMotion"), accent,
                              raw.get("sceneMaterial"), raw.get("sceneLighting"))
        if cfg["layout"] == "fullbleed" and not cfg["scene"]["enabled"]:
            cfg["layout"] = "monumental"   # a full-bleed hero needs a scene behind it
        return cfg
    if stype == "feature-grid":
        items = _list(raw, "items", 3, 6, "items", ctx.get("notes"))
        return {"title": _str(raw, "title", 80, "title"),
                "eyebrow": _str(raw, "eyebrow", 40, "eyebrow") if raw.get("eyebrow") else "",
                "intro": _str(raw, "intro", 200, "intro") if raw.get("intro") else "",
                "columns": raw.get("columns") if raw.get("columns") in (2, 3) else 3,
                "align": raw.get("align") if raw.get("align") in ("left", "center") else "left",
                "items": [{"title": _str(it, "title", 48, "it.title"), "body": _str(it, "body", 160, "it.body")}
                          for it in items if isinstance(it, dict)]}
    if stype == "editorial":
        body_in = _list(raw, "body", 1, 3, "body", ctx.get("notes"))
        paras = [_clamp_words(p.strip(), 320) for p in body_in if isinstance(p, str) and p.strip()]
        if not paras:
            raise ComposeError("editorial.body needs at least one non-empty paragraph.")
        cfg = {"title": _str(raw, "title", 90, "title"),
               "align": raw.get("align") if raw.get("align") in ("left", "center") else "left",
               "body": paras}
        if raw.get("kicker"):
            cfg["kicker"] = _str(raw, "kicker", 40, "kicker")
        if raw.get("pullquote"):
            cfg["pullquote"] = _str(raw, "pullquote", 160, "pullquote")
            # Drop a body paragraph that merely repeats the pull quote (common small-model echo).
            norm = lambda t: re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()  # noqa: E731
            q = norm(cfg["pullquote"])
            kept = [p for p in cfg["body"] if not (q and (q in norm(p)) and len(norm(p)) <= len(q) + 30)]
            if kept and len(kept) != len(cfg["body"]):
                ctx.setdefault("notes", []).append("editorial: dropped a paragraph that repeated the pull quote")
                cfg["body"] = kept
        return cfg
    if stype == "showcase":
        items = _list(raw, "items", 2, 3, "items", ctx.get("notes"))
        sc_items = []
        for it in items:
            if not isinstance(it, dict):
                continue
            entry = {"tag": _str(it, "tag", 20, "tag") if it.get("tag") else "",
                     "title": _str(it, "title", 60, "it.title"),
                     "body": _str(it, "body", 200, "it.body")}
            if it.get("visual") in VISUALS:
                entry["visual"] = it["visual"]
            sc_items.append(entry)
        return {"eyebrow": _str(raw, "eyebrow", 40, "eyebrow") if raw.get("eyebrow") else "",
                "title": _str(raw, "title", 80, "title") if raw.get("title") else "",
                "alternate": bool(raw.get("alternate", True)), "items": sc_items}
    if stype == "process":
        steps = _list(raw, "steps", 3, 5, "steps", ctx.get("notes"))
        return {"title": _str(raw, "title", 80, "title"),
                "eyebrow": _str(raw, "eyebrow", 40, "eyebrow") if raw.get("eyebrow") else "",
                "orientation": raw.get("orientation") if raw.get("orientation") in ("vertical", "horizontal") else "vertical",
                "steps": [{"title": _str(s, "title", 48, "s.title"), "body": _str(s, "body", 160, "s.body")}
                          for s in steps if isinstance(s, dict)]}
    if stype == "metrics":
        items = _list(raw, "items", 2, 4, "items", ctx.get("notes"))
        return {"eyebrow": _str(raw, "eyebrow", 40, "eyebrow") if raw.get("eyebrow") else "",
                "title": _str(raw, "title", 80, "title") if raw.get("title") else "",
                "columns": raw.get("columns") if raw.get("columns") in (2, 3, 4) else len(items),
                "items": [{"value": _str(it, "value", 16, "value"), "label": _str(it, "label", 40, "label")}
                          for it in items if isinstance(it, dict)]}
    if stype == "cta":
        return {"title": _str(raw, "title", 80, "title"),
                "body": _str(raw, "body", 160, "body") if raw.get("body") else "",
                "cta": {"label": _str(raw, "ctaLabel", 40, "ctaLabel"), "href": href},
                "align": raw.get("align") if raw.get("align") in ("left", "center") else "left"}
    if stype == "scene":
        kind = raw.get("sceneKind", "orbital")
        if ctx.get("required_scene") and kind != ctx["required_scene"]:
            kind = ctx["required_scene"]
        if kind in ("none", "primitive"):
            kind = "orbital"
        return {"eyebrow": _str(raw, "eyebrow", 40, "eyebrow") if raw.get("eyebrow") else "",
                "title": _str(raw, "title", 80, "title") if raw.get("title") else "",
                "caption": _str(raw, "caption", 200, "caption"),
                "scene": _scene(kind, "icosahedron", raw.get("sceneMotion"), accent,
                                raw.get("sceneMaterial"), raw.get("sceneLighting"))}
    if stype == "data-table":
        cols_in = _list(raw, "columns", 3, 6, "columns", ctx.get("notes"))
        cols, keys = [], set()
        for i, c in enumerate(cols_in):
            if not isinstance(c, dict):
                continue
            label = _str(c, "label", 28, "column.label")
            key = _slug(c.get("key") or label, f"c{i+1}")
            while key in keys:
                key += "x"
            keys.add(key)
            cols.append({"key": key, "label": label,
                         "kind": c.get("kind") if c.get("kind") in ("text", "number", "status") else "text"})
        rows_in = _list(raw, "rows", 3, 8, "rows", ctx.get("notes"))
        rows = []
        for r in rows_in:
            if isinstance(r, list) and r:
                cells = [str(v)[:40] for v in r][:len(cols)] + [""] * max(0, len(cols) - len(r))
                rows.append({c["key"]: cells[j] for j, c in enumerate(cols)})
        if len(rows) < 3:
            raise ComposeError("data-table needs at least 3 well-formed rows.")
        return {"eyebrow": _str(raw, "eyebrow", 40, "eyebrow") if raw.get("eyebrow") else "",
                "title": _str(raw, "title", 80, "title"),
                "intro": _str(raw, "intro", 200, "intro") if raw.get("intro") else "",
                "columns": cols, "rows": rows, "searchable": True, "exampleData": True}
    if stype == "form":
        fields_in = _list(raw, "fields", 2, 6, "fields", ctx.get("notes"))
        fields, names = [], set()
        for i, f in enumerate(fields_in):
            if not isinstance(f, dict):
                continue
            label = _str(f, "label", 40, "field.label")
            name = _slug(label, f"f{i+1}")
            while name in names:
                name += "x"
            names.add(name)
            ftype = f.get("type") if f.get("type") in ("text", "email", "number", "select", "textarea") else "text"
            fd = {"name": name, "label": label, "type": ftype, "required": bool(f.get("required"))}
            if ftype == "select":
                opts = [str(o)[:40] for o in (f.get("options") or []) if str(o).strip()][:6]
                if len(opts) < 2:
                    fd["type"] = "text"
                else:
                    fd["options"] = opts
            if f.get("placeholder"):
                fd["placeholder"] = _str(f, "placeholder", 60, "placeholder")
            fields.append(fd)
        return {"eyebrow": _str(raw, "eyebrow", 40, "eyebrow") if raw.get("eyebrow") else "",
                "title": _str(raw, "title", 80, "title"),
                "intro": _str(raw, "intro", 200, "intro") if raw.get("intro") else "",
                "fields": fields, "submitLabel": _str(raw, "submitLabel", 30, "submitLabel")}
    raise ComposeError(f"unknown section type {stype!r}")


# ------------------------------------------------------------- assemble -----------------------------

def _background_for(stype: str, index: int) -> str | None:
    if stype == "cta":
        return "ink"
    if stype in ("feature-grid", "editorial") and index % 2 == 1:
        return "tint"
    return None


def assemble_page(plan: dict, sections: list[dict]) -> dict:
    nav_links = [{"label": s["nav"], "href": "#" + s["id"]} for s in sections if s.get("nav")][:4]
    out_sections = []
    for i, s in enumerate(sections):
        out_sections.append({"id": s["id"], "type": s["type"],
                             **({"background": _background_for(s["type"], i)} if _background_for(s["type"], i) else {}),
                             "config": s["config"]})
    tokens = {"palette": plan["palette"], "display": plan["display"], "density": plan["density"]}
    if plan.get("direction"):
        tokens["direction"] = plan["direction"]
    groups = []
    if nav_links:
        groups.append({"title": "Explore", "links": nav_links})
    if plan.get("nav_cta"):
        groups.append({"title": "Start", "links": [{"label": plan["nav_cta"], "href": plan["primary_href"]}]})
    if plan.get("kind") == "application":
        # Application pages: figures the model writes are illustrative -> label them as example data.
        for s in out_sections:
            if s["type"] == "metrics":
                s["config"]["exampleData"] = True
    return {
        "brand": plan["brand"],
        "tokens": tokens,
        "nav": {"links": nav_links, **({"cta": {"label": plan["nav_cta"], "href": plan["primary_href"]}}
                                       if plan.get("nav_cta") else {})},
        "sections": out_sections,
        "footer": {"blurb": plan["tagline"], "groups": groups, "copyright": f"© 2026 {plan['brand']}"},
    }


def export_project(root, name: str, dest) -> str:
    """Export ONE project as a self-contained, runtime-independent Vite app. Excludes briefs/tasks/refine
    requests and logs; writes only THIS project's PageSpec; resets the legacy hero seed so no other
    project's content can leak. Refuses to overwrite an existing destination."""
    import shutil
    from pathlib import Path
    from . import project as proj
    if not proj.exists(name):
        raise proj.ProjectError(f"no such project {name!r}")
    spec = proj.load_spec(name)
    if spec is None:
        raise proj.ProjectError(f"project {name!r} has no page yet; generate first")
    dest = Path(dest)
    if dest.exists():
        raise proj.ProjectError(f"export dir already exists: {dest} (choose a new path)")
    src = Path(root) / "frontend"
    ignore = shutil.ignore_patterns("node_modules", "dist", "dist-ssr", ".vite", "*.log", "preview.*.log",
                                    "test-results", "*.md",
                                    "*.spec.json", ".env", ".env.*")
    shutil.copytree(src, dest, ignore=ignore)
    gen = dest / "src" / "generated"
    gen.mkdir(parents=True, exist_ok=True)
    (gen / "pageSpec.ts").write_text(page_spec_ts(spec), encoding="utf-8")
    # Sanitize the legacy single-hero seed so no other project's hero spec is carried along.
    (gen / "heroSpec.ts").write_text(
        "// Neutral seed (export): re-exports the Claude-authored sample hero.\n"
        "export { sampleSpec as heroSpec } from '../foundation/sampleSpec'\n", encoding="utf-8")
    # Never carry design candidates (possibly another project's) or stray markdown into an export.
    (gen / "candidates.ts").write_text(
        "import type { PageSpec } from '../foundation/page'\nexport const candidates: PageSpec[] = []\n",
        encoding="utf-8")
    return str(dest)


def page_spec_ts(page: dict) -> str:
    if page.get("kind") == "application":
        from .compose_app import app_spec_ts
        return app_spec_ts(page)
    body = json.dumps(page, indent=2, ensure_ascii=False)
    return ("// GENERATED by LocalForge COMPOSE (multi-section) from a local-model plan + per-section specs.\n"
            "// DO NOT EDIT BY HAND. The design decisions + copy are the LOCAL MODEL's output; the rendered\n"
            "// components are the Claude-authored foundation (src/foundation). Raw: evidence/agent_runs/<ts>.\n"
            "import type { PageSpec } from '../foundation/page'\n\n"
            f"export const pageSpec: PageSpec = {body}\n")


# ------------------------------------------------------------- agent --------------------------------

def _generate_one(agent, system, prompt, schema, tag, validate_fn, cache_prefix=None):
    """One generation with at most one explicit, logged, bounded corrective retry (shared by compose
    and refine). Budget is enforced by the client (BudgetError) — never a silent extra call."""
    feedback, last = "", None
    max_attempts = 1 + (1 if agent.cfg.limits.allow_corrective else 0)
    for i in range(max_attempts):
        in_tok = approx_tokens(system + prompt + feedback)
        # Per-call-kind cap from the model profile (plan vs section); falls back to the run-wide cap.
        kind_cap = (agent.cfg.profile.get("plan_max_tokens") if tag in ("plan", "app_plan") else
                    agent.cfg.profile.get("app_data_max_tokens") if tag.startswith("data_") else None)
        cap = min(int(kind_cap or agent.cfg.limits.max_output_tokens), agent.cfg.num_ctx - in_tok - 96)
        sub = tag if i == 0 else f"{tag}_fix"
        agent._say(f"[compose-page] {sub} | cap={cap} tok" + (" | corrective" if i else ""))
        r = agent.client.generate(prompt + feedback, system=system, num_ctx=agent.cfg.num_ctx,
                                  num_predict=cap, fmt=schema, think=False, tag=sub,
                                  cache_prefix=cache_prefix)
        if r["error"]:
            raise RuntimeError(f"Local inference failed: {r['error']}")
        if r["timing"].get("truncated"):
            raise RuntimeError(f"{tag} output truncated; rejected.")
        raw = json.loads(r["text"])
        try:
            return validate_fn(raw), r["timing"]
        except ComposeError as e:
            last = e
            if i + 1 < max_attempts:
                feedback = f"\n\nYOUR PREVIOUS OUTPUT WAS REJECTED: {e} Return a corrected version."
                agent._say(f"[compose-page] corrective retry queued: {e}")
                continue
            raise
    raise last  # pragma: no cover


_HEX6 = re.compile(r"#[0-9a-fA-F]{6}")


def try_deterministic_refine(spec: dict, request: str):
    """Zero-token refinements: recolor accent/surface/ink, or change display/density. Returns the
    updated PageSpec + a summary, or None if the request needs the model."""
    req = request.lower()
    tokens = spec.get("tokens", {})
    pal = dict(tokens.get("palette", {}))
    changed = []
    hexes = _HEX6.findall(request)
    for key in ("accent", "surface", "ink"):
        if key in req and hexes:
            pal[key] = hexes[0]
            changed.append(f"{key}={hexes[0]}")
            break
    if changed:
        try:
            newpal = complete_palette(pal["surface"], pal["ink"], pal["accent"])
        except ComposeError as e:
            raise SafetyError(f"deterministic recolor rejected: {e}")
        tokens["palette"] = newpal
    for d in DENSITIES:
        if f"density {d}" in req or f"{d} density" in req or f"make it {d}" in req:
            tokens["density"] = d
            changed.append(f"density={d}")
    for d in DISPLAYS:
        if f"{d} font" in req or f"{d} type" in req or f"display {d}" in req:
            tokens["display"] = d
            changed.append(f"display={d}")
    if not changed:
        return None
    spec["tokens"] = tokens
    return spec, ", ".join(changed)


class _PersistMixin:
    """Persist the project spec + history ONLY after build/browser acceptance (post-PASS transaction).
    On failure/interruption/rollback the previous accepted spec, history and generated source are kept
    untouched — generation never mutates project state before it is verified."""

    def _persist_after(self, name, page, event):
        self._pending = (name, page, event)

    def run(self):
        self._pending = None
        report = super().run()
        if report.get("result") == "PASS" and self._pending:
            from . import project as proj
            name, page, ev = self._pending
            proj.save_spec(name, page)
            proj.add_history(name, ev)
            self._say(f"[persist] project '{name}' saved (post-accept transaction).")
        return report


class ComposePageAgent(_PersistMixin, LocalForgeAgent):
    """PRIMARY V3 mode: plan a full page, generate each section, assemble into a typed PageSpec."""

    def __init__(self, cfg, *, project: str | None = None):
        super().__init__(cfg)
        self.target = GENERATED_PAGE_PATH
        self.project = project
        # src/generated/pageSpec.ts must be writable
        from .core import resolve_in_workspace
        resolve_in_workspace(self.ws, self.target, allowed_subdirs=self.cfg.allowed_write_dirs)

    def relevant_files(self, task):
        return []

    def _request_ops(self, task, skills_text, ctx, tag):
        brief = task.strip()
        # 1) Mandatory structure from the brief — deterministic, zero tokens. Conflicts abort HERE,
        #    before the first inference call (RequirementConflict -> clear diagnostic, nothing spent).
        try:
            req = rq.analyze(brief)
        except rq.RequirementConflict as e:
            raise ComposeError(f"brief requirements conflict (no inference spent): {e}")
        self._say(f"[requirements] kind={req.kind} slots={[s.type for s in req.slots] or '-'} "
                  f"count={req.count} 3d={req.scene_family if req.wants_3d else 'no'} cta={req.cta_label!r}")
        from . import compose_app as ca
        if ca.supported(req) and not getattr(self, "legacy_app", False):
            # V5: application briefs compose an ApplicationSpec (additive; marketing path unchanged below).
            spec, meta = ca.compose_application(self, brief, req, _generate_one)
            ops = validate_fileops({"summary": f"COMPOSE APP {spec['brand']}",
                                    "operations": [{"op": "write", "path": self.target, "content": ca.app_spec_ts(spec)}]},
                                   self.cfg.limits)
            if self.project:
                self._persist_after(self.project, spec, {"event": "generate-app", "views": len(spec["views"]),
                                                         "brand": spec["brand"]})
            return ops, meta
        schema = build_plan_schema(req)
        # Compact retrieved design guidance (MiniLM when available, BM25 fallback), bounded by profile.
        guide_txt, guide_ids, retriever = "", [], "none"
        try:
            from . import retrieval
            r = retrieval.get(self.cfg.profile.get("retriever", "auto"))
            retriever = r.name
            guide_txt, guide_ids = retrieval.guidance(brief, k=5, kind=r.name,
                                                      max_chars=int(self.cfg.profile.get("guidance_chars", 600)))
        except Exception as e:  # retrieval must never block generation
            self._say(f"[retrieval] skipped ({type(e).__name__}: {e})")
        if guide_ids:
            self._say(f"[retrieval] {retriever}: {guide_ids}")
        guide_block = f"RELEVANT DESIGN VOCABULARY (registered capabilities):\n{guide_txt}\n" if guide_txt else ""
        plan_prompt = (f"BRAND / DESIGN BRIEF:\n{brief}\n\n{rq.summary(req)}\n{guide_block}"
                       f"Allowed section types: {req.allowed_types()}\nReturn the plan now.")
        plan, pmeta = _generate_one(self, PAGE_PLAN_SYSTEM, plan_prompt, schema, "plan",
                                    lambda raw: validate_and_complete_plan(raw, req, brief))
        for n in plan["normalized"]:
            self._say(f"[plan-normalize] {n}  (0 tokens)")
        self._say(f"[compose-page] plan: {plan['brand']} | direction={plan['direction']} | "
                  f"{len(plan['sections'])} sections {[s['type'] for s in plan['sections']]}")
        token_names = (f"surface/ink/accent are set globally; art direction={plan['direction']}, "
                       f"display={plan['display']}, density={plan['density']}.")
        sections, sec_meta, sec_notes = [], [], []
        for s in plan["sections"]:
            guide = SECTION_GUIDANCE.get(s["type"], "")
            ctxd = {"primary_href": plan["primary_href"], "accent": plan["palette"]["accent"],
                    "required_scene": s.get("scene"), "forbid_3d": req.forbid_3d, "notes": sec_notes}
            must = ""
            if s.get("brief"):
                must += f"\nTHE BRIEF REQUIRES FOR THIS SECTION: {s['brief']}"
            if s.get("scene"):
                must += f"\nTHIS SECTION MUST INCLUDE THE INTERACTIVE 3D SCENE: sceneKind={s['scene']}."
            sys = ("You are an art director writing ONE section of a website for the brand below. You do "
                   "NOT write code — return ONLY this section's JSON content. Be specific and on-brief; "
                   "no lorem, no invented facts beyond the brief.")
            opening = f"BRAND: {plan['brand']}\nTAGLINE: {plan['tagline']}\nBRIEF:\n{brief}\n\n"
            prompt = (opening +
                      f"SECTION TYPE: {s['type']}\nTHIS SECTION SHOULD: {s['intent']}{must}\n"
                      f"DESIGN GUIDANCE: {guide}\n{token_names}\nReturn the section content now.")
            cfg, tmeta = _generate_one(self, sys, prompt, section_schema(s["type"], s.get("scene"), req.forbid_3d),
                                       f"section_{s['id']}",
                                       lambda raw, st=s["type"], c=ctxd: validate_section(st, raw, c),
                                       cache_prefix=opening)
            sections.append({"id": s["id"], "type": s["type"], "nav": s.get("nav", ""), "config": cfg})
            sec_meta.append({"id": s["id"], "type": s["type"], "gen_tokens": tmeta.get("gen_tokens"),
                             "guidance_used": s["type"], "required_scene": s.get("scene")})
        for n in sec_notes:
            self._say(f"[section-normalize] {n}  (0 tokens)")
        page = assemble_page(plan, sections)
        from . import design_rules
        page, decisions = design_rules.compose(page, brief)
        self._say(f"[design] {decisions['summary']}  (deterministic, 0 tokens)")
        content = page_spec_ts(page)
        ops = validate_fileops({"summary": f"COMPOSE PAGE {plan['brand']}",
                                "operations": [{"op": "write", "path": self.target, "content": content}]},
                               self.cfg.limits)
        meta = {"mode": "compose-page", "requirements": req.to_dict(), "plan": plan, "sections": sec_meta,
                "retrieval": {"retriever": retriever, "ids": guide_ids, "chars": len(guide_txt)},
                "normalized": plan["normalized"] + sec_notes, "design": decisions,
                "page_spec": page, "guidance_used": [m["guidance_used"] for m in sec_meta]}
        # Persistence is deferred to the post-accept transaction (run()); never before verification.
        if self.project:
            self._persist_after(self.project, page, {"event": "generate", "sections": len(sections),
                                                     "brand": plan["brand"]})
        return ops, meta


REFINE_SECTION_SYSTEM = (
    "You are refining ONE section of an existing website. You do NOT write code — return ONLY the full "
    "updated JSON content for this section (all fields, not a diff). Apply the refinement request while "
    "keeping the section coherent and on-brief. No lorem, no invented facts.")


class RefinePageAgent(_PersistMixin, LocalForgeAgent):
    def _refine_app(self, spec, task):
        """Applications: theme / density / accent are zero-token; a widget refinement regenerates ONLY that
        widget (one call). Filters, sorting, search and theme toggling are runtime UI (no inference)."""
        from . import compose_app as ca, project as proj
        det = ca.try_deterministic_app_refine(json.loads(json.dumps(spec)), task)
        if det is not None:
            page, summary = det
            self._say(f"[refine] deterministic (0 tokens): {summary}")
            meta = {"mode": "refine-app", "deterministic": True, "summary": summary}
        else:
            if not self.section:
                ids = [w["id"] for v in spec["views"] for w in v["widgets"]]
                raise SafetyError(f"this refinement needs --section <widget-id> (no deterministic rule matched). Widgets: {ids}")
            bp = os.path.join(proj.project_dir(self.project), "BRIEF.md")
            brief = open(bp, encoding="utf-8-sig").read() if os.path.isfile(bp) else ""
            page, m = ca.refine_widget(self, spec, self.section, task, brief, _generate_one)
            for n in m["normalized"]:
                self._say(f"[app-normalize] {n}  (0 tokens)")
            self._say(f"[refine] regenerated widget '{self.section}'; all other widgets, data and theme untouched.")
            meta = {"mode": "refine-app", "deterministic": False, **m}
        ops = validate_fileops({"summary": f"REFINE {self.project}",
                                "operations": [{"op": "write", "path": self.target, "content": ca.app_spec_ts(page)}]},
                               self.cfg.limits)
        self._persist_after(self.project, page, {"event": "refine", "section": self.section,
                                                 "deterministic": meta.get("deterministic")})
        return ops, meta

    """Per-section refinement: a zero-token deterministic edit when possible, otherwise regenerate ONLY
    the named section (one call). Other sections and their manual edits are preserved untouched."""

    def __init__(self, cfg, *, project: str, section: str | None = None):
        super().__init__(cfg)
        self.project = project
        self.section = section
        self.target = GENERATED_PAGE_PATH
        from .core import resolve_in_workspace
        resolve_in_workspace(self.ws, self.target, allowed_subdirs=self.cfg.allowed_write_dirs)

    def relevant_files(self, task):
        return []

    def _request_ops(self, task, skills_text, ctx, tag):
        from . import project as proj
        spec = proj.load_spec(self.project)
        if spec is None:
            raise SafetyError(f"project {self.project!r} has no page.spec.json; generate first.")

        if spec.get("kind") == "application":
            return self._refine_app(spec, task)
        det = try_deterministic_refine(json.loads(json.dumps(spec)), task)
        if det is not None:
            page, summary = det
            self._say(f"[refine] deterministic (0 tokens): {summary}")
            meta = {"mode": "refine", "deterministic": True, "summary": summary}
        else:
            if not self.section:
                raise SafetyError("this refinement needs --section <id> (no deterministic rule matched).")
            idx = next((i for i, s in enumerate(spec["sections"]) if s["id"] == self.section), None)
            if idx is None:
                raise SafetyError(f"no section {self.section!r} in project {self.project!r}.")
            stype = spec["sections"][idx]["type"]
            ctxd = {"primary_href": spec["nav"]["cta"]["href"], "accent": spec["tokens"]["palette"]["accent"]}
            current = json.dumps(spec["sections"][idx]["config"], ensure_ascii=False)[:1200]
            prompt = (f"BRAND: {spec['brand']}\nSECTION TYPE: {stype}\nCURRENT CONTENT:\n{current}\n\n"
                      f"REFINEMENT REQUEST:\n{task.strip()}\n\nReturn the full updated section content now.")
            cfg, tmeta = _generate_one(self, REFINE_SECTION_SYSTEM, prompt, section_schema(stype),
                                       f"refine_{self.section}",
                                       lambda raw, st=stype: validate_section(st, raw, ctxd))
            page = json.loads(json.dumps(spec))
            # Keep the deterministic composition (variant / hero layout / scene staging) unless the
            # engineer explicitly asks about layout: a copy refinement must not reshuffle the design.
            old_cfg = spec["sections"][idx]["config"]
            if not re.search(r"\b(layout|variant|composition|arrange|structure)\b", task.lower()):
                for k in ("variant", "layout", "_model_layout"):
                    if k in old_cfg:
                        cfg[k] = old_cfg[k]
                if isinstance(old_cfg.get("scene"), dict) and isinstance(cfg.get("scene"), dict):
                    for k in ("lighting", "framing", "interaction"):
                        if k in old_cfg["scene"]:
                            cfg["scene"].setdefault(k, old_cfg["scene"][k])
            page["sections"][idx]["config"] = cfg
            self._say(f"[refine] regenerated section '{self.section}' ({stype}); others untouched.")
            meta = {"mode": "refine", "deterministic": False, "section": self.section,
                    "gen_tokens": tmeta.get("gen_tokens")}

        content = page_spec_ts(page)
        ops = validate_fileops({"summary": f"REFINE {self.project}",
                                "operations": [{"op": "write", "path": self.target, "content": content}]},
                               self.cfg.limits)
        # Deferred to the post-accept transaction (run()); the existing spec stays until this verifies.
        self._persist_after(self.project, page, {"event": "refine", "section": self.section,
                                                 "deterministic": meta.get("deterministic")})
        return ops, meta
