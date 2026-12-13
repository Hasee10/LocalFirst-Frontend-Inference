"""LocalForge agent core: configuration, safety boundary, schema validation, redaction.

Safety model (the model NEVER executes shell and NEVER writes outside the workspace):
- All file writes are validated structured operations confined to a canonical workspace root.
- Path traversal, absolute escapes, and symlink/junction components are rejected.
- Protected paths (.git, node_modules, lockfiles, the agent's own tree) are never writable.
- Per-file and per-run output sizes are bounded.
- Validation commands are allowlisted and executed by the harness, not the model.
"""
from __future__ import annotations
import os, re, json
from dataclasses import dataclass, field
from typing import Any

# Portable roots. Default LF_ROOT is derived from this file's location
# (<LF_ROOT>/agent/localforge/core.py), so a fresh checkout works anywhere; override with env LF_ROOT.
# The ERP baseline stays protected; its path is configurable (env LF_ERP_ROOT) but defaults to the
# approved location so ERP isolation holds out of the box.
_DEFAULT_LF_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LF_ROOT = os.environ.get("LF_ROOT", _DEFAULT_LF_ROOT)
ERP_ROOT = os.environ.get("LF_ERP_ROOT", r"D:\ERP_AI_Local_Lab")

# Directories the agent must never treat as a workspace or write into.
FORBIDDEN_WORKSPACE_PREFIXES = [
    os.path.normcase(os.path.join(LF_ROOT, "agent")),
    os.path.normcase(os.path.join(LF_ROOT, "scripts")),
    os.path.normcase(os.path.join(LF_ROOT, "runtime")),
    os.path.normcase(os.path.join(LF_ROOT, "models")),
    os.path.normcase(os.path.join(LF_ROOT, "benchmark")),
    os.path.normcase(os.path.join(LF_ROOT, ".git")),
    os.path.normcase(ERP_ROOT),
]

# Within a workspace, these path components are protected (never writable).
PROTECTED_COMPONENTS = {".git", "node_modules", "tests", "scripts", ".github", "public"}
# Protected basenames: manifests, lockfiles, build/test config, type decls.
PROTECTED_BASENAMES = {
    "package-lock.json", "pnpm-lock.yaml", "yarn.lock", "package.json",
    "tsconfig.json", "tsconfig.node.json", "vite.config.ts", "vite.config.js",
    "postcss.config.js", "tailwind.config.js", "index.html", "vite-env.d.ts",
}
# Protected by suffix/prefix: any executable config, env files, declaration files.
PROTECTED_SUFFIXES = (".config.js", ".config.ts", ".config.mjs", ".config.cjs", ".d.ts")
PROTECTED_PREFIXES = (".env",)
# Default: the model may only write under these workspace subdirectories.
ALLOWED_WRITE_SUBDIRS_DEFAULT = ("src",)


@dataclass
class Limits:
    max_file_bytes: int = 200_000          # 200 KB per generated file
    max_total_bytes: int = 1_000_000       # 1 MB per run
    max_files_per_run: int = 25
    max_repair_attempts: int = 3
    model_timeout_s: int = 600
    # Hard cap on TOTAL inference calls per run (plan + sections + corrective retries + repairs).
    # 0 = unlimited. Exceeding it raises BudgetError (never a silent extra call).
    max_total_inference_calls: int = 12
    # When False, modes perform NO in-mode corrective retry (schema/spec fixes). forge sets this False
    # when --max-repairs 0 unless --allow-corrective is passed, so MaxRepairs=0 truly disables retries.
    allow_corrective: bool = True
    # Token budgets for the proven 4096-ctx environment (approx; chars/4 heuristic).
    max_output_tokens: int = 1600          # num_predict; leaves input headroom within 4096 ctx
    max_input_tokens: int = 2200           # prompt budget; warn/trim beyond this
    skills_budget_chars: int = 2200        # progressive-skill text injected per request
    context_budget_chars: int = 3200       # project-file context injected per request


@dataclass
class AgentConfig:
    workspace: str
    task_file: str
    base_url: str = os.environ.get("LF_BASEURL", "http://127.0.0.1:11435")
    model: str = os.environ.get("LF_MODEL", "qwen3.5:4b-q4_K_M")
    num_ctx: int = 4096
    use_skills: bool = True            # M10.7 A/B: disable to measure skill value
    # Explicit write allowlist: the model may only create/modify files under these workspace subdirs.
    allowed_write_dirs: list[str] = field(default_factory=lambda: list(ALLOWED_WRITE_SUBDIRS_DEFAULT))
    limits: Limits = field(default_factory=Limits)
    # Allowlisted validation commands (argv lists). Run by harness with cwd=workspace.
    validation_commands: list[list[str]] = field(default_factory=list)
    # Optional browser-verification command (build + preview + Playwright/axe gates). Run AFTER the
    # CLI validations pass; its verify_report.json is parsed into structured repair diagnostics.
    browser_verify_command: list[str] = field(default_factory=list)
    evidence_dir: str = os.path.join(LF_ROOT, "evidence", "agent_runs")
    # Effective model profile (profiles.resolve()): name, per-call-kind token caps, stream, guidance size.
    # Empty dict = legacy behaviour (single max_output_tokens cap, no streaming).
    profile: dict = field(default_factory=dict)

    def canonical_workspace(self) -> str:
        ws = os.path.realpath(os.path.abspath(self.workspace))
        nc = os.path.normcase(ws)
        for p in FORBIDDEN_WORKSPACE_PREFIXES:
            if nc == p or nc.startswith(p + os.sep):
                raise SafetyError(f"Workspace '{ws}' is inside a forbidden/protected location.")
        if not os.path.isdir(ws):
            raise SafetyError(f"Workspace '{ws}' does not exist or is not a directory.")
        return ws


class SafetyError(Exception):
    pass


class BudgetError(Exception):
    """Raised when a run would exceed its total inference-call budget (no silent extra calls)."""
    pass


def _has_symlink_or_junction(path: str, root: str) -> bool:
    """True if any component of path (from root down) is a reparse point (symlink/junction)."""
    cur = root
    rel = os.path.relpath(path, root)
    if rel.startswith(".."):
        return True
    for part in rel.split(os.sep):
        if not part or part == ".":
            continue
        cur = os.path.join(cur, part)
        if os.path.islink(cur):
            return True
        # Windows junction / reparse-point detection
        if os.path.exists(cur):
            try:
                attrs = os.stat(cur, follow_symlinks=False).st_file_attributes  # py3.5+ on Windows
                if attrs & 0x400:  # FILE_ATTRIBUTE_REPARSE_POINT
                    return True
            except (AttributeError, OSError):
                pass
    return False


def resolve_in_workspace(ws: str, rel_path: str, allowed_subdirs=None) -> str:
    """Return a safe absolute path for rel_path inside ws, or raise SafetyError.

    allowed_subdirs: when provided (allowlist, e.g. ('src',)), the path's first component must be one
    of them — writes are confined to explicitly authorized subdirectories, not merely 'not forbidden'.
    """
    if not rel_path or rel_path.strip() == "":
        raise SafetyError("Empty path.")
    rel_path = rel_path.replace("\\", "/").lstrip("/")
    if os.path.isabs(rel_path) or re.match(r"^[A-Za-z]:", rel_path):
        raise SafetyError(f"Absolute paths are not allowed: {rel_path!r}")
    parts = [p for p in rel_path.split("/") if p not in ("", ".")]
    if any(p == ".." for p in parts):
        raise SafetyError(f"Path traversal is not allowed: {rel_path!r}")
    if not parts:
        raise SafetyError(f"No file named in path: {rel_path!r}")
    # Case-insensitive protected-component check (Windows paths are case-insensitive).
    lower_parts = [p.lower() for p in parts]
    for p in lower_parts:
        if p in {c.lower() for c in PROTECTED_COMPONENTS}:
            raise SafetyError(f"Protected directory component: {p!r}")
    base = parts[-1]
    lb = base.lower()
    if lb in {b.lower() for b in PROTECTED_BASENAMES}:
        raise SafetyError(f"Protected file: {base!r}")
    if lb.endswith(PROTECTED_SUFFIXES) or lb.startswith(PROTECTED_PREFIXES):
        raise SafetyError(f"Protected file pattern: {base!r}")
    if allowed_subdirs is not None:
        allow = {d.lower() for d in allowed_subdirs}
        if lower_parts[0] not in allow:
            raise SafetyError(f"Writes are restricted to {sorted(allow)}; got top-level {parts[0]!r}")
    target = os.path.realpath(os.path.join(ws, *parts))
    ncws, nct = os.path.normcase(ws), os.path.normcase(target)
    if not (nct == ncws or nct.startswith(ncws + os.sep)):
        raise SafetyError(f"Resolved path escapes workspace: {rel_path!r}")
    # check existing path chain for reparse points
    probe = target
    while True:
        parent = os.path.dirname(probe)
        if os.path.exists(probe) and _has_symlink_or_junction(probe, ws):
            raise SafetyError(f"Symlink/junction in path is not allowed: {rel_path!r}")
        if os.path.normcase(parent) == ncws or parent == probe:
            break
        probe = parent
    return target


# ---------- Minimal JSON-schema-ish validation for model file-op output ----------
FILEOPS_SCHEMA_DESC = {
    "summary": "string",
    "operations": [
        {"op": "'write'", "path": "relative string", "content": "string"}
    ],
}

def validate_fileops(obj: Any, limits: Limits) -> list[dict]:
    if not isinstance(obj, dict):
        raise SafetyError("Model output is not a JSON object.")
    ops = obj.get("operations")
    if not isinstance(ops, list) or not ops:
        raise SafetyError("Missing non-empty 'operations' array.")
    if len(ops) > limits.max_files_per_run:
        raise SafetyError(f"Too many operations ({len(ops)} > {limits.max_files_per_run}).")
    total = 0
    clean = []
    for i, op in enumerate(ops):
        if not isinstance(op, dict):
            raise SafetyError(f"operation[{i}] is not an object.")
        if op.get("op") != "write":
            raise SafetyError(f"operation[{i}].op must be 'write' (got {op.get('op')!r}).")
        path = op.get("path")
        content = op.get("content")
        if not isinstance(path, str) or not isinstance(content, str):
            raise SafetyError(f"operation[{i}] needs string 'path' and 'content'.")
        b = content.encode("utf-8")
        if len(b) > limits.max_file_bytes:
            raise SafetyError(f"operation[{i}] file too large ({len(b)} bytes).")
        total += len(b)
        clean.append({"op": "write", "path": path, "content": content})
    if total > limits.max_total_bytes:
        raise SafetyError(f"Total output too large ({total} bytes).")
    return clean


# ---------- Secret redaction for evidence logs ----------
_REDACT_PATTERNS = [
    (re.compile(r"(?i)\b(sk|pk|rk)-[A-Za-z0-9]{16,}\b"), "<REDACTED_KEY>"),
    (re.compile(r"(?i)bearer\s+[A-Za-z0-9._\-]{16,}"), "Bearer <REDACTED>"),
    (re.compile(r"(?i)\b(api[_-]?key|secret|token|password|passwd|pwd)\b\s*[:=]\s*\S+"),
     r"\1=<REDACTED>"),
    (re.compile(r"\b[A-Fa-f0-9]{40,}\b"), "<REDACTED_HEX>"),
    (re.compile(r"\bghp_[A-Za-z0-9]{20,}\b"), "<REDACTED_GH_TOKEN>"),
]

def redact(text: str) -> str:
    if not text:
        return text
    out = text
    for pat, repl in _REDACT_PATTERNS:
        out = pat.sub(repl, out)
    return out
