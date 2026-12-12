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
    ap.add_argument("--max-repairs", type=int, default=3)
    args = ap.parse_args()

    cmds = [shlex.split(c, posix=False) for c in args.validate]
    cfg = AgentConfig(
        workspace=args.workspace,
        task_file=args.task,
        num_ctx=args.ctx,
        limits=Limits(max_repair_attempts=args.max_repairs),
        validation_commands=cmds,
    )
    report = LocalForgeAgent(cfg).run()
    sys.exit(0 if report.get("result") == "PASS" else 1)

if __name__ == "__main__":
    main()
