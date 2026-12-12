"""Focused unit tests for the generation modes (CREATE in slice 1; PATCH/COMPOSE added later).

Pure logic — NO local inference and NO network. The model client is a stub so these tests assert the
mode's contract: raw-source extraction, truncation + boilerplate rejection, the no-hidden-recovery
guarantee (exactly one inference call), and operator-target authorization.
"""
from __future__ import annotations
import os, sys, tempfile, shutil, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # agent/
from localforge.core import AgentConfig, Limits, SafetyError  # noqa: E402
from localforge import modes  # noqa: E402


class _StubClient:
    """Stands in for OllamaClient.generate; records calls, returns a canned result."""
    def __init__(self, text="", error=None, truncated=False):
        self.result = {"text": text, "error": error,
                       "timing": {"truncated": truncated, "done_reason": "stop",
                                  "prompt_tokens": 10, "gen_tokens": 20, "num_predict": 100}}
        self.calls = []

    def generate(self, prompt, **kw):
        self.calls.append((prompt, kw))
        return self.result


GOOD = "export default function Widget() {\n  return <section>Hello</section>\n}"


class TestExtractSource(unittest.TestCase):
    def test_raw_ok(self):
        self.assertEqual(modes.extract_source(GOOD), GOOD + "\n")

    def test_one_complete_fence_ok(self):
        self.assertEqual(modes.extract_source("```tsx\n" + GOOD + "\n```"), GOOD + "\n")

    def test_truncated_fence_rejected(self):
        with self.assertRaises(ValueError):
            modes.extract_source("```tsx\n" + GOOD)   # no closing fence

    def test_json_rejected(self):
        with self.assertRaises(ValueError):
            modes.extract_source('{"summary":"x","operations":[]}')

    def test_empty_rejected(self):
        with self.assertRaises(ValueError):
            modes.extract_source("   ")

    def test_oversize_rejected(self):
        with self.assertRaises(ValueError):
            modes.extract_source("x" * 50, max_chars=10)


class _CreateFixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="forge_ws_")
        os.makedirs(os.path.join(self.tmp, "src"), exist_ok=True)
        self.ev = tempfile.mkdtemp(prefix="forge_ev_")
        self.cfg = AgentConfig(workspace=self.tmp, task_file=__file__,
                               limits=Limits(max_files_per_run=1, max_repair_attempts=0),
                               evidence_dir=self.ev)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)
        shutil.rmtree(self.ev, ignore_errors=True)

    def _agent(self, **kw):
        a = modes.CreateAgent(self.cfg, target="src/Widget.tsx", **kw)
        return a


class TestCreateAgent(_CreateFixture):
    def test_accepts_complete_source_single_call(self):
        a = self._agent()
        a.client = _StubClient(text=GOOD)
        ops, meta = a._request_ops("Make a widget", "", "", "initial")
        self.assertEqual(len(ops), 1)
        self.assertEqual(ops[0]["path"], "src/Widget.tsx")
        self.assertEqual(ops[0]["content"], GOOD + "\n")
        self.assertEqual(meta["mode"], "create")
        self.assertEqual(len(a.client.calls), 1)            # no hidden recovery call
        self.assertIsNone(a.client.calls[0][1]["fmt"])      # raw output, not JSON

    def test_rejects_truncation_no_retry(self):
        a = self._agent()
        a.client = _StubClient(text=GOOD, truncated=True)
        with self.assertRaises(RuntimeError):
            a._request_ops("Make a widget", "", "", "initial")
        self.assertEqual(len(a.client.calls), 1)            # still only one call

    def test_rejects_boilerplate_svg(self):
        a = self._agent(allow_svg=False)
        a.client = _StubClient(text='export default () => <svg><path d="M0 0"/></svg>')
        with self.assertRaises(RuntimeError):
            a._request_ops("Make a widget", "", "", "initial")

    def test_allows_svg_when_permitted(self):
        a = self._agent(allow_svg=True)
        svg = 'export default function I() {\n  return <svg viewBox="0 0 1 1"><path d="M0 0"/></svg>\n}'
        a.client = _StubClient(text=svg)
        ops, _ = a._request_ops("icon", "", "", "initial")
        self.assertIn("<svg", ops[0]["content"])
        # when svg permitted, no stop sequences are sent
        self.assertIsNone(a.client.calls[0][1].get("stop"))

    def test_stop_sequences_sent_when_svg_prohibited(self):
        a = self._agent(allow_svg=False)
        a.client = _StubClient(text=GOOD)
        a._request_ops("Make a widget", "", "", "initial")
        self.assertIn("<path", a.client.calls[0][1].get("stop") or [])


class TestTargetAuthorization(_CreateFixture):
    def test_rejects_traversal(self):
        with self.assertRaises(SafetyError):
            modes.CreateAgent(self.cfg, target="src/../package.json")

    def test_rejects_outside_allowlist(self):
        with self.assertRaises((SafetyError,)):
            modes.CreateAgent(self.cfg, target="lib/Widget.tsx")

    def test_rejects_protected_component(self):
        with self.assertRaises(SafetyError):
            modes.CreateAgent(self.cfg, target="src/tests/Widget.tsx")

    def test_rejects_bad_extension(self):
        # .md is not an allowed source extension -> rejected before workspace resolution
        with self.assertRaises((SafetyError, Exception)):
            modes.CreateAgent(self.cfg, target="src/notes.md")


if __name__ == "__main__":
    unittest.main(verbosity=2)
