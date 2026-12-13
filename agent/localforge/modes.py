"""LocalForge generation modes: COMPOSE (primary), PATCH (secondary), CREATE (fallback).

All three are thin subclasses of LocalForgeAgent that override ONLY how model output becomes a
validated set of file-ops. They reuse the base engine's snapshot -> apply -> build + browser-gate ->
bounded-repair -> non-destructive rollback loop unchanged, so every safety boundary (workspace
confinement, protected paths, ERP isolation, rollback) applies identically to every mode.

Design rationale (see evidence/GENERATION_V2_DIAGNOSIS.md): a 4B model wastes its output budget
emitting memorised boilerplate (e.g. the GitHub octocat <path>) and occasional fabrications when asked
to free-generate whole files. These modes narrow the model's job:
  - CREATE : raw source for a genuinely novel small file; boilerplate is *prevented* (stop sequences)
             and *rejected* (no apply), truncation is rejected, and there is no hidden recovery call.
  - PATCH  : tiny schema-constrained exact-match edits to ONE existing file (slice 2).
  - COMPOSE: a small schema-constrained design spec that deterministic code turns into verified,
             Claude-authored foundation primitives — the model never emits JSX/SVG/CSS (slice 4).
"""
from __future__ import annotations
import os, re, json
from .agent import LocalForgeAgent
from .core import validate_fileops, resolve_in_workspace, SafetyError

# ----------------------------------------------------------------------------------------------------
# Shared helpers
# ----------------------------------------------------------------------------------------------------

# Token-expensive boilerplate the small model reaches for from memory. Used both as stop sequences
# (halt generation before the budget is burned) and as a post-generation reject check.
BOILERPLATE_RE = re.compile(r"<svg\b|<path\b|data:image/|xmlns=|viewBox=", re.I)
_FENCE_RE = re.compile(r"```(?:tsx|typescript|ts|jsx|javascript|js|css|html)?[ \t]*\r?\n(.*?)\r?\n```",
                       re.S | re.I)


def extract_source(text: str, max_chars: int = 6000) -> str:
    """Accept raw code or exactly one complete fenced block; reject JSON, prose, truncated fences."""
    s = (text or "").strip()
    if s.startswith("```"):
        m = _FENCE_RE.fullmatch(s)
        if not m:
            raise ValueError("Incomplete or invalid code fence (likely truncated); rejected, no retry.")
        s = m.group(1).strip()
    if not s:
        raise ValueError("Empty source output.")
    if "```" in s or s.startswith('{"summary"') or s.startswith("{\n"):
        raise ValueError("Expected complete source code, not JSON or commentary.")
    if len(s) > max_chars:
        raise ValueError(f"Generated source exceeds {max_chars} characters; split the task.")
    return s.rstrip() + "\n"


def approx_tokens(s: str) -> int:
    return (len(s) + 3) // 4


class _ModeMixin:
    """Shared plumbing for the narrow modes."""

    def _authorized_target(self, rel: str) -> str:
        """Validate an operator-chosen target against the workspace write allowlist, up front."""
        rel = rel.replace("\\", "/")
        if not re.fullmatch(r"src/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.(?:tsx|ts|jsx|js|css)", rel):
            raise SafetyError(f"Target must be one explicit frontend src/ source path, got {rel!r}")
        # Raises SafetyError on traversal / protected / symlink / outside-allowlist.
        resolve_in_workspace(self.ws, rel, allowed_subdirs=self.cfg.allowed_write_dirs)
        return rel


# ----------------------------------------------------------------------------------------------------
# CREATE (fallback): raw single-file source for a genuinely novel component
# ----------------------------------------------------------------------------------------------------

CREATE_SYSTEM = (
    "You are a precise React + TypeScript + Tailwind component author. Output ONLY the complete source "
    "of the single requested file — no JSON, no markdown prose, no explanation. Rules: default export; "
    "use the existing stack; NO new dependencies; NO inline SVG, <path>, icon sets, data: URIs, base64, "
    "or embedded assets; NO invented product claims, model names, or metrics. Keep it compact and finish "
    "the whole file within the output limit. Prefer semantic elements and Tailwind utility classes."
)


class CreateAgent(_ModeMixin, LocalForgeAgent):
    """Novel small file. Raw output, operator-fixed path, boilerplate prevented + rejected,
    truncation rejected, NO hidden recovery call."""

    def __init__(self, cfg, *, target: str, allow_svg: bool = False, edit: bool = False,
                 max_source_chars: int = 6000):
        super().__init__(cfg)
        self.target = self._authorized_target(target)
        self.allow_svg = allow_svg
        self.edit = edit
        self.max_source_chars = max_source_chars

    def relevant_files(self, task: str):
        p = os.path.join(self.ws, *self.target.split("/"))
        return [self.target] if (self.edit and os.path.isfile(p)) else []

    def _request_ops(self, task: str, skills_text: str, ctx: str, tag: str):
        # Build a compact prompt; the operator owns the path, the model owns only the content.
        skill = skills_text.split("\n## SKILL:", 1)[0].strip()
        if len(skill) > 700:
            skill = skill[:700].rsplit("\n", 1)[0]
        current = ""
        p = os.path.join(self.ws, *self.target.split("/"))
        if (self.edit or tag != "initial") and os.path.isfile(p):
            current = open(p, encoding="utf-8").read()

        prompt = f"TARGET FILE: {self.target}\nTASK:\n{task.strip()}\n"
        if skill:
            prompt += f"\nDESIGN GUIDANCE (optional):\n{skill}\n"
        if current:
            prompt += f"\nCURRENT SOURCE OF THE TARGET (edit it):\n{current}\n"
        prompt += "\nReturn only the complete source code of the target file."

        # Strict output budget that always fits the context window.
        in_tok = approx_tokens(CREATE_SYSTEM + prompt)
        cap = min(self.cfg.limits.max_output_tokens, self.cfg.num_ctx - in_tok - 96)
        if cap < 300:
            raise RuntimeError(f"Task + current source too large for the {self.cfg.num_ctx}-ctx budget "
                               f"(~{in_tok} prompt tokens). Split the task.")
        stop = None if self.allow_svg else ["<svg", "<path", "data:image"]
        self._say(f"[create] {tag}: {self.target} | cap={cap} tok | allow_svg={self.allow_svg} | no recovery")

        r = self.client.generate(prompt, system=CREATE_SYSTEM, num_ctx=self.cfg.num_ctx,
                                 num_predict=cap, fmt=None, think=False, stop=stop, tag=tag)
        meta = dict(r["timing"]); meta["mode"] = "create"; meta["input_tokens_est"] = in_tok
        if r["error"]:
            raise RuntimeError(f"Local inference failed: {r['error']}")
        if meta.get("truncated"):
            raise RuntimeError("Output token limit reached; incomplete source discarded (no retry).")
        text = r["text"]
        if not self.allow_svg and BOILERPLATE_RE.search(text):
            raise RuntimeError("Model emitted prohibited boilerplate (SVG/<path>/data URI); "
                               "rejected without retry — express icons as text or a vetted primitive.")
        source = extract_source(text, self.max_source_chars)
        ops = validate_fileops(
            {"summary": f"CREATE {self.target}", "operations": [
                {"op": "write", "path": self.target, "content": source}]},
            self.cfg.limits)
        return ops, meta


# ----------------------------------------------------------------------------------------------------
# PATCH (secondary): targeted exact-match edits to ONE existing file
# ----------------------------------------------------------------------------------------------------

class PatchError(ValueError):
    """A proposed edit was ambiguous, missing, or overlapping — rejected before any write."""


def apply_exact_edits(original: str, edits: list[dict]) -> str:
    """Apply find/replace edits deterministically against `original`.

    Independent semantic validation (requirement #2) — valid JSON is not enough:
      - each `find` must be a non-empty substring that occurs EXACTLY ONCE (reject missing/ambiguous);
      - edited spans must NOT overlap;
    All edits are validated against the ORIGINAL text and applied in one pass, so the result does not
    depend on edit order and a later edit can never match text introduced by an earlier one.
    """
    if not isinstance(edits, list) or not edits:
        raise PatchError("No edits proposed.")
    if len(edits) > 12:
        raise PatchError(f"Too many edits ({len(edits)} > 12); PATCH is for targeted changes.")
    spans = []
    for i, e in enumerate(edits):
        if not isinstance(e, dict) or not isinstance(e.get("find"), str) or not isinstance(e.get("replace"), str):
            raise PatchError(f"edit[{i}] must have string 'find' and 'replace'.")
        f = e["find"]
        if f == "":
            raise PatchError(f"edit[{i}] has an empty 'find'.")
        idx = original.find(f)
        if idx == -1:
            raise PatchError(f"edit[{i}] 'find' is not present in the file (verbatim match required).")
        if original.find(f, idx + 1) != -1:
            raise PatchError(f"edit[{i}] 'find' is ambiguous (matches more than once).")
        spans.append((idx, idx + len(f), e["replace"]))
    spans.sort()
    for i in range(1, len(spans)):
        if spans[i][0] < spans[i - 1][1]:
            raise PatchError("Edits overlap the same region; rejected.")
    out, cur = [], 0
    for s, end, rep in spans:
        out.append(original[cur:s]); out.append(rep); cur = end
    out.append(original[cur:])
    result = "".join(out)
    if result == original:
        raise PatchError("Edits produced no change.")
    return result


PATCH_SYSTEM = (
    "You are a precise code editor. You will be given the CURRENT contents of one source file and a "
    "change request. Return ONLY targeted edits as find/replace pairs — never the whole file. Each "
    "'find' MUST be a short, UNIQUE substring copied VERBATIM from the current file (exact characters, "
    "including whitespace). 'replace' is the new text. Make the fewest edits that satisfy the request "
    "and change nothing else. Do not add inline SVG, <path>, data URIs, new dependencies, or invented "
    "facts."
)

PATCH_SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "edits": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"find": {"type": "string"}, "replace": {"type": "string"}},
                "required": ["find", "replace"],
            },
        },
    },
    "required": ["edits"],
}


class PatchAgent(_ModeMixin, LocalForgeAgent):
    """Targeted edits to ONE existing allowlisted file. Schema-constrained find/replace, deterministic
    exact-match apply (reject missing/ambiguous/overlapping), NO hidden recovery."""

    def __init__(self, cfg, *, target: str, allow_svg: bool = False):
        super().__init__(cfg)
        self.target = self._authorized_target(target)
        self.allow_svg = allow_svg
        p = os.path.join(self.ws, *self.target.split("/"))
        if not os.path.isfile(p):
            raise SafetyError(f"PATCH target does not exist: {self.target}")

    def relevant_files(self, task: str):
        return [self.target]

    def _request_ops(self, task: str, skills_text: str, ctx: str, tag: str):
        p = os.path.join(self.ws, *self.target.split("/"))
        current = open(p, encoding="utf-8").read()
        base = (f"FILE: {self.target}\nCURRENT CONTENTS:\n{current}\n\n"
                f"CHANGE REQUEST:\n{task.strip()}\n\n"
                "Return targeted find/replace edits only. Each 'find' must be copied verbatim and be "
                "unique in the file above.")
        feedback = ""
        last_exc = None
        # At most one explicit, LOGGED, counted corrective retry when a find does not match verbatim
        # (the 4B model often adds quotes/whitespace). Disabled when allow_corrective is False
        # (e.g. --max-repairs 0). Not a hidden recovery; never a full-file fallback.
        max_attempts = 1 + (1 if self.cfg.limits.allow_corrective else 0)
        for i in range(max_attempts):
            prompt = base + feedback
            in_tok = approx_tokens(PATCH_SYSTEM + prompt)
            cap = min(self.cfg.limits.max_output_tokens, self.cfg.num_ctx - in_tok - 96)
            if cap < 200:
                raise RuntimeError(f"File too large for PATCH within the {self.cfg.num_ctx}-ctx budget; "
                                   f"use CREATE --edit or split the file.")
            sub = tag if i == 0 else f"{tag}_fixfind"
            self._say(f"[patch] {sub}: {self.target} | cap={cap} tok | schema-constrained"
                      + (" | corrective retry (bounded x1)" if i else " | no recovery"))
            r = self.client.generate(prompt, system=PATCH_SYSTEM, num_ctx=self.cfg.num_ctx,
                                     num_predict=cap, fmt=PATCH_SCHEMA, think=False, tag=sub)
            meta = dict(r["timing"]); meta["mode"] = "patch"; meta["input_tokens_est"] = in_tok
            if r["error"]:
                raise RuntimeError(f"Local inference failed: {r['error']}")
            if meta.get("truncated"):
                raise RuntimeError("PATCH output truncated; rejected without retry (lower edit count).")
            obj = json.loads(r["text"])        # schema-constrained decoding guarantees valid JSON
            edits = obj.get("edits") or []
            meta["edit_count"] = len(edits) if isinstance(edits, list) else 0
            try:
                new_source = apply_exact_edits(current, edits)
            except PatchError as e:
                last_exc = e
                if i + 1 < max_attempts:
                    bad = [ed.get("find") for ed in edits if isinstance(ed, dict)
                           and isinstance(ed.get("find"), str) and current.count(ed["find"]) != 1]
                    feedback = ("\n\nYOUR PREVIOUS EDITS WERE REJECTED: " + str(e) +
                                " These 'find' strings were NOT found verbatim exactly once: " +
                                json.dumps(bad)[:300] + ". Copy each 'find' character-for-character from "
                                "the CURRENT CONTENTS above — do not add quotes or change whitespace.")
                    self._say(f"[patch] corrective retry queued: {e}")
                    continue
                raise
            if not self.allow_svg and BOILERPLATE_RE.search(new_source) and not BOILERPLATE_RE.search(current):
                raise RuntimeError("PATCH would introduce prohibited boilerplate (SVG/<path>/data URI); rejected.")
            ops = validate_fileops(
                {"summary": obj.get("summary", f"PATCH {self.target}"),
                 "operations": [{"op": "write", "path": self.target, "content": new_source}]},
                self.cfg.limits)
            return ops, meta
        raise last_exc  # pragma: no cover


# ----------------------------------------------------------------------------------------------------
# COMPOSE (primary): model emits only a schema-constrained design spec; deterministic code assembles
# the Claude-authored foundation. The model never writes JSX/CSS/Three.js — it makes design decisions.
# ----------------------------------------------------------------------------------------------------

LAYOUTS = ["split-right", "split-left", "editorial-centered"]
MOTIONS = ["none", "calm", "lively"]
GEOMETRIES = ["icosahedron", "torusKnot", "octahedron", "sphere", "box"]
DISPLAYS = ["grotesk", "serif", "mono"]
GENERATED_SPEC_PATH = "src/generated/heroSpec.ts"
_HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


class ComposeError(ValueError):
    """A design spec was syntactically valid JSON but semantically invalid/unsafe (requirement #2)."""


def _rgb(h: str):
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _lin(c: float) -> float:
    c /= 255.0
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def _lum(h: str) -> float:
    r, g, b = _rgb(h)
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast(h1: str, h2: str) -> float:
    a, b = _lum(h1), _lum(h2)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def _mix(h1: str, h2: str, t: float) -> str:
    """Blend toward h1 by t (0..1)."""
    r1, g1, b1 = _rgb(h1); r2, g2, b2 = _rgb(h2)
    return "#%02X%02X%02X" % (round(r1 * t + r2 * (1 - t)),
                              round(g1 * t + g2 * (1 - t)),
                              round(b1 * t + b2 * (1 - t)))


def _clamp_words(v: str, maxlen: int) -> str:
    if len(v) <= maxlen:
        return v
    head = v[:maxlen]
    # Prefer ending on a complete sentence when that keeps most of the text (no mid-sentence cut-offs
    # in rendered copy: KESTREL 2026-12-13 "...engineered to snap").
    ends = [head.rfind(p) for p in (". ", "! ", "? ")] + [head.rfind(p) for p in (".", "!", "?") if head.endswith(p)]
    end = max(ends)
    if end >= int(maxlen * 0.55):
        return head[:end + 1].strip()
    cut = head.rsplit(" ", 1)[0].rstrip(" ,;:|-–—•")
    return ((cut or head).strip() + "…") if cut else head.strip()


def _s(obj, key, maxlen, label, clamp: bool = False) -> str:
    """Validate a required non-empty string. Cosmetic overflow is clamped at a word boundary (clamp=
    True) rather than failing a whole run; structural/safety fields never pass clamp."""
    v = obj.get(key)
    if not isinstance(v, str) or not v.strip():
        raise ComposeError(f"{label} is required and must be a non-empty string.")
    v = v.strip()
    if len(v) > maxlen:
        if clamp:
            return _clamp_words(v, maxlen)
        raise ComposeError(f"{label} is too long ({len(v)} > {maxlen} chars).")
    return v


def _short_label(obj, key, label) -> str:
    """A panel TITLE, not a list of facts: take the first delimited segment, then clamp to 40 chars."""
    v = _s(obj, key, 10_000, label)       # presence/type check only
    v = re.split(r"\s*[|•·—]\s*", v)[0].strip()
    return _clamp_words(v, 40)


def _href(obj, label) -> str:
    v = obj.get("href")
    if not isinstance(v, str) or not v.strip():
        raise ComposeError(f"{label}.href is required.")
    v = v.strip()
    if not re.match(r"^(https?://|mailto:|#|/)", v):
        raise ComposeError(f"{label}.href must be http(s)/mailto/#/relative (got {v[:40]!r}).")
    if len(v) > 200:
        raise ComposeError(f"{label}.href too long.")
    return v


def complete_palette(surface, ink, accent) -> dict:
    """Validate the 3 identity hexes and derive muted/accentInk/panel/panelInk so every text/background
    pairing meets WCAG AA by construction. Shared by the hero and page composers."""
    for name, c in (("surface", surface), ("ink", ink), ("accent", accent)):
        if not isinstance(c, str) or not _HEX_RE.match(c):
            raise ComposeError(f"colors.{name} must be a #RRGGBB hex (got {c!r}).")
    if contrast(ink, surface) < 4.5:
        raise ComposeError(f"colors.ink on colors.surface is only {contrast(ink, surface):.1f}:1; "
                           f"need >=4.5:1 — make the text much darker or the surface much lighter.")
    muted = _mix(ink, surface, 0.68)
    if contrast(muted, surface) < 4.5:
        muted = ink
    accent_ink = max(["#FFFFFF", "#0B0B0B", surface, ink], key=lambda c: contrast(c, accent))
    if contrast(accent_ink, accent) < 4.5:
        raise ComposeError(f"colors.accent {accent} has no AA-legible text color "
                           f"(best {contrast(accent_ink, accent):.1f}:1); choose a deeper, less-muddy accent.")
    return {"surface": surface, "ink": ink, "muted": muted, "accent": accent,
            "accentInk": accent_ink, "panel": ink, "panelInk": surface}


def validate_and_complete_spec(raw: dict) -> dict:
    """Independent semantic + safety validation of the model's design spec, then deterministic
    completion of the palette so EVERY text/background pairing meets WCAG AA by construction.

    The model chooses the identity colors (surface, ink, accent) and all design decisions/copy; muted,
    accentInk, panel and panelInk are derived here so the contrast gate can never fail on a model mistake.
    """
    if not isinstance(raw, dict):
        raise ComposeError("Spec is not an object.")
    brand = _s(raw, "brand", 40, "brand", clamp=True)
    eyebrow = _s(raw, "eyebrow", 60, "eyebrow", clamp=True)
    title = _s(raw, "title", 90, "title", clamp=True)
    lede = _s(raw, "lede", 260, "lede", clamp=True)

    cta_in = raw.get("cta") or {}
    cta = {"label": _s(cta_in, "label", 40, "cta.label", clamp=True), "href": _href(cta_in, "cta")}
    secondary = None
    if raw.get("secondary"):
        sec = raw["secondary"]
        secondary = {"label": _s(sec, "label", 40, "secondary.label", clamp=True),
                     "href": _href(sec, "secondary")}

    for key, allowed in (("layout", LAYOUTS), ("display", DISPLAYS), ("motion", MOTIONS)):
        if raw.get(key) not in allowed:
            raise ComposeError(f"{key} must be one of {allowed} (got {raw.get(key)!r}).")

    meta_in = raw.get("meta") or {}
    meta_label = _short_label(meta_in, "label", "meta.label")
    items_in = meta_in.get("items")
    if not isinstance(items_in, list) or not (2 <= len(items_in) <= 6):
        raise ComposeError("meta.items must be a list of 2–6 {k,v} entries.")
    items = []
    for i, it in enumerate(items_in):
        if not isinstance(it, dict):
            raise ComposeError(f"meta.items[{i}] must be an object.")
        items.append({"k": _s(it, "k", 24, f"meta.items[{i}].k", clamp=True),
                      "v": _s(it, "v", 40, f"meta.items[{i}].v", clamp=True)})

    colors = raw.get("colors") or {}
    palette = complete_palette(colors.get("surface"), colors.get("ink"), colors.get("accent"))

    scene_in = raw.get("scene") or {}
    geom = scene_in.get("geometry")
    if geom not in GEOMETRIES:
        raise ComposeError(f"scene.geometry must be one of {GEOMETRIES} (got {geom!r}).")
    scene_motion = scene_in.get("motion") if scene_in.get("motion") in MOTIONS else "calm"
    scene_color = scene_in.get("color")
    if not (isinstance(scene_color, str) and _HEX_RE.match(scene_color)):
        scene_color = accent
    scene = {"enabled": bool(scene_in.get("enabled", True)), "geometry": geom,
             "color": scene_color, "wireframe": bool(scene_in.get("wireframe", False)),
             "motion": scene_motion}

    return {"brand": brand, "eyebrow": eyebrow, "title": title, "lede": lede, "cta": cta,
            **({"secondary": secondary} if secondary else {}),
            "meta": {"label": meta_label, "items": items}, "palette": palette,
            "display": raw["display"], "layout": raw["layout"], "motion": raw["motion"], "scene": scene}


def hero_spec_ts(spec: dict) -> str:
    body = json.dumps(spec, indent=2, ensure_ascii=False)
    return ("// GENERATED by LocalForge COMPOSE from a local-model design spec — DO NOT EDIT BY HAND.\n"
            "// The spec (design decisions + copy) is the LOCAL MODEL's output; the rendered components\n"
            "// are the Claude-authored foundation (src/foundation). Raw spec: evidence/agent_runs/<ts>.\n"
            "import type { HeroSpec } from '../foundation/types'\n\n"
            f"export const heroSpec: HeroSpec = {body}\n")


COMPOSE_SYSTEM = (
    "You are an art director for a local-first engineering brand. You do NOT write code. You return ONE "
    "JSON design spec that configures a pre-built editorial hero. Make deliberate, distinctive choices: "
    "a layout, a display type family, a color identity, a 3D geometry, motion, and real, specific copy "
    "(no lorem, no invented product facts beyond the brief). Keep the title punchy (<= ~8 words) and the "
    "lede to one or two sentences. The metadata panel: 'meta.label' is a SHORT 1-3 word panel title "
    "(e.g. 'Specs', 'Runtime', 'Local engine') — put the actual facts ONLY in 'meta.items' as key/value "
    "rows, and never repeat them in the label. Colors are #RRGGBB: pick a confident surface and a strongly "
    "contrasting ink (dark text on a light surface, or light text on a dark surface — aim high), plus a "
    "saturated but deep accent that white or near-black text can sit on legibly."
)

COMPOSE_SCHEMA = {
    "type": "object",
    "properties": {
        "brand": {"type": "string"},
        "eyebrow": {"type": "string"},
        "title": {"type": "string"},
        "lede": {"type": "string"},
        "cta": {"type": "object",
                "properties": {"label": {"type": "string"}, "href": {"type": "string"}},
                "required": ["label", "href"]},
        "secondary": {"type": "object",
                      "properties": {"label": {"type": "string"}, "href": {"type": "string"}},
                      "required": ["label", "href"]},
        "meta": {"type": "object", "properties": {
            "label": {"type": "string"},
            "items": {"type": "array", "items": {"type": "object", "properties": {
                "k": {"type": "string"}, "v": {"type": "string"}}, "required": ["k", "v"]}}},
            "required": ["label", "items"]},
        "layout": {"type": "string", "enum": LAYOUTS},
        "display": {"type": "string", "enum": DISPLAYS},
        "motion": {"type": "string", "enum": MOTIONS},
        "colors": {"type": "object", "properties": {
            "surface": {"type": "string"}, "ink": {"type": "string"}, "accent": {"type": "string"}},
            "required": ["surface", "ink", "accent"]},
        "scene": {"type": "object", "properties": {
            "enabled": {"type": "boolean"}, "geometry": {"type": "string", "enum": GEOMETRIES},
            "color": {"type": "string"}, "wireframe": {"type": "boolean"},
            "motion": {"type": "string", "enum": MOTIONS}}, "required": ["geometry"]},
    },
    "required": ["brand", "eyebrow", "title", "lede", "cta", "meta", "layout", "display", "motion",
                 "colors", "scene"],
}


class ComposeAgent(_ModeMixin, LocalForgeAgent):
    """PRIMARY mode. Model returns a schema-constrained HeroSpec; deterministic code validates it
    independently (incl. AA contrast), completes the palette, and writes src/generated/heroSpec.ts
    (type-checked against HeroSpec). One explicit, logged, bounded corrective retry on bad specs."""

    def __init__(self, cfg):
        super().__init__(cfg)
        self.target = GENERATED_SPEC_PATH
        self._authorized_target(self.target)  # src/generated/heroSpec.ts is in the write allowlist

    def relevant_files(self, task: str):
        return []   # a design brief needs no source context; keep the prompt small

    def _request_ops(self, task: str, skills_text: str, ctx: str, tag: str):
        base = (f"BRAND / DESIGN BRIEF:\n{task.strip()}\n\n"
                f"Allowed layouts: {LAYOUTS}\nAllowed display families: {DISPLAYS}\n"
                f"Allowed motion: {MOTIONS}\nAllowed 3D geometry: {GEOMETRIES}\n"
                "Return the design spec now.")
        feedback = ""
        last_exc = None
        # initial + at most one explicit bounded corrective retry (disabled when allow_corrective=False)
        max_attempts = 1 + (1 if self.cfg.limits.allow_corrective else 0)
        for i in range(max_attempts):
            prompt = base + feedback
            in_tok = approx_tokens(COMPOSE_SYSTEM + prompt)
            cap = min(self.cfg.limits.max_output_tokens, self.cfg.num_ctx - in_tok - 96)
            sub = tag if i == 0 else f"{tag}_fixspec"
            self._say(f"[compose] {sub}: {self.target} | cap={cap} tok | schema-constrained"
                      + (" | corrective retry (bounded x1)" if i else " | no recovery"))
            r = self.client.generate(prompt, system=COMPOSE_SYSTEM, num_ctx=self.cfg.num_ctx,
                                     num_predict=cap, fmt=COMPOSE_SCHEMA, think=False, tag=sub)
            meta = dict(r["timing"]); meta["mode"] = "compose"; meta["input_tokens_est"] = in_tok
            if r["error"]:
                raise RuntimeError(f"Local inference failed: {r['error']}")
            if meta.get("truncated"):
                raise RuntimeError("COMPOSE spec truncated; rejected without retry.")
            raw = json.loads(r["text"])        # schema-constrained decoding guarantees valid JSON
            try:
                spec = validate_and_complete_spec(raw)
            except ComposeError as e:
                last_exc = e
                if i + 1 < max_attempts:
                    feedback = ("\n\nYOUR PREVIOUS SPEC WAS REJECTED: " + str(e) +
                                " Return a corrected spec that fixes exactly this.")
                    self._say(f"[compose] corrective retry queued: {e}")
                    continue
                raise
            meta["spec"] = spec
            content = hero_spec_ts(spec)
            ops = validate_fileops(
                {"summary": f"COMPOSE {spec['brand']} hero", "operations": [
                    {"op": "write", "path": self.target, "content": content}]},
                self.cfg.limits)
            return ops, meta
        raise last_exc  # pragma: no cover
