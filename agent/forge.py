#!/usr/bin/env python3
"""forge — the single documented entry point for the LocalForge local frontend engine.

    python agent/forge.py compose --brief frontend/BRIEF_x.md   # primary: spec -> assembled primitives
    python agent/forge.py patch   --task  frontend/TASK_x.md --target src/Foo.tsx   # secondary: edits
    python agent/forge.py create  --task  frontend/TASK_x.md --target src/Foo.tsx   # fallback: novel file

Ordinary use needs no Claude session and no manual multi-command PowerShell: one brief, one command.
Every mode reuses the same safety boundary, build + browser gates, bounded repair, and non-destructive
rollback. Portable: the project root is derived from this file's location (override with env LF_ROOT);
inference uses the isolated endpoint (override with env LF_BASEURL, default 127.0.0.1:11435).
"""
from __future__ import annotations
import argparse, os, re, sys, urllib.request, json
from pathlib import Path


def ensure_runtime(base_url: str) -> str:
    """Fail fast with a clear message if the isolated runtime is not reachable."""
    try:
        with urllib.request.urlopen(base_url.rstrip("/") + "/api/version", timeout=8) as r:
            return json.loads(r.read().decode()).get("version", "?")
    except Exception as e:
        raise SystemExit(f"[forge] local runtime not reachable at {base_url} ({e}).\n"
                         f"        Start it first:  .\\scripts\\forge.ps1 start")


def _project_root_guard() -> Path:
    env = os.environ.get("LF_ROOT")
    root = Path(env).resolve() if env else Path(__file__).resolve().parent.parent
    if not (root / "agent" / "localforge").is_dir() or not (root / "frontend").is_dir():
        raise SystemExit(f"[forge] not a LocalForge checkout: {root} (expected agent/ and frontend/)")
    sys.path.insert(0, str(root / "agent"))
    return root


def _task_file(root: Path, workspace: Path, rel_or_abs: str) -> str:
    p = Path(rel_or_abs)
    if not p.is_absolute():
        p = root / p
    p = p.resolve()
    if not p.is_file() or p.suffix.lower() != ".md" or workspace not in p.parents:
        raise SystemExit(f"[forge] task/brief must be an existing .md file inside {workspace}")
    return str(p)


def build_cfg(root: Path, task_file: str, *, max_output_tokens: int, max_repairs: int,
              allow_corrective: bool = False, allowed_write_dirs=None, browser: bool = True,
              max_files: int = 1):
    from localforge.core import AgentConfig, Limits
    workspace = root / "frontend"
    browser_cmd = (["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                    str(root / "scripts" / "verify-frontend.ps1"), "-SkipBuild"] if browser else [])
    # Hard total inference-call budget: initial + (corrective per attempt) + repairs, + small margin.
    budget = 1 + (1 if allow_corrective else 0) + max_repairs * (2 if allow_corrective else 1) + 1
    return AgentConfig(
        workspace=str(workspace), task_file=task_file,
        base_url=os.environ.get("LF_BASEURL", "http://127.0.0.1:11435"),
        model=os.environ.get("LF_MODEL", "qwen3.5:4b-q4_K_M"), num_ctx=4096,
        use_skills=True,
        allowed_write_dirs=list(allowed_write_dirs or ["src"]),
        limits=Limits(max_files_per_run=max_files, max_repair_attempts=max_repairs,
                      max_output_tokens=max_output_tokens,
                      allow_corrective=allow_corrective, max_total_inference_calls=budget),
        evidence_dir=str(root / "evidence" / "agent_runs"),
        validation_commands=[["npm.cmd", "run", "build"]],
        browser_verify_command=browser_cmd,
    )


def cmd_create(args, root: Path) -> int:
    from localforge.modes import CreateAgent
    workspace = root / "frontend"
    task_file = _task_file(root, workspace, args.task)
    target = args.target.replace("\\", "/")
    if not re.fullmatch(r"src/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.(?:tsx|ts|jsx|js|css)", target):
        raise SystemExit("[forge] --target must be one explicit frontend src/ source path")
    cfg = build_cfg(root, task_file, max_output_tokens=args.max_output_tokens,
                    max_repairs=args.max_repairs,
                    allow_corrective=args.allow_corrective or args.max_repairs > 0,
                    browser=not args.no_browser)
    ensure_runtime(cfg.base_url)
    agent = CreateAgent(cfg, target=target, allow_svg=args.allow_svg, edit=args.edit)
    report = agent.run()
    return 0 if report.get("result") == "PASS" else 1


def cmd_patch(args, root: Path) -> int:
    from localforge.modes import PatchAgent
    workspace = root / "frontend"
    task_file = _task_file(root, workspace, args.task)
    target = args.target.replace("\\", "/")
    if not re.fullmatch(r"src/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.(?:tsx|ts|jsx|js|css)", target):
        raise SystemExit("[forge] --target must be one explicit frontend src/ source path")
    cfg = build_cfg(root, task_file, max_output_tokens=args.max_output_tokens,
                    max_repairs=args.max_repairs,
                    allow_corrective=args.allow_corrective or args.max_repairs > 0,
                    browser=not args.no_browser)
    ensure_runtime(cfg.base_url)
    report = PatchAgent(cfg, target=target, allow_svg=args.allow_svg).run()
    return 0 if report.get("result") == "PASS" else 1


def cmd_compose(args, root: Path) -> int:
    from localforge.modes import ComposeAgent
    workspace = root / "frontend"
    brief = _task_file(root, workspace, args.brief)
    cfg = build_cfg(root, brief, max_output_tokens=args.max_output_tokens,
                    max_repairs=args.max_repairs,
                    allow_corrective=args.allow_corrective or args.max_repairs > 0,
                    browser=not args.no_browser)
    ensure_runtime(cfg.base_url)
    report = ComposeAgent(cfg).run()
    return 0 if report.get("result") == "PASS" else 1


def main() -> int:
    ap = argparse.ArgumentParser(prog="forge", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)

    c = sub.add_parser("create", help="fallback: generate a genuinely novel small source file (raw)")
    c.add_argument("--task", required=True, help="task Markdown file inside frontend/")
    c.add_argument("--target", required=True, help="explicit target, e.g. src/StatusPill.tsx")
    c.add_argument("--allow-svg", action="store_true", help="permit inline SVG (off by default)")
    c.add_argument("--edit", action="store_true", help="include current target source for editing")
    c.add_argument("--max-output-tokens", type=int, default=1200)
    c.add_argument("--max-repairs", type=int, choices=(0, 1), default=1)
    c.add_argument("--allow-corrective", action="store_true",
                   help="permit one corrective inference retry even when --max-repairs 0")
    c.add_argument("--no-browser", action="store_true", help="skip browser gates (build only)")

    p = sub.add_parser("patch", help="secondary: targeted exact-match edits to an existing file")
    p.add_argument("--task", required=True, help="change-request Markdown file inside frontend/")
    p.add_argument("--target", required=True, help="existing file to edit, e.g. src/EngineStatus.tsx")
    p.add_argument("--allow-svg", action="store_true", help="permit SVG in the edited result")
    p.add_argument("--max-output-tokens", type=int, default=500)
    p.add_argument("--max-repairs", type=int, choices=(0, 1), default=1)
    p.add_argument("--allow-corrective", action="store_true",
                   help="permit one corrective inference retry even when --max-repairs 0")
    p.add_argument("--no-browser", action="store_true", help="skip browser gates (build only)")

    m = sub.add_parser("compose", help="primary: local model emits a design spec; foundation assembles it")
    m.add_argument("--brief", required=True, help="brand/design brief Markdown file inside frontend/")
    m.add_argument("--max-output-tokens", type=int, default=650)
    m.add_argument("--max-repairs", type=int, choices=(0, 1), default=1)
    m.add_argument("--allow-corrective", action="store_true",
                   help="permit one corrective inference retry even when --max-repairs 0")
    m.add_argument("--no-browser", action="store_true", help="skip browser gates (build only)")

    args = ap.parse_args()
    root = _project_root_guard()
    if args.mode == "create":
        return cmd_create(args, root)
    if args.mode == "patch":
        return cmd_patch(args, root)
    if args.mode == "compose":
        return cmd_compose(args, root)
    ap.error(f"unknown mode {args.mode!r}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
