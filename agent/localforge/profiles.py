"""Hardware-adaptive model profiles (lite / standard / pro).

A profile is ONLY a model tag + budgets; every profile drives the same project format and the same
generation architecture. Resolution order (highest first):
  explicit argument  >  env LF_PROFILE / LF_MODEL / LF_NUM_CTX  >  config/local.json  >  profiles.json default
config/local.json is per-workstation and git-ignored (it records the engineer's chosen profile and any
model override). Nothing here downloads or loads a model.
"""
from __future__ import annotations
import json, os
from .core import LF_ROOT

PROFILES_PATH = os.path.join(LF_ROOT, "config", "profiles.json")
LOCAL_PATH = os.path.join(LF_ROOT, "config", "local.json")
NAMES = ("lite", "standard", "pro")


class ProfileError(Exception):
    pass


def _read(path: str) -> dict:
    if not os.path.isfile(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_all() -> dict:
    d = _read(PROFILES_PATH)
    if not d.get("profiles"):
        raise ProfileError(f"missing or empty {PROFILES_PATH}")
    return d


def local_settings() -> dict:
    return _read(LOCAL_PATH)


def save_local(settings: dict) -> None:
    os.makedirs(os.path.dirname(LOCAL_PATH), exist_ok=True)
    with open(LOCAL_PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(settings, f, indent=2)


def resolve(name: str | None = None, model: str | None = None) -> dict:
    """Return the effective profile dict (with 'name' and 'model' filled) or raise ProfileError."""
    allp = load_all()
    local = local_settings()
    pname = name or os.environ.get("LF_PROFILE") or local.get("profile") or allp.get("default", "lite")
    if pname not in allp["profiles"]:
        raise ProfileError(f"unknown profile {pname!r}; choose one of {sorted(allp['profiles'])}")
    prof = dict(allp["profiles"][pname])
    prof["name"] = pname
    overrides = (local.get("models") or {})
    prof["model"] = (model or os.environ.get("LF_MODEL") or overrides.get(pname) or prof.get("model"))
    if os.environ.get("LF_NUM_CTX"):
        prof["num_ctx"] = int(os.environ["LF_NUM_CTX"])
    elif (local.get("num_ctx") or {}).get(pname):
        prof["num_ctx"] = int(local["num_ctx"][pname])
    if not prof.get("model"):
        raise ProfileError(
            f"profile {pname!r} has no model configured on this workstation. Install a local model, then: "
            f"forge.ps1 profile {pname} -Model <tag>  (and validate it: forge.ps1 doctor -Probe)")
    return prof


def select(name: str, model: str | None = None, num_ctx: int | None = None) -> dict:
    """Persist the workstation's profile choice (and optional model/context override)."""
    allp = load_all()
    if name not in allp["profiles"]:
        raise ProfileError(f"unknown profile {name!r}")
    local = local_settings()
    local["profile"] = name
    if model:
        local.setdefault("models", {})[name] = model
    if num_ctx:
        local.setdefault("num_ctx", {})[name] = int(num_ctx)
    save_local(local)
    return resolve(name)
