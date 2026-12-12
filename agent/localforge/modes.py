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
        # Exactly one explicit, LOGGED, counted corrective retry when a find does not match verbatim
        # (the 4B model often adds quotes/whitespace). Not a hidden recovery; never a full-file fallback.
        for i in range(2):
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
                if i == 0:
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
