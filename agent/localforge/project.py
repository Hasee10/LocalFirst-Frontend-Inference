"""Portable multi-project model for LocalForge V3.

A *project* is an independent directory holding its PageSpec and metadata; the shared Vite app renders
the ACTIVE project, and `forge export` (slice 6) emits a self-contained, runtime-independent copy.
Pure deterministic file management — NO inference here. Projects live under a configurable root
(env LF_PROJECTS, default <LF_ROOT>/projects) which is git-ignored so confidential briefs and generated
client code are never pushed by accident.
"""
from __future__ import annotations
import json, os, re, time
from .core import LF_ROOT

PROJECTS_ROOT = os.environ.get("LF_PROJECTS", os.path.join(LF_ROOT, "projects"))
_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,38}[a-z0-9]$")


class ProjectError(Exception):
    pass


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def safe_name(name: str) -> str:
    n = (name or "").strip().lower()
    if not _NAME_RE.match(n):
        raise ProjectError(f"invalid project name {name!r}; use 2-40 chars of [a-z0-9_-]")
    return n


def projects_root() -> str:
    os.makedirs(PROJECTS_ROOT, exist_ok=True)
    return PROJECTS_ROOT


def project_dir(name: str) -> str:
    return os.path.join(projects_root(), safe_name(name))


def exists(name: str) -> bool:
    return os.path.isfile(os.path.join(project_dir(name), "project.json"))


def list_projects() -> list[str]:
    root = projects_root()
    return sorted(d for d in os.listdir(root)
                  if os.path.isfile(os.path.join(root, d, "project.json")))


def _write_json(path: str, obj) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=2)


def _read_json(path: str):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def create(name: str, brief: str = "", force: bool = False) -> str:
    n = safe_name(name)
    d = project_dir(n)
    if exists(n) and not force:
        raise ProjectError(f"project {n!r} already exists; refuse to overwrite (use force)")
    os.makedirs(os.path.join(d, "components"), exist_ok=True)
    _write_json(os.path.join(d, "project.json"),
                {"name": n, "created": _now(), "brief": brief, "history": []})
    return d


def load_meta(name: str) -> dict:
    return _read_json(os.path.join(project_dir(name), "project.json"))


def save_meta(name: str, meta: dict) -> None:
    _write_json(os.path.join(project_dir(name), "project.json"), meta)


def add_history(name: str, event: dict) -> None:
    meta = load_meta(name)
    meta.setdefault("history", []).append({"at": _now(), **event})
    save_meta(name, meta)


def spec_path(name: str) -> str:
    return os.path.join(project_dir(name), "page.spec.json")


def load_spec(name: str):
    p = spec_path(name)
    return _read_json(p) if os.path.isfile(p) else None


def save_spec(name: str, spec: dict) -> None:
    _write_json(spec_path(name), spec)


def set_active(name: str) -> str:
    n = safe_name(name)
    if not exists(n):
        raise ProjectError(f"no such project {n!r}")
    with open(os.path.join(projects_root(), "active.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(n)
    return n


def active() -> str | None:
    p = os.path.join(projects_root(), "active.txt")
    if not os.path.isfile(p):
        return None
    n = open(p, encoding="utf-8").read().strip()
    return n if n and exists(n) else None
