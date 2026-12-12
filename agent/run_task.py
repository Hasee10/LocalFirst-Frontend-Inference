#!/usr/bin/env python3
"""LocalForge task runner (CLI).

Example:
  py -3.10 agent\\run_task.py --workspace frontend\\smoke --task frontend\\smoke\\TASK.md ^
     --validate "npm run typecheck" --validate "npm run build"

The model proposes validated structured file operations only; it never runs shell.
Validation commands are an operator-provided allowlist executed by this harness.
"""
import argparse, os, shlex, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from localforge.core import AgentConfig, Limits
from localforge.agent import LocalForgeAgent

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", required=True)
    ap.add_argument("--task", required=True)
    ap.add_argument("--ctx", type=int, default=4096)
    ap.add_argument("--validate", action="append", default=[],
                    help="A validation command string (repeatable). Executed by the harness in the workspace.")
    ap.add_argument("--browser-verify", default=None,
                    help="Optional browser-verification command string (build+preview+Playwright/axe gates). "
                         "Run after CLI validations pass; failures feed the repair loop automatically.")
    ap.add_argument("--max-repairs", type=int, default=3)
    ap.add_argument("--max-output-tokens", type=int, default=1600,
                    help="num_predict output budget (keep prompt + this under --ctx).")
    ap.add_argument("--no-skills", action="store_true",
                    help="Disable specialized design skills (M10.7 A/B baseline).")
    args = ap.parse_args()

    cmds = [shlex.split(c, posix=False) for c in args.validate]
    bverify = shlex.split(args.browser_verify, posix=False) if args.browser_verify else []
    cfg = AgentConfig(
        workspace=args.workspace,
        task_file=args.task,
        num_ctx=args.ctx,
        use_skills=not args.no_skills,
        limits=Limits(max_repair_attempts=args.max_repairs, max_output_tokens=args.max_output_tokens),
        validation_commands=cmds,
        browser_verify_command=bverify,
    )
    report = LocalForgeAgent(cfg).run()
    sys.exit(0 if report.get("result") == "PASS" else 1)

if __name__ == "__main__":
    main()
