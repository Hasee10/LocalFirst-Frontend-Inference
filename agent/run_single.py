#!/usr/bin/env python3
"""LocalForge: bounded single-file source generation without JSON wrapping.
Install as agent/run_single.py. Reuses existing LocalForge validation, evidence,
and rollback. No model-selected paths, hidden JSON recovery, or cloud calls.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import re
import sys

SYSTEM = (
    "You are a compact React/TypeScript frontend engineer. Output ONLY the complete "
    "source code of the named file, not JSON or prose. Use the existing stack. "
    "No new dependencies, long SVG paths, embedded assets or unnecessary imports. "
    "Do not invent facts or network requests. Finish the complete source within the "
    "output limit. Use concise JSX and Tailwind classes when appropriate."
)


def extract_source(text: str, max_chars: int = 5000) -> str:
    """Accept raw code or one complete fenced code block; reject truncated fences."""
    s = text.strip()
    if s.startswith("```"):
        m = re.fullmatch(r"```(?:tsx|typescript|ts|jsx|javascript|js|css)?[ \t]*\r?\n(.*?)\r?\n```", s, re.S | re.I)
        if not m:
            raise ValueError("Incomplete or invalid source fence; no automatic retry")
        s = m.group(1).strip()
    if not s or "```" in s or s.startswith("{\"summary\""):
        raise ValueError("Expected a complete source file, not JSON or commentary")
    if len(s) > max_chars:
        raise ValueError(f"Generated source exceeds {max_chars} characters")
    return s + "\n"


def make_prompt(task: str, target: str, skills: str, current: str,
                ctx: int, requested: int) -> tuple[str, int]:
    # A conservative heuristic, NOT the exact model tokenizer. Keep wide headroom.
    # Avoid cutting code mid-file; refuse instead if essential content is oversized.
    skill = skills.split("\n## SKILL:", 1)[0].strip()
    if len(skill) > 650:
        skill = skill[:650].rsplit("\n", 1)[0]
    prompt = f"TARGET FILE: {target}\nTASK:\n{task.strip()}\n"
    if skill:
        prompt += f"\nOPTIONAL DESIGN GUIDANCE:\n{skill}\n"
    if current:
        prompt += f"\nCURRENT TARGET SOURCE:\n{current}\n"
    prompt += "\nReturn only complete source code. No JSON. No explanations."
    estimated = (len((SYSTEM + prompt).encode('utf-8')) + 1) // 2
    available = ctx - estimated - 256
    cap = min(requested, available)
    if cap < 400:
        raise ValueError("Task/current source too large for conservative 4K budget; split the task")
    return prompt, cap


def request_source(client, task: str, target: str, skills: str, current: str,
                   ctx: int, requested: int, tag: str, max_chars: int,
                   no_svg: bool = False):
    prompt, cap = make_prompt(task, target, skills, current, ctx, requested)
    result = client.generate(prompt, system=SYSTEM, num_ctx=ctx, num_predict=cap,
                             fmt=None, think=False, tag=tag)
    if result.get("error"):
        raise RuntimeError(f"Local inference failed: {result['error']}")
    meta = dict(result.get("timing") or {})
    if meta.get("truncated"):
        raise RuntimeError("Output token limit reached; discarded incomplete source without a retry")
    source = extract_source(result.get("text", ""), max_chars)
    if no_svg and re.search(r"<svg\b|<path\b", source, re.I):
        raise ValueError("Task disallows inline SVG; no source applied")
    meta["mode"] = "single-source"
    meta["num_predict"] = cap
    return source, meta


def self_test() -> None:
    class Stub:
        def __init__(self, result): self.result, self.calls = result, []
        def generate(self, prompt, **kwargs):
            self.calls.append((prompt, kwargs))
            return self.result
    good = "export default function Hero() { return <main>LOCALFIRST</main> }"
    s = Stub({"text": good, "error": None, "timing": {"truncated": False}})
    out, meta = request_source(s, "Create a hero", "src/Hero.tsx", "", "", 4096, 1000, "initial", 5000, True)
    assert out == good + "\n" and meta["mode"] == "single-source"
    assert len(s.calls) == 1 and s.calls[0][1]["fmt"] is None
    assert s.calls[0][1]["num_ctx"] == 4096 and not s.calls[0][1]["think"]
    assert extract_source("```tsx\n" + good + "\n```") == out
    bad = [
        ({"text": good[:15], "error": None, "timing": {"truncated": True}}, "truncated"),
        ({"text": "```tsx\n" + good, "error": None, "timing": {}}, "fence"),
        ({"text": "<svg><path /></svg>", "error": None, "timing": {}}, "svg"),
        ({"text": "", "error": "timeout", "timing": {}}, "transport"),
        ({"text": "", "error": None, "timing": {}}, "empty"),
    ]
    for result, name in bad:
        stub = Stub(result)
        try:
            request_source(stub, "Create a hero", "src/Hero.tsx", "", "", 4096, 1000, "initial", 5000, True)
        except (ValueError, RuntimeError):
            assert len(stub.calls) == 1, name
        else:
            raise AssertionError(name)
    stub = Stub(s.result)
    try:
        request_source(stub, "x" * 16000, "src/Hero.tsx", "", "", 4096, 1000, "initial", 5000)
    except ValueError:
        assert not stub.calls
    else:
        raise AssertionError("oversize prompt not rejected")
    print("PASS: raw output, complete fence, no JSON mode, capped generation, 5 fail-fast cases, oversized prompt. Mock tests only; no inference.")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--task", help="Task Markdown file, relative to project root or absolute")
    ap.add_argument("--target", help="Explicit file relative to frontend, e.g. src/Hero.tsx")
    ap.add_argument("--edit", action="store_true", help="Include current target source on initial request")
    ap.add_argument("--no-svg", action="store_true", help="Reject inline SVG in generated source")
    ap.add_argument("--max-output-tokens", type=int, default=1000)
    ap.add_argument("--max-repairs", type=int, choices=(0, 1), default=0)
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return 0
    if not args.task or not args.target:
        ap.error("--task and --target are required")
    if not 400 <= args.max_output_tokens <= 1600:
        ap.error("output budget must be 400–1600")
    root = Path(__file__).resolve().parent.parent
    # A narrow, deliberate integration with the existing project; never run in ERP.
    expected = Path(r"D:\Local_Frontend_Inference").resolve()
    if os.path.normcase(str(root)) != os.path.normcase(str(expected)):
        ap.error("Install this script in D:\\Local_Frontend_Inference\\agent")
    sys.path.insert(0, str(root / "agent"))
    from localforge.core import AgentConfig, Limits, resolve_in_workspace, validate_fileops
    from localforge.agent import LocalForgeAgent

    workspace = root / "frontend"
    target = args.target.replace("\\", "/")
    # Reject ambiguous paths rather than relying on the base harness to normalize them.
    if not re.fullmatch(r"src/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.(?:tsx|ts|jsx|js|css)", target):
        ap.error("Target must be one explicit frontend src/ source path")
    resolved = Path(resolve_in_workspace(str(workspace), target, allowed_subdirs=["src"]))
    if resolved != workspace.joinpath(*target.split("/")):
        ap.error("Target alias or symlink is not allowed")
    taskfile = Path(args.task)
    if not taskfile.is_absolute():
        taskfile = root / taskfile
    taskfile = taskfile.resolve()
    if not taskfile.is_file() or taskfile.suffix.lower() != ".md" or workspace not in taskfile.parents:
        ap.error("Task must be an existing Markdown file inside frontend/")

    class SingleSourceAgent(LocalForgeAgent):
        def relevant_files(self, task):
            return [target] if resolved.is_file() else []

        def _request_ops(self, task, skills_text, ctx, tag):
            current = ""
            if (args.edit or tag != "initial") and resolved.is_file():
                current = resolved.read_text(encoding="utf-8")
            self._say(f"[single-source] {tag}: {target}; no JSON recovery; local inference")
            code, meta = request_source(self.client, task, target, skills_text, current,
                                        self.cfg.num_ctx, self.cfg.limits.max_output_tokens,
                                        tag, 5000, args.no_svg)
            # The target comes from the operator, never from model output.
            ops = validate_fileops({"summary": "Single-file source generation", "operations": [
                {"op": "write", "path": target, "content": code}]}, self.cfg.limits)
            return ops, meta

    cfg = AgentConfig(
        workspace=str(workspace), task_file=str(taskfile),
        base_url="http://127.0.0.1:11435", model="qwen3.5:4b-q4_K_M", num_ctx=4096,
        limits=Limits(max_files_per_run=1, max_repair_attempts=args.max_repairs,
                      max_output_tokens=args.max_output_tokens),
        evidence_dir=str(root / "evidence" / "agent_runs"),
        validation_commands=[["npm.cmd", "run", "build"]],
        browser_verify_command=["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                                "-File", str(root / "scripts" / "verify-frontend.ps1"), "-SkipBuild"],
    )
    report = SingleSourceAgent(cfg).run()
    return 0 if report.get("result") == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
