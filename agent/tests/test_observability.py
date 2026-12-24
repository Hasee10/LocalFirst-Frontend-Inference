"""Observability + verifier-robustness regressions.

1. Every inference record splits time into prompt evaluation vs generation (prompt_eval_ms / eval_ms and
   tokens-per-second), and a run's token_summary aggregates them.
2. A browser verifier crash (`fatal`) is carried into the run report and the console, so a FAIL is never
   recorded without a reason (the two blank FAILs in evidence/agent_runs/20261215_165845 and _171011).
3. The real-browser interaction test (frontend/tests/interact.test.mjs) passes: a covered or vanishing
   button can no longer crash the whole gate run.
No local-model inference is used: the HTTP layer is stubbed.
"""
from __future__ import annotations
import json, os, shutil, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from localforge import core  # noqa: E402
from localforge.agent import LocalForgeAgent  # noqa: E402
from localforge.client import OllamaClient, _rate_fields  # noqa: E402
from localforge.core import AgentConfig, Limits  # noqa: E402

FAKE_RESPONSE = {"response": "{}", "done": True, "done_reason": "stop",
                 "prompt_eval_count": 400, "prompt_eval_duration": 25_000_000_000,   # 400 tok in 25 s
                 "eval_count": 160, "eval_duration": 40_000_000_000,                 # 160 tok in 40 s
                 "load_duration": 30_000_000, "total_duration": 65_100_000_000}


class TestRateFields(unittest.TestCase):
    def test_split_and_rates(self):
        f = _rate_fields(FAKE_RESPONSE)
        self.assertEqual(f["prompt_eval_ms"], 25000)
        self.assertEqual(f["eval_ms"], 40000)
        self.assertEqual(f["prompt_tok_s"], 16.0)
        self.assertEqual(f["gen_tok_s"], 4.0)

    def test_missing_durations_are_none_not_invented(self):
        f = _rate_fields({"response": "", "eval_count": 5})
        self.assertEqual(f, {"prompt_eval_ms": None, "eval_ms": None, "prompt_tok_s": None, "gen_tok_s": None})

    def test_recorded_in_inference_evidence(self):
        ev = tempfile.mkdtemp(prefix="forge_ev_")
        try:
            c = OllamaClient("http://127.0.0.1:11435", "m", ev)
            c._post = lambda path, body: dict(FAKE_RESPONSE)
            out = c.generate("hi", fmt=None, tag="t")
            self.assertEqual(out["timing"]["gen_tok_s"], 4.0)
            rec = json.load(open(os.path.join(ev, "infer_001_t.json"), encoding="utf-8"))
            self.assertEqual(rec["timing"]["prompt_eval_ms"], 25000)
        finally:
            shutil.rmtree(ev, ignore_errors=True)


def _verifier_script(report: dict, exit_code: int = 1) -> list[str]:
    """A stand-in browser verifier that writes a given verify_report.json to EVIDENCE_DIR."""
    code = ("import json,os;p=os.path.join(os.environ['EVIDENCE_DIR'],'verify_report.json');"
            f"json.dump(json.loads({json.dumps(report)!r}),open(p,'w'));raise SystemExit({exit_code})")
    return [sys.executable, "-c", code]


CRASH = {"pass": False, "gates": {"keyboard_focus": {"ok": True, "detail": {}}},
         "missing_gates": ["axe_after_interaction", "runtime_errors"],
         "fatal": "elementHandle.click: Timeout 30000ms exceeded.\nCall log:\n  - attempting click action\n  - more"}


class _OneWriteAgent(LocalForgeAgent):
    """Writes one file and makes one stubbed inference call — exercises run() without the model."""
    def _request_ops(self, task, skills_text, ctx, tag):
        self.client.generate("hi", fmt=None, tag=tag)
        return [{"op": "write", "path": "src/x.ts", "content": "export const x = 1\n"}], {}


class TestFatalCarriedIntoReport(unittest.TestCase):
    def setUp(self):
        self.ws = tempfile.mkdtemp(prefix="forge_ws_")
        os.makedirs(os.path.join(self.ws, "src"))
        self.ev = tempfile.mkdtemp(prefix="forge_ev_")
        self.task = os.path.join(self.ws, "task.md")
        open(self.task, "w", encoding="utf-8").write("task")

    def tearDown(self):
        shutil.rmtree(self.ws, ignore_errors=True)
        shutil.rmtree(self.ev, ignore_errors=True)

    def _cfg(self, report):
        return AgentConfig(workspace=self.ws, task_file=self.task, use_skills=False,
                           validation_commands=[[sys.executable, "-c", "pass"]],
                           browser_verify_command=_verifier_script(report),
                           limits=Limits(max_repair_attempts=0), evidence_dir=self.ev)

    def test_browser_verify_returns_fatal(self):
        a = LocalForgeAgent(self._cfg(CRASH))
        b = a.browser_verify("initial")
        self.assertFalse(b["ok"])
        self.assertIn("elementHandle.click: Timeout", b["fatal"])
        self.assertLessEqual(len(b["fatal"].splitlines()), 3)          # compact, not the whole call log
        self.assertTrue(any("fatal: elementHandle.click" in line for line in a.log))

    def test_run_report_records_fatal_and_time_split(self):
        a = _OneWriteAgent(self._cfg(CRASH))
        a.client.version = lambda: "stub"
        a.client._post = lambda path, body: dict(FAKE_RESPONSE)
        report = a.run()
        self.assertNotEqual(report["result"], "PASS")
        att = report["attempts"][0]
        self.assertIn("elementHandle.click: Timeout", att["browser_fatal"])
        ts = report["token_summary"]
        self.assertEqual(ts["prompt_eval_s"], 25.0)
        self.assertEqual(ts["generation_s"], 40.0)
        self.assertEqual(ts["timed_calls"], 1)
        self.assertFalse(os.path.exists(os.path.join(self.ws, "src", "x.ts")))   # rolled back

    def test_pass_has_no_fatal(self):
        ok = {"pass": True, "gates": {"keyboard_focus": {"ok": True, "detail": {}}}}
        cfg = self._cfg(ok)
        cfg.browser_verify_command = _verifier_script(ok, exit_code=0)
        b = LocalForgeAgent(cfg).browser_verify("initial")
        self.assertTrue(b["ok"])
        self.assertIsNone(b["fatal"])


class TestInteractionHelperInRealBrowser(unittest.TestCase):
    def test_covered_or_vanishing_button_never_crashes(self):
        node = shutil.which("node")
        fe = os.path.join(core.LF_ROOT, "frontend")
        if not node or not os.path.isdir(os.path.join(fe, "node_modules", "@playwright")):
            self.skipTest("node / frontend dependencies not installed")
        env = dict(os.environ)
        env.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(core.LF_ROOT, "runtime", "pw-browsers"))
        p = subprocess.run([node, os.path.join("tests", "interact.test.mjs")], cwd=fe, env=env,
                           capture_output=True, text=True, timeout=180)
        line = next((l for l in p.stdout.splitlines() if l.startswith("{")), None)
        if line is None:
            self.skipTest(f"no browser available for the interaction test: {(p.stderr or '')[-200:]}")
        result = json.loads(line)
        self.assertTrue(result["pass"], result)
        by = {r["case"]: r for r in result["results"]}
        self.assertEqual(by["covered by overlay (skip-link case)"]["method"], "keyboard")
        self.assertTrue(by["covered by overlay (skip-link case)"]["activated"])
        self.assertEqual(by["hidden after scan (race case)"]["method"], "failed")
        self.assertTrue(all(r["ms"] < 10000 and r["threw"] is None for r in result["results"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
