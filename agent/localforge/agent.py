"""LocalForge orchestrator: task -> skills -> context -> structured file ops ->
tsc/build + browser verification -> focused bounded repair -> accept or non-destructive restore."""
from __future__ import annotations
import difflib, json, os, re, shutil, subprocess, time
from datetime import datetime, timezone
from .core import AgentConfig, SafetyError, resolve_in_workspace, validate_fileops
from .client import OllamaClient
from . import skills as skillmod

SRC_EXT = {".tsx", ".ts", ".jsx", ".js", ".css", ".html", ".json", ".md"}
SKIP_DIRS = {"node_modules", ".git", "dist", ".vite", "__pycache__"}

SYSTEM_PROMPT = (
    "You are LocalForge, a disciplined local frontend engineer. You produce ONLY a single JSON object, "
    "no prose, no markdown fences. Schema:\n"
    '{"summary": string, "operations": [ {"op": "write", "path": "<relative path inside the workspace>", '
    '"content": "<full file contents>"} ]}\n'
    "Rules: paths are relative to the project root (never absolute, never use ..). Provide the COMPLETE file "
    "content for every file you write. Reuse existing files and conventions. Keep the diff minimal and correct. "
    "Do not invent backend calls or secrets. Output must be valid JSON only.\n"
    "EXAMPLE of the required shape (structure only, write real content for the real task):\n"
    '{"summary":"add hero","operations":[{"op":"write","path":"src/Hero.tsx",'
    '"content":"export default function Hero(){ return <section>Hi</section> }"}]}\n'
    "Never output a package.json, a lockfile, or any file you were not asked to create. "
    "The CURRENT PROJECT FILES section is read-only reference — do not copy it verbatim."
)

# Files never fed into the model context (noise / poison the small model).
_CTX_EXCLUDE_BASENAMES = {"package-lock.json", "pnpm-lock.yaml", "yarn.lock"}
_CTX_MAX_FILE_BYTES = 24000

# Actionable hints the local model can act on, per failing browser gate.
_GATE_HINTS = {
    "axe_serious_critical": "Accessibility violation (often color-contrast). Ensure text/background "
                            "contrast >= 4.5:1 (3:1 for large text/UI) — darken/lighten colors or raise weight.",
    "horizontal_overflow": "The page overflows horizontally at 375/768/1440px. Remove fixed widths wider "
                           "than the viewport; use max-width:100%, flex/grid wrapping, and clamp().",
    "runtime_errors": "The browser console/page reported JavaScript errors. Fix them so the page loads clean.",
    "keyboard_focus": "Keyboard focus could not reach/show an interactive element. Use real focusable "
                      "elements (<button>, <a>) with a visible focus style.",
    "reduced_motion": "Errors or excessive motion under prefers-reduced-motion. Gate non-essential "
                      "animation behind @media (prefers-reduced-motion: reduce).",
    "webgl_fallback": "With WebGL disabled the page rendered no content. Provide a non-WebGL fallback "
                      "(static markup) when the WebGL context is unavailable.",
    "responsive_screenshots": "Responsive capture failed.",
}


class WorkspaceSnapshot:
    """Non-destructive task recovery. Copies workspace source files (excluding SKIP_DIRS) before a
    task; on failure restores ONLY the paths this run wrote (tracked via track()): a modified file gets
    its snapshot content back, a file the run created is removed. Everything else in the workspace —
    including files an engineer edits or creates while a run is in progress — is left untouched.
    (V4 fix: the earlier version restored/deleted the whole tree and could discard concurrent human
    work.) Does NOT use git (no reset/clean/branch/history edits)."""
    def __init__(self, ws: str, snap_dir: str):
        self.ws = ws
        self.base = os.path.join(snap_dir, "pre_task_snapshot")
        self.touched: set[str] = set()

    def _iter(self):
        for root, dirs, files in os.walk(self.ws):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for fn in files:
                yield os.path.join(root, fn)

    def snapshot(self) -> str:
        for f in self._iter():
            rel = os.path.relpath(f, self.ws)
            dst = os.path.join(self.base, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(f, dst)
        return self.base

    def track(self, rel_path: str) -> None:
        """Record a workspace-relative path this run is about to write."""
        self.touched.add(os.path.normpath(rel_path.replace("/", os.sep)))

    def restore(self) -> list[str]:
        restored = []
        for rel in sorted(self.touched):
            src, dst = os.path.join(self.base, rel), os.path.join(self.ws, rel)
            if os.path.isfile(src):
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
                restored.append(f"restored {rel}")
            elif os.path.exists(dst):
                try:
                    os.remove(dst); restored.append(f"removed {rel} (created by this run)")
                except OSError:
                    pass
        return restored


class LocalForgeAgent:
    def __init__(self, cfg: AgentConfig):
        self.cfg = cfg
        self.ws = cfg.canonical_workspace()
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.run_dir = os.path.join(cfg.evidence_dir, ts)
        os.makedirs(self.run_dir, exist_ok=True)
        self.client = OllamaClient(cfg.base_url, cfg.model, self.run_dir, cfg.limits.model_timeout_s,
                                   max_calls=cfg.limits.max_total_inference_calls,
                                   stream=bool(cfg.profile.get("stream")), profile=cfg.profile.get("name"))
        self.snap = WorkspaceSnapshot(self.ws, self.run_dir)
        self.log: list[str] = []

    def _say(self, m): self.log.append(m); print(m, flush=True)

    @staticmethod
    def _approx_tokens(s: str) -> int:
        return (len(s) + 3) // 4

    # ---- context ----
    def read_task(self) -> str:
        with open(self.cfg.task_file, encoding="utf-8") as f:
            t = f.read()
        if len(t) > 20000:
            self._say(f"[warn] task is large ({len(t)} chars); included in full (no truncation).")
        return t

    def project_files(self) -> list[str]:
        out = []
        for root, dirs, files in os.walk(self.ws):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for fn in files:
                if fn in _CTX_EXCLUDE_BASENAMES:
                    continue
                if os.path.splitext(fn)[1].lower() not in SRC_EXT:
                    continue
                full = os.path.join(root, fn)
                try:
                    if os.path.getsize(full) > _CTX_MAX_FILE_BYTES:
                        continue
                except OSError:
                    continue
                out.append(os.path.relpath(full, self.ws).replace("\\", "/"))
        return sorted(out)

    def src_files(self) -> list[str]:
        pf = self.project_files()
        return [f for f in pf if f.startswith("src/")] or pf

    def relevant_files(self, task: str) -> list[str]:
        """Order source files by task relevance (explicitly named first, then entry points), so the
        most useful files win the context budget instead of alphabetical ordering."""
        files = self.src_files()
        tl = task.lower()
        def score(f: str) -> int:
            b = os.path.basename(f).lower()
            s = 0
            if b in tl or f.lower() in tl: s += 100   # explicitly named in the task
            if b in ("app.tsx", "main.tsx"): s += 10  # entry points
            return s
        return sorted(files, key=lambda f: (-score(f), f))

    def context_blob(self, rel_files: list[str], budget: int) -> str:
        parts, used, omitted = [], 0, []
        for rel in rel_files:
            try:
                content = open(os.path.join(self.ws, rel), encoding="utf-8").read()
            except Exception:
                continue
            block = f"--- FILE: {rel} ---\n{content}\n"
            if used + len(block) > budget:
                omitted.append(rel)   # skip the WHOLE file — never inject a partial (P1-E3)
                continue
            parts.append(block); used += len(block)
        if omitted:
            parts.append(f"[omitted {len(omitted)} file(s) for context budget: {', '.join(omitted)}]")
        return "\n".join(parts)

    # ---- model call producing validated ops ----
    def _fit_prompt(self, task: str, skills_text: str, ctx: str):
        """Enforce the input-token budget BEFORE inference. The task is mandatory and never truncated;
        skills then context (reference material) are trimmed to fit. If the task alone cannot fit, the
        task is rejected (caller should split it) rather than silently truncated."""
        budget = self.cfg.limits.max_input_tokens
        fixed = self._approx_tokens(SYSTEM_PROMPT) + self._approx_tokens(task) + 40  # +framing
        if fixed > budget:
            raise RuntimeError(
                f"Task too large for the {self.cfg.num_ctx}-ctx input budget "
                f"(~{fixed} > {budget} tokens). Split it into smaller, independent tasks.")
        rem_chars = max(0, (budget - fixed) * 4)
        if len(skills_text) > rem_chars:
            skills_text, ctx = skills_text[:rem_chars], ""
        else:
            ctx_budget = rem_chars - len(skills_text)
            if len(ctx) > ctx_budget:
                ctx = ""  # drop reference files wholesale rather than inject a partial (P1-E3)
        return skills_text, ctx

    def _request_ops(self, task: str, skills_text: str, ctx: str, tag: str):
        skills_text, ctx = self._fit_prompt(task, skills_text, ctx)
        prompt = (
            f"PROJECT TASK:\n{task}\n\n"
            f"RELEVANT SKILLS (apply these):\n{skills_text}\n\n"
            f"CURRENT PROJECT FILES (read-only reference):\n{ctx if ctx.strip() else '(empty project)'}\n\n"
            "Return the JSON object now."
        )
        in_tok = self._approx_tokens(SYSTEM_PROMPT + prompt)
        budget = self.cfg.limits.max_input_tokens
        # GUARANTEE prompt + output fit the context window: clamp num_predict to the free headroom
        # (num_ctx - actual prompt tokens - margin), so a large output budget can never exceed num_ctx.
        npredict = max(256, min(self.cfg.limits.max_output_tokens, self.cfg.num_ctx - in_tok - 96))
        meta_npredict = npredict
        r = self.client.generate(prompt, system=SYSTEM_PROMPT, num_ctx=self.cfg.num_ctx,
                                 num_predict=npredict, fmt="json", tag=tag)
        meta = dict(r["timing"]); meta["input_tokens_est"] = in_tok; meta["input_budget"] = budget
        if r["error"]:
            raise RuntimeError(f"inference error: {r['error']}")
        if meta.get("truncated"):
            self._say(f"[tokens] WARNING model output hit the length cap ({meta.get('num_predict')} tok) — "
                      f"possible truncation; validation will reject incomplete code.")
        text = r["text"].strip()
        try:
            obj = json.loads(text)
        except json.JSONDecodeError:
            fix = self.client.generate(
                "Your previous output was not valid JSON (it may have been cut off). Return ONLY the complete "
                "JSON object for the same task, smaller if needed:\n" + text[:3000],
                system=SYSTEM_PROMPT, num_ctx=self.cfg.num_ctx,
                num_predict=meta_npredict, fmt="json", tag=tag + "_fixjson")
            meta["json_retry"] = True
            obj = json.loads(fix["text"].strip())
        return validate_fileops(obj, self.cfg.limits), meta

    # ---- apply with diff review (skips no-op writes) ----
    def apply_ops(self, ops: list[dict], label: str) -> list[dict]:
        # Prevalidate ALL operations (schema already checked; here enforce the write allowlist +
        # protected-path rules) BEFORE writing anything — transactional, no partial authorization.
        planned = []
        for op in ops:
            target = resolve_in_workspace(self.ws, op["path"], allowed_subdirs=self.cfg.allowed_write_dirs)
            planned.append((op, target))
        diffs, written = [], []
        for op, target in planned:
            old = ""
            if os.path.exists(target):
                try: old = open(target, encoding="utf-8").read()
                except Exception: old = ""
            new = op["content"]
            if new == old:
                self._say(f"[apply:{label}] no-op (unchanged): {op['path']}")
                continue
            diff = "".join(difflib.unified_diff(
                old.splitlines(keepends=True), new.splitlines(keepends=True),
                fromfile=f"a/{op['path']}", tofile=f"b/{op['path']}"))
            diffs.append({"path": op["path"], "bytes": len(new.encode()), "diff": diff})
            self.snap.track(os.path.relpath(target, self.ws))   # restore scope = what THIS run wrote
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "w", encoding="utf-8", newline="\n") as f:
                f.write(new)
            written.append(op["path"])
        with open(os.path.join(self.run_dir, f"diffs_{label}.txt"), "w", encoding="utf-8") as f:
            for d in diffs:
                f.write(f"### {d['path']} ({d['bytes']} bytes)\n{d['diff']}\n\n")
        self._say(f"[apply:{label}] wrote {len(written)} file(s): " + (", ".join(written) or "(none)"))
        return diffs

    # ---- allowlisted CLI validation ----
    def validate(self) -> list[dict]:
        results = []
        for cmd in self.cfg.validation_commands:
            self._say(f"[validate] $ {' '.join(cmd)}")
            try:
                run = (["cmd", "/c"] + cmd) if cmd and cmd[0].lower().endswith((".cmd", ".bat")) else cmd
                p = subprocess.run(run, cwd=self.ws, capture_output=True, text=True, timeout=600, shell=False)
                ok = p.returncode == 0
                tail = (p.stdout + "\n" + p.stderr).strip()
                results.append({"cmd": cmd, "ok": ok, "returncode": p.returncode, "output_tail": tail[-4000:]})
                self._say(f"[validate] {'OK' if ok else 'FAIL('+str(p.returncode)+')'}")
            except Exception as e:
                results.append({"cmd": cmd, "ok": False, "error": str(e)})
                self._say(f"[validate] ERROR {e}")
        return results

    # ---- browser verification (M10.3): build + preview + Playwright/axe gates ----
    def _gate_hint(self, name: str, detail) -> str:
        base = _GATE_HINTS.get(name, name)
        d = json.dumps(detail, ensure_ascii=False) if detail is not None else ""
        if d and d not in ("null", "[]", "{}", '""'):
            base += f" Details: {d[:280]}"
        return base

    def browser_verify(self, label: str) -> dict | None:
        cmd = self.cfg.browser_verify_command
        if not cmd:
            return None
        ev = os.path.join(self.run_dir, f"browser_verify_{label}")
        os.makedirs(ev, exist_ok=True)
        env = os.environ.copy(); env["EVIDENCE_DIR"] = ev
        run = (["cmd", "/c"] + cmd) if cmd[0].lower().endswith((".cmd", ".bat", ".ps1")) else cmd
        self._say(f"[browser-verify:{label}] $ {' '.join(cmd)}")
        try:
            p = subprocess.run(run, cwd=self.ws, env=env, capture_output=True, text=True, timeout=600)
        except Exception as e:
            return {"ok": False, "diag": f"BROWSER VERIFICATION could not run: {e}", "evidence": ev,
                    "gates_failed": ["<run-error>"], "fatal": f"could not run: {e}"[:600]}
        report = os.path.join(ev, "verify_report.json")
        j = None
        if os.path.exists(report):
            try: j = json.load(open(report, encoding="utf-8"))
            except Exception: j = None
        gates_failed = []
        passing = []
        if j is not None:
            for name, g in j.get("gates", {}).items():
                if g.get("ok"):
                    passing.append(name)
                else:
                    gates_failed.append((name, g.get("detail")))
            # fail-closed: j['pass'] already incorporates missing_gates; require it true.
            ok = bool(j.get("pass")) and p.returncode == 0 and not j.get("missing_gates")
            fatal = j.get("fatal") or (f"missing gates: {j.get('missing_gates')}" if j.get("missing_gates") else None)
        else:
            ok = False
            fatal = "no verify_report.json produced (build/preview likely failed):\n" + \
                    ((p.stdout or "") + (p.stderr or ""))[-800:]
        diag = ""
        if not ok:
            lines = ["BROWSER VERIFICATION FAILED. Fix these specific issues and return the corrected file(s):"]
            for name, detail in gates_failed:
                lines.append(f"- {name}: {self._gate_hint(name, detail)}")
            if fatal:
                lines.append(f"- fatal: {str(fatal)[:300]}")
            diag = "\n".join(lines)
            cause = str(fatal).strip().splitlines()[0][:160] if fatal else ""
            self._say(f"[browser-verify:{label}] FAIL gates={[n for n, _ in gates_failed] or 'build/fatal'}"
                      + (f" | fatal: {cause}" if cause else ""))
        else:
            self._say(f"[browser-verify:{label}] PASS")
        # Keep the verifier's own crash text (first lines) so a FAIL is never recorded without a reason.
        fatal_short = None
        if fatal:
            fatal_short = "\n".join(str(fatal).strip().splitlines()[:3])[:600]
        return {"ok": ok, "diag": diag, "evidence": ev,
                "gates_failed": [n for n, _ in gates_failed], "passing": passing, "fatal": fatal_short}

    # ---- unified validation: CLI first, browser only if CLI passed ----
    def _run_validations(self, label: str):
        cli = self.validate()
        cli_ok = all(r.get("ok") for r in cli)
        browser = self.browser_verify(label) if (cli_ok and self.cfg.browser_verify_command) else None
        ok = cli_ok and (browser is None or browser["ok"])
        return cli, browser, ok

    @staticmethod
    def _focus(cli: list[dict], browser: dict | None, max_chars: int = 3000) -> str:
        chunks = []
        for r in cli:
            if not r.get("ok"):
                chunks.append(f"$ {' '.join(r['cmd'])}\n{r.get('output_tail') or r.get('error', '')}")
        if browser and not browser["ok"]:
            chunks.append(browser["diag"])
        return ("\n\n".join(chunks))[:max_chars]

    # ---- main run ----
    def run(self) -> dict:
        t_start = time.time()
        report = {"workspace": self.ws, "model": self.cfg.model, "run_dir": self.run_dir,
                  "num_ctx": self.cfg.num_ctx, "max_output_tokens": self.cfg.limits.max_output_tokens,
                  "started_at": datetime.now(timezone.utc).isoformat(), "attempts": []}
        try:
            self._say(f"[localforge] ollama {self.client.version()} | ws={self.ws} | ctx={self.cfg.num_ctx}")
            report["baseline_snapshot"] = self.snap.snapshot()  # non-destructive (no git)

            task = self.read_task()
            skills_root = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "skills")
            all_skills = skillmod.load_all(skills_root)
            chosen = skillmod.select(all_skills, task, max_skills=3) if self.cfg.use_skills else []
            self._say(f"[skills] use_skills={self.cfg.use_skills} selected: {[s.name for s in chosen] or '(none)'}")
            skills_text = (skillmod.render(chosen, budget_chars=self.cfg.limits.skills_budget_chars)
                           if chosen else "(no specialized skills provided; use general knowledge)")
            report["use_skills"] = self.cfg.use_skills
            report["skills_selected"] = [s.name for s in chosen]

            def build_ctx():
                return self.context_blob(self.relevant_files(task), budget=self.cfg.limits.context_budget_chars)

            ops, meta = self._request_ops(task, skills_text, build_ctx(), tag="initial")
            self.apply_ops(ops, "initial")
            cli, browser, ok = self._run_validations("initial")
            report["attempts"].append({"kind": "initial", "ops": [o["path"] for o in ops], "meta": meta,
                                        "cli": cli, "browser": (browser or {}).get("gates_failed"),
                                        "browser_ok": None if browser is None else browser["ok"],
                                        "browser_fatal": (browser or {}).get("fatal")})
            if ok:
                report["result"] = "PASS"
            else:
                report["result"] = "FAIL"
                for attempt in range(1, self.cfg.limits.max_repair_attempts + 1):
                    focus = self._focus(cli, browser)
                    # Anti-oscillation (P1-E8): tell the model which checks already pass so it stops
                    # regressing them while fixing the failures.
                    keep = (browser or {}).get("passing") or []
                    keep_line = (f"\nThese checks ALREADY PASS — keep them working, do not change what satisfies "
                                 f"them: {', '.join(keep)}.\n" if keep else "\n")
                    self._say(f"[repair {attempt}/{self.cfg.limits.max_repair_attempts}] feeding focused errors; keep={keep}")
                    repair_task = (task + "\n\nVALIDATION IS FAILING. Fix ONLY what these errors require, and "
                                   "return the complete corrected file(s)." + keep_line + "\nERRORS:\n" + focus)
                    try:
                        rops, rmeta = self._request_ops(repair_task, skills_text, build_ctx(), tag=f"repair{attempt}")
                        self.apply_ops(rops, f"repair{attempt}")
                        cli, browser, ok = self._run_validations(f"repair{attempt}")
                    except Exception as e:
                        self._say(f"[repair {attempt}] aborted: {e}")
                        report["attempts"].append({"kind": f"repair{attempt}", "error": str(e)})
                        break
                    report["attempts"].append({"kind": f"repair{attempt}", "ops": [o["path"] for o in rops],
                                               "meta": rmeta, "cli": cli,
                                               "browser": (browser or {}).get("gates_failed"),
                                               "browser_ok": None if browser is None else browser["ok"],
                                               "browser_fatal": (browser or {}).get("fatal")})
                    if ok:
                        report["result"] = "PASS"
                        break
                if report["result"] != "PASS":
                    self._say("[repair] exhausted attempts; restoring workspace from pre-task snapshot.")
                    self.snap.restore()
                    report["rolled_back"] = True
        except BaseException as e:   # includes KeyboardInterrupt: restore on interruption too
            report["result"] = "ERROR"
            report["error"] = f"{type(e).__name__}: {e}"
            self._say(f"[error] {report['error']}")
            try:
                if report.get("baseline_snapshot"):
                    self.snap.restore(); report["rolled_back"] = True
                    self._say("[error] workspace restored from pre-task snapshot.")
            except Exception as re:
                self._say(f"[error] restore failed: {re}")

        # token + duration accounting — count EVERY inference request from the evidence logs
        # (initial, repairs, malformed-JSON retries, and failed requests all write infer_*.json).
        pt = gt = calls = 0
        pe_ms = ev_ms = 0
        timed = 0
        for fn in os.listdir(self.run_dir):
            if fn.startswith("infer_") and fn.endswith(".json"):
                try:
                    rec = json.load(open(os.path.join(self.run_dir, fn), encoding="utf-8"))
                    t = rec.get("timing", {})
                    pt += t.get("prompt_tokens") or 0
                    gt += t.get("gen_tokens") or 0
                    calls += 1
                    if t.get("prompt_eval_ms") is not None and t.get("eval_ms") is not None:
                        pe_ms += t["prompt_eval_ms"]; ev_ms += t["eval_ms"]; timed += 1
                except Exception:
                    pass
        report["token_summary"] = {"total_prompt_tokens": pt, "total_gen_tokens": gt,
                                   "inference_calls": calls, "attempts": len(report["attempts"])}
        if timed:
            # Where the inference time went (only calls that reported durations are counted).
            report["token_summary"].update({
                "prompt_eval_s": round(pe_ms / 1000, 1), "generation_s": round(ev_ms / 1000, 1),
                "timed_calls": timed})
        report["elapsed_s"] = round(time.time() - t_start, 1)
        report["log"] = self.log
        with open(os.path.join(self.run_dir, "run_report.json"), "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)
        self._say(f"[done] result={report.get('result')} tokens(p/g)={pt}/{gt} "
                  f"elapsed={report['elapsed_s']}s evidence={self.run_dir}")
        return report
