#!/usr/bin/env python3
"""Deliberate, sanitized publication of demo evidence (the repository is PUBLIC).

Copies ONLY an allowlist of artifacts from a private run directory (evidence/agent_runs/<ts>, git-ignored)
into evidence/demos/<name>/ (tracked): screenshots, the browser verification report, the model's
inference records (prompt/response/timing; already secret-redacted by the client), and a trimmed run
summary. It never copies snapshots, diffs of private source, or anything else. Use it only for
fictional/demo briefs you are allowed to publish — never for client work.

    python scripts/publish_demo.py --run evidence/agent_runs/20261213_203905 --name B_monolith
"""
from __future__ import annotations
import argparse, glob, json, os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SECRET = re.compile(r"(?i)(api[_-]?key|secret|token|password|bearer)\s*[:=]\s*\S+")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--name", required=True, help="folder under evidence/demos/")
    ap.add_argument("--subdir", default="", help="optional subfolder (e.g. 'rerun_failed')")
    a = ap.parse_args()
    run = a.run if os.path.isabs(a.run) else os.path.join(ROOT, a.run)
    if not os.path.isfile(os.path.join(run, "run_report.json")):
        sys.exit(f"not a run directory: {run}")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", a.name):
        sys.exit("invalid demo name")
    dest = os.path.join(ROOT, "evidence", "demos", a.name, a.subdir)
    os.makedirs(dest, exist_ok=True)
    copied = []
    for f in sorted(glob.glob(os.path.join(run, "infer_*.json")) + glob.glob(os.path.join(run, "replay_*.json"))):
        text = open(f, encoding="utf-8").read()
        if SECRET.search(text):
            sys.exit(f"refusing: possible secret pattern in {os.path.basename(f)}")
        shutil.copy2(f, dest); copied.append(os.path.basename(f))
    for vdir in sorted(glob.glob(os.path.join(run, "browser_verify_*"))):
        for f in glob.glob(os.path.join(vdir, "*.png")) + glob.glob(os.path.join(vdir, "verify_report.json")):
            shutil.copy2(f, dest); copied.append(os.path.basename(f))
    rep = json.load(open(os.path.join(run, "run_report.json"), encoding="utf-8"))
    summary = {k: rep.get(k) for k in ("model", "num_ctx", "started_at", "result", "error", "token_summary",
                                       "elapsed_s", "skills_selected", "log")}
    if rep.get("attempts"):
        meta = rep["attempts"][0].get("meta", {})
        summary["meta"] = {k: meta.get(k) for k in ("mode", "requirements", "normalized", "design", "sections")}
        summary["page_spec"] = meta.get("page_spec")
    summary["source_run"] = os.path.basename(run)
    with open(os.path.join(dest, "run_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    copied.append("run_summary.json")
    print(f"published {len(copied)} files -> {os.path.relpath(dest, ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
