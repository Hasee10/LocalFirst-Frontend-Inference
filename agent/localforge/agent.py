"""LocalForge orchestrator: task -> skills -> context -> structured file ops -> validate -> bounded repair."""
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

class WorkspaceSnapshot:
    """Non-destructive task recovery. Copies workspace source files (excluding SKIP_DIRS) before a
    task and restores them on failure. Does NOT use git (no reset/clean/branch/history edits), per the
    repository's single-branch, revert-only policy — the authoritative `main` history is owned by the
    operator's milestone commits, not by transient agent checkpoints."""
    def __init__(self, ws: str, snap_dir: str):
        self.ws = ws
        self.base = os.path.join(snap_dir, "pre_task_snapshot")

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

    def restore(self):
        snap_rel = set()
        for root, _, files in os.walk(self.base):
            for fn in files:
                snap_rel.add(os.path.relpath(os.path.join(root, fn), self.base))
        # 1) restore snapshot files
        for rel in snap_rel:
            dst = os.path.join(self.ws, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(os.path.join(self.base, rel), dst)
        # 2) remove files the task created after the snapshot (workspace only, excl SKIP_DIRS)
        for f in self._iter():
            rel = os.path.relpath(f, self.ws)
            if rel not in snap_rel:
                try: os.remove(f)
                except OSError: pass

class LocalForgeAgent:
    def __init__(self, cfg: AgentConfig):
        self.cfg = cfg
        self.ws = cfg.canonical_workspace()
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.run_dir = os.path.join(cfg.evidence_dir, ts)
        os.makedirs(self.run_dir, exist_ok=True)
        self.client = OllamaClient(cfg.base_url, cfg.model, self.run_dir, cfg.limits.model_timeout_s)
        self.snap = WorkspaceSnapshot(self.ws, self.run_dir)
        self.log: list[str] = []

    def _say(self, m): self.log.append(m); print(m, flush=True)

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

    def context_blob(self, rel_files: list[str], budget: int = 14000) -> str:
        parts, used = [], 0
        for rel in rel_files:
            try:
                content = open(os.path.join(self.ws, rel), encoding="utf-8").read()
            except Exception:
                continue
            block = f"--- FILE: {rel} ---\n{content}\n"
            if used + len(block) > budget:
                block = block[: max(0, budget - used)] + "\n[...truncated for context budget...]\n"
            parts.append(block); used += len(block)
            if used >= budget: break
        return "\n".join(parts)

    # ---- model call producing validated ops ----
    def _request_ops(self, task: str, skills_text: str, ctx: str, tag: str) -> list[dict]:
        prompt = (
            f"PROJECT TASK:\n{task}\n\n"
            f"RELEVANT SKILLS (apply these):\n{skills_text}\n\n"
            f"CURRENT PROJECT FILES:\n{ctx if ctx.strip() else '(empty project)'}\n\n"
            "Return the JSON object now."
        )
        r = self.client.generate(prompt, system=SYSTEM_PROMPT, num_ctx=self.cfg.num_ctx,
                                 num_predict=2048, fmt="json", tag=tag)
        if r["error"]:
            raise RuntimeError(f"inference error: {r['error']}")
        text = r["text"].strip()
        try:
            obj = json.loads(text)
        except json.JSONDecodeError:
            # one corrective retry
            fix = self.client.generate(
                "Your previous output was not valid JSON. Return ONLY the JSON object for the same task:\n"
                + text[:4000], system=SYSTEM_PROMPT, num_ctx=self.cfg.num_ctx, num_predict=2048,
                fmt="json", tag=tag + "_fixjson")
            obj = json.loads(fix["text"].strip())
        return validate_fileops(obj, self.cfg.limits), r["timing"]

    # ---- apply with diff review ----
    def apply_ops(self, ops: list[dict], label: str) -> list[dict]:
        diffs = []
        for op in ops:
            target = resolve_in_workspace(self.ws, op["path"])
            old = ""
            if os.path.exists(target):
                try: old = open(target, encoding="utf-8").read()
                except Exception: old = ""
            new = op["content"]
            diff = "".join(difflib.unified_diff(
                old.splitlines(keepends=True), new.splitlines(keepends=True),
                fromfile=f"a/{op['path']}", tofile=f"b/{op['path']}"))
            diffs.append({"path": op["path"], "bytes": len(new.encode()), "diff": diff})
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "w", encoding="utf-8", newline="\n") as f:
                f.write(new)
        with open(os.path.join(self.run_dir, f"diffs_{label}.txt"), "w", encoding="utf-8") as f:
            for d in diffs:
                f.write(f"### {d['path']} ({d['bytes']} bytes)\n{d['diff']}\n\n")
        self._say(f"[apply:{label}] wrote {len(ops)} file(s): " + ", ".join(o["path"] for o in ops))
        return diffs

    # ---- allowlisted validation ----
    def validate(self) -> list[dict]:
        results = []
        for cmd in self.cfg.validation_commands:
            self._say(f"[validate] $ {' '.join(cmd)}")
            try:
                # Windows: .cmd/.bat (e.g. npm.cmd) must be run via cmd /c, not CreateProcess.
                run = (["cmd", "/c"] + cmd) if cmd and cmd[0].lower().endswith((".cmd", ".bat")) else cmd
                p = subprocess.run(run, cwd=self.ws, capture_output=True, text=True, timeout=600,
                                   shell=False)
                ok = p.returncode == 0
                tail = (p.stdout + "\n" + p.stderr).strip()
                results.append({"cmd": cmd, "ok": ok, "returncode": p.returncode,
                                "output_tail": tail[-4000:]})
                self._say(f"[validate] {'OK' if ok else 'FAIL('+str(p.returncode)+')'}")
            except Exception as e:
                results.append({"cmd": cmd, "ok": False, "error": str(e)})
                self._say(f"[validate] ERROR {e}")
        return results

    @staticmethod
    def _focus_errors(vres: list[dict], max_chars: int = 2500) -> str:
        chunks = []
        for r in vres:
            if not r.get("ok"):
                chunks.append(f"$ {' '.join(r['cmd'])}\n{r.get('output_tail') or r.get('error','')}")
        return ("\n\n".join(chunks))[:max_chars]

    # ---- main run ----
    def run(self) -> dict:
        t_start = time.time()
        report = {"workspace": self.ws, "model": self.cfg.model, "run_dir": self.run_dir,
                  "started_at": datetime.now(timezone.utc).isoformat(), "attempts": []}
        try:
            self._say(f"[localforge] ollama {self.client.version()} | ws={self.ws}")
            report["baseline_snapshot"] = self.snap.snapshot()  # non-destructive (no git)

            task = self.read_task()
            all_skills = skillmod.load_all(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "skills"))
            chosen = skillmod.select(all_skills, task, max_skills=3)
            self._say(f"[skills] selected: {[s.name for s in chosen] or '(none)'}")
            skills_text = skillmod.render(chosen)
            src_files = [f for f in self.project_files() if f.startswith("src/")] or self.project_files()
            ctx = self.context_blob(src_files, budget=8000)

            ops, timing = self._request_ops(task, skills_text, ctx, tag="initial")
            self.apply_ops(ops, "initial")
            vres = self.validate()
            report["attempts"].append({"kind": "initial", "ops": [o["path"] for o in ops],
                                        "validation": vres, "timing": timing})
            if all(r.get("ok") for r in vres):
                report["result"] = "PASS"
            else:
                # bounded repair loop
                report["result"] = "FAIL"
                for attempt in range(1, self.cfg.limits.max_repair_attempts + 1):
                    focus = self._focus_errors(vres)
                    self._say(f"[repair {attempt}/{self.cfg.limits.max_repair_attempts}] feeding focused errors")
                    src_files = [f for f in self.project_files() if f.startswith("src/")] or self.project_files()
                    ctx = self.context_blob(src_files, budget=8000)
                    repair_task = (task + "\n\nVALIDATION IS FAILING. Fix ONLY what these errors require:\n"
                                   + focus)
                    try:
                        rops, rt = self._request_ops(repair_task, skills_text, ctx, tag=f"repair{attempt}")
                        self.apply_ops(rops, f"repair{attempt}")
                        vres = self.validate()
                    except (SafetyError, Exception) as e:
                        self._say(f"[repair {attempt}] aborted: {e}")
                        report["attempts"].append({"kind": f"repair{attempt}", "error": str(e)})
                        break
                    report["attempts"].append({"kind": f"repair{attempt}",
                                               "ops": [o["path"] for o in rops], "validation": vres})
                    if all(r.get("ok") for r in vres):
                        report["result"] = "PASS"
                        break
                if report["result"] != "PASS":
                    self._say("[repair] exhausted attempts; restoring workspace from pre-task snapshot.")
                    self.snap.restore()
                    report["rolled_back"] = True
        except Exception as e:
            report["result"] = "ERROR"
            report["error"] = str(e)
            self._say(f"[error] {e}")
        report["elapsed_s"] = round(time.time() - t_start, 1)
        report["log"] = self.log
        with open(os.path.join(self.run_dir, "run_report.json"), "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)
        self._say(f"[done] result={report.get('result')} evidence={self.run_dir}")
        return report
