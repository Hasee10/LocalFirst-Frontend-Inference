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
from .modes import (ComposeError, complete_palette, approx_tokens,
                    _s, _href, _short_label, _clamp_words, LAYOUTS, MOTIONS, GEOMETRIES, DISPLAYS)

GENERATED_PAGE_PATH = "src/generated/pageSpec.ts"
SECTION_TYPES = ["hero", "feature-grid", "editorial", "showcase", "process", "metrics", "cta", "scene"]
DENSITIES = ["compact", "comfortable", "spacious"]
SCENE_KINDS = ["none", "primitive", "orbital"]

# Compact, actionable design guidance injected into each section's generation call (not whole skills).
SECTION_GUIDANCE = {
    "hero": "One strong idea; a punchy <=8-word title, a 1-2 sentence lede, one primary CTA. Choose a "
            "layout and (optionally) an orbital 3D scene. Include a short technical meta panel only if it fits.",
    "feature-grid": "3-6 crisp capabilities. Each: a 2-4 word title + one concrete sentence. No filler, no icons.",
    "editorial": "A short narrative: 1-3 tight paragraphs and optionally one memorable pull-quote. Specific, not generic.",
    "showcase": "2-3 product/use-case rows. Each: a one-word tag, a concrete title, one sentence. Make them distinct.",
    "process": "3-5 ordered steps. Each: an imperative title + one sentence. Logical progression.",
    "metrics": "3-4 headline numbers with short labels. Use real, specific figures from the brief; never invent.",
    "cta": "One clear action and a single compelling sentence. Confident, not salesy.",
    "scene": "A caption that frames a 3D moment in one sentence. Choose motion that suits the brand.",
}

# ---------------------------------------------------------------- plan ------------------------------

PAGE_PLAN_SYSTEM = (
    "You are an art director planning a complete marketing website for a brand. You do NOT write code. "
    "Return ONE JSON plan: the brand, a one-line tagline, global colors (a confident surface, a strongly "
    "contrasting ink, and a deep accent that white or near-black text sits on), a display family, a "
    "density, a primary link, and an ORDERED list of 4-7 sections. The FIRST section must be 'hero'; "
    "include a 'cta' near the end. For each section give a short id, its type, and a one-line 'intent' "
    "describing what it should say. Pick section types deliberately to tell the brand's story."
)

PAGE_PLAN_SCHEMA = {
    "type": "object",
    "properties": {
        "brand": {"type": "string"},
        "tagline": {"type": "string"},
        "primary_href": {"type": "string"},
        "nav_cta": {"type": "string"},
        "tokens": {"type": "object", "properties": {
            "surface": {"type": "string"}, "ink": {"type": "string"}, "accent": {"type": "string"},
            "display": {"type": "string", "enum": DISPLAYS},
            "density": {"type": "string", "enum": DENSITIES}},
            "required": ["surface", "ink", "accent", "display", "density"]},
        "sections": {"type": "array", "items": {"type": "object", "properties": {
            "id": {"type": "string"}, "type": {"type": "string", "enum": SECTION_TYPES},
            "intent": {"type": "string"}, "nav": {"type": "string"}},
            "required": ["id", "type", "intent"]}},
    },
    "required": ["brand", "tagline", "primary_href", "tokens", "sections"],
}


def _slug(s: str, fallback: str) -> str:
    v = re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")
    return v[:24] or fallback


def validate_and_complete_plan(raw: dict) -> dict:
    if not isinstance(raw, dict):
        raise ComposeError("plan is not an object.")
    brand = _s(raw, "brand", 40, "brand", clamp=True)
    tagline = _s(raw, "tagline", 120, "tagline", clamp=True)
    primary = raw.get("primary_href")
    if not isinstance(primary, str) or not re.match(r"^(https?://|mailto:|#|/)", primary.strip()):
        raise ComposeError("primary_href is required (http(s)/mailto/#/relative).")
    primary = primary.strip()[:200]
    nav_cta = _s(raw, "nav_cta", 24, "nav_cta", clamp=True) if raw.get("nav_cta") else "Get started"
    tk = raw.get("tokens") or {}
    palette = complete_palette(tk.get("surface"), tk.get("ink"), tk.get("accent"))
    if tk.get("display") not in DISPLAYS:
        raise ComposeError(f"tokens.display must be one of {DISPLAYS}.")
    if tk.get("density") not in DENSITIES:
        raise ComposeError(f"tokens.density must be one of {DENSITIES}.")
    secs_in = raw.get("sections")
    if not isinstance(secs_in, list) or not (3 <= len(secs_in) <= 7):
        raise ComposeError("sections must be an ordered list of 3-7 entries.")
    seen, sections = set(), []
    for i, s in enumerate(secs_in):
        if not isinstance(s, dict) or s.get("type") not in SECTION_TYPES:
            raise ComposeError(f"sections[{i}].type must be one of {SECTION_TYPES}.")
        sid = _slug(s.get("id", ""), f"s{i+1}")
        while sid in seen:
            sid += "-x"
        seen.add(sid)
        sections.append({"id": sid, "type": s["type"],
                         "intent": _s(s, "intent", 160, f"sections[{i}].intent", clamp=True),
                         "nav": _clamp_or_empty(s.get("nav"))})
    types = [s["type"] for s in sections]
    normalized = []
    if "hero" not in types:
        # Deterministic, zero-token repair (MONOLITH root cause, 2026-12-13): the model often names its
        # opening section "hero" but types it 'scene' (a 3D hero). Promote that section — or, failing
        # that, the first section — to 'hero' instead of discarding a complete, valid plan.
        cand = next((i for i, s in enumerate(sections) if s["id"] == "hero" or s["type"] == "scene"), 0)
        normalized.append(f"sections[{cand}] '{sections[cand]['id']}' type "
                          f"{sections[cand]['type']!r} -> 'hero' (plan had no hero)")
        sections[cand]["type"] = "hero"
        types = [s["type"] for s in sections]
    # ensure hero is first
    if types[0] != "hero":
        hero_i = types.index("hero")
        sections.insert(0, sections.pop(hero_i))
    return {"brand": brand, "tagline": tagline, "primary_href": primary, "nav_cta": nav_cta,
            "palette": palette, "display": tk["display"], "density": tk["density"], "sections": sections,
            "normalized": normalized}


def _clamp_or_empty(v) -> str:
    return _short_label({"x": v}, "x", "nav") if isinstance(v, str) and v.strip() else ""


# ------------------------------------------------------------- sections -----------------------------

def _str(obj, key, maxlen, label, clamp=True):
    return _s(obj, key, maxlen, label, clamp=clamp)


def _list(obj, key, lo, hi, label):
    v = obj.get(key)
    if not isinstance(v, list) or not (lo <= len(v) <= hi):
        raise ComposeError(f"{label} must be a list of {lo}-{hi} items (got {len(v) if isinstance(v,list) else 'none'}).")
    return v[:hi]


def _scene(kind, geometry, motion, accent):
    k = kind if kind in SCENE_KINDS else "none"
    if k == "none":
        return {"enabled": False, "kind": "primitive",
                "geometry": geometry if geometry in GEOMETRIES else "icosahedron",
                "color": accent, "wireframe": False, "motion": motion if motion in MOTIONS else "calm"}
    return {"enabled": True, "kind": "orbital" if k == "orbital" else "primitive",
            "geometry": geometry if geometry in GEOMETRIES else "icosahedron",
            "color": accent, "wireframe": False, "motion": motion if motion in MOTIONS else "calm"}


def section_schema(stype: str) -> dict:
    S = lambda **p: {"type": "object", "properties": p, "required": list(p.keys())}  # noqa: E731
    STR = {"type": "string"}
    if stype == "hero":
        return {"type": "object", "properties": {
            "eyebrow": STR, "title": STR, "lede": STR, "ctaLabel": STR, "secondaryLabel": STR,
            "layout": {"type": "string", "enum": LAYOUTS},
            "sceneKind": {"type": "string", "enum": SCENE_KINDS},
            "sceneGeometry": {"type": "string", "enum": GEOMETRIES},
            "sceneMotion": {"type": "string", "enum": MOTIONS},
            "metaLabel": STR,
            "metaItems": {"type": "array", "items": S(k=STR, v=STR)}},
            "required": ["title", "lede", "ctaLabel", "layout"]}
    if stype == "feature-grid":
        return {"type": "object", "properties": {
            "eyebrow": STR, "title": STR, "intro": STR, "columns": {"type": "integer", "enum": [2, 3]},
            "align": {"type": "string", "enum": ["left", "center"]},
            "items": {"type": "array", "items": S(title=STR, body=STR)}},
            "required": ["title", "items"]}
    if stype == "editorial":
        return {"type": "object", "properties": {
            "kicker": STR, "title": STR, "pullquote": STR,
            "align": {"type": "string", "enum": ["left", "center"]},
            "body": {"type": "array", "items": STR}}, "required": ["title", "body"]}
    if stype == "showcase":
        return {"type": "object", "properties": {
            "eyebrow": STR, "title": STR, "alternate": {"type": "boolean"},
            "items": {"type": "array", "items": {"type": "object", "properties": {
                "tag": STR, "title": STR, "body": STR,
                "visual": {"type": "string", "enum": ["signal", "bars", "nodes"]}},
                "required": ["title", "body"]}}},
            "required": ["items"]}
    if stype == "process":
        return {"type": "object", "properties": {
            "eyebrow": STR, "title": STR, "orientation": {"type": "string", "enum": ["vertical", "horizontal"]},
            "steps": {"type": "array", "items": S(title=STR, body=STR)}}, "required": ["title", "steps"]}
    if stype == "metrics":
        return {"type": "object", "properties": {
            "eyebrow": STR, "title": STR, "columns": {"type": "integer", "enum": [2, 3, 4]},
            "items": {"type": "array", "items": S(value=STR, label=STR)}}, "required": ["items"]}
    if stype == "cta":
        return {"type": "object", "properties": {
            "title": STR, "body": STR, "ctaLabel": STR,
            "align": {"type": "string", "enum": ["left", "center"]}}, "required": ["title", "ctaLabel"]}
    if stype == "scene":
        return {"type": "object", "properties": {
            "eyebrow": STR, "title": STR, "caption": STR,
            "sceneKind": {"type": "string", "enum": ["primitive", "orbital"]},
            "sceneMotion": {"type": "string", "enum": MOTIONS}}, "required": ["caption"]}
    raise ComposeError(f"unknown section type {stype!r}")


def validate_section(stype: str, raw: dict, ctx: dict) -> dict:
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
        cfg["scene"] = _scene(raw.get("sceneKind", "orbital"), raw.get("sceneGeometry"),
                              raw.get("sceneMotion"), accent)
        return cfg
    if stype == "feature-grid":
        items = _list(raw, "items", 3, 6, "items")
        return {"title": _str(raw, "title", 80, "title"),
                "eyebrow": _str(raw, "eyebrow", 40, "eyebrow") if raw.get("eyebrow") else "",
                "intro": _str(raw, "intro", 200, "intro") if raw.get("intro") else "",
                "columns": raw.get("columns") if raw.get("columns") in (2, 3) else 3,
                "align": raw.get("align") if raw.get("align") in ("left", "center") else "left",
                "items": [{"title": _str(it, "title", 48, "it.title"), "body": _str(it, "body", 160, "it.body")}
                          for it in items if isinstance(it, dict)]}
    if stype == "editorial":
        body_in = _list(raw, "body", 1, 3, "body")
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
        return cfg
    if stype == "showcase":
        items = _list(raw, "items", 2, 3, "items")
        sc_items = []
        for it in items:
            if not isinstance(it, dict):
                continue
            entry = {"tag": _str(it, "tag", 20, "tag") if it.get("tag") else "",
                     "title": _str(it, "title", 60, "it.title"),
                     "body": _str(it, "body", 200, "it.body")}
            if it.get("visual") in ("signal", "bars", "nodes"):
                entry["visual"] = it["visual"]
            sc_items.append(entry)
        return {"eyebrow": _str(raw, "eyebrow", 40, "eyebrow") if raw.get("eyebrow") else "",
                "title": _str(raw, "title", 80, "title") if raw.get("title") else "",
                "alternate": bool(raw.get("alternate", True)), "items": sc_items}
    if stype == "process":
        steps = _list(raw, "steps", 3, 5, "steps")
        return {"title": _str(raw, "title", 80, "title"),
                "eyebrow": _str(raw, "eyebrow", 40, "eyebrow") if raw.get("eyebrow") else "",
                "orientation": raw.get("orientation") if raw.get("orientation") in ("vertical", "horizontal") else "vertical",
                "steps": [{"title": _str(s, "title", 48, "s.title"), "body": _str(s, "body", 160, "s.body")}
                          for s in steps if isinstance(s, dict)]}
    if stype == "metrics":
        items = _list(raw, "items", 2, 4, "items")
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
        return {"eyebrow": _str(raw, "eyebrow", 40, "eyebrow") if raw.get("eyebrow") else "",
                "title": _str(raw, "title", 80, "title") if raw.get("title") else "",
                "caption": _str(raw, "caption", 200, "caption"),
                "scene": _scene(raw.get("sceneKind", "orbital"), "icosahedron", raw.get("sceneMotion"), accent)}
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
    return {
        "brand": plan["brand"],
        "tokens": {"palette": plan["palette"], "display": plan["display"], "density": plan["density"]},
        "nav": {"links": nav_links, "cta": {"label": plan["nav_cta"], "href": plan["primary_href"]}},
        "sections": out_sections,
        "footer": {"blurb": plan["tagline"],
                   "groups": [{"title": "Links", "links": [{"label": "Get started", "href": plan["primary_href"]}]}],
                   "copyright": f"© 2026 {plan['brand']}"},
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
    ignore = shutil.ignore_patterns("node_modules", "dist", ".vite", "*.log", "preview.*.log",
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
    body = json.dumps(page, indent=2, ensure_ascii=False)
    return ("// GENERATED by LocalForge COMPOSE (multi-section) from a local-model plan + per-section specs.\n"
            "// DO NOT EDIT BY HAND. The design decisions + copy are the LOCAL MODEL's output; the rendered\n"
            "// components are the Claude-authored foundation (src/foundation). Raw: evidence/agent_runs/<ts>.\n"
            "import type { PageSpec } from '../foundation/page'\n\n"
            f"export const pageSpec: PageSpec = {body}\n")


# ------------------------------------------------------------- agent --------------------------------

def _generate_one(agent, system, prompt, schema, tag, validate_fn):
    """One generation with at most one explicit, logged, bounded corrective retry (shared by compose
    and refine). Budget is enforced by the client (BudgetError) — never a silent extra call."""
    feedback, last = "", None
    max_attempts = 1 + (1 if agent.cfg.limits.allow_corrective else 0)
    for i in range(max_attempts):
        in_tok = approx_tokens(system + prompt + feedback)
        cap = min(agent.cfg.limits.max_output_tokens, agent.cfg.num_ctx - in_tok - 96)
        sub = tag if i == 0 else f"{tag}_fix"
        agent._say(f"[compose-page] {sub} | cap={cap} tok" + (" | corrective" if i else ""))
        r = agent.client.generate(prompt + feedback, system=system, num_ctx=agent.cfg.num_ctx,
                                  num_predict=cap, fmt=schema, think=False, tag=sub)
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
        plan_prompt = f"BRAND / DESIGN BRIEF:\n{brief}\n\nAllowed section types: {SECTION_TYPES}\nReturn the plan now."
        plan, pmeta = _generate_one(self, PAGE_PLAN_SYSTEM, plan_prompt, PAGE_PLAN_SCHEMA, "plan",
                                    validate_and_complete_plan)
        self._say(f"[compose-page] plan: {plan['brand']} | {len(plan['sections'])} sections "
                  f"{[s['type'] for s in plan['sections']]}")
        token_names = (f"surface/ink/accent are set globally; display={plan['display']}, "
                       f"density={plan['density']}.")
        ctxd = {"primary_href": plan["primary_href"], "accent": plan["palette"]["accent"]}
        sections, sec_meta = [], []
        for s in plan["sections"]:
            guide = SECTION_GUIDANCE.get(s["type"], "")
            sys = ("You are an art director writing ONE section of a website for the brand below. You do "
                   "NOT write code — return ONLY this section's JSON content. Be specific and on-brief; "
                   "no lorem, no invented facts beyond the brief.")
            prompt = (f"BRAND: {plan['brand']}\nTAGLINE: {plan['tagline']}\nBRIEF:\n{brief}\n\n"
                      f"SECTION TYPE: {s['type']}\nTHIS SECTION SHOULD: {s['intent']}\n"
                      f"DESIGN GUIDANCE: {guide}\n{token_names}\nReturn the section content now.")
            cfg, tmeta = _generate_one(self, sys, prompt, section_schema(s["type"]),
                                       f"section_{s['id']}", lambda raw, st=s["type"]: validate_section(st, raw, ctxd))
            sections.append({"id": s["id"], "type": s["type"], "nav": s.get("nav", ""), "config": cfg})
            sec_meta.append({"id": s["id"], "type": s["type"], "gen_tokens": tmeta.get("gen_tokens"),
                             "guidance_used": s["type"]})
        page = assemble_page(plan, sections)
        content = page_spec_ts(page)
        ops = validate_fileops({"summary": f"COMPOSE PAGE {plan['brand']}",
                                "operations": [{"op": "write", "path": self.target, "content": content}]},
                               self.cfg.limits)
        meta = {"mode": "compose-page", "plan": plan, "sections": sec_meta,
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
