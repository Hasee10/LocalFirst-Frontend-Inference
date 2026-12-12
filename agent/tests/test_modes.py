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


class TestApplyExactEdits(unittest.TestCase):
    def test_single_edit_ok(self):
        out = modes.apply_exact_edits("const t = 'Old'", [{"find": "'Old'", "replace": "'New'"}])
        self.assertEqual(out, "const t = 'New'")

    def test_two_nonoverlapping_edits_order_independent(self):
        out = modes.apply_exact_edits("A B C", [{"find": "C", "replace": "Z"}, {"find": "A", "replace": "X"}])
        self.assertEqual(out, "X B Z")

    def test_missing_find_rejected(self):
        with self.assertRaises(modes.PatchError):
            modes.apply_exact_edits("abc", [{"find": "xyz", "replace": "q"}])

    def test_ambiguous_find_rejected(self):
        with self.assertRaises(modes.PatchError):
            modes.apply_exact_edits("abcabc", [{"find": "abc", "replace": "q"}])

    def test_overlapping_edits_rejected(self):
        with self.assertRaises(modes.PatchError):
            modes.apply_exact_edits("HELLO", [{"find": "HEL", "replace": "x"},
                                              {"find": "LLO", "replace": "y"}])

    def test_empty_find_rejected(self):
        with self.assertRaises(modes.PatchError):
            modes.apply_exact_edits("abc", [{"find": "", "replace": "q"}])

    def test_no_change_rejected(self):
        with self.assertRaises(modes.PatchError):
            modes.apply_exact_edits("abc", [{"find": "abc", "replace": "abc"}])


class _PatchFixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="forge_ws_")
        os.makedirs(os.path.join(self.tmp, "src"), exist_ok=True)
        self.target_abs = os.path.join(self.tmp, "src", "Widget.tsx")
        with open(self.target_abs, "w", encoding="utf-8") as f:
            f.write("export default function Widget(){ return <button>Old</button> }\n")
        self.ev = tempfile.mkdtemp(prefix="forge_ev_")
        self.cfg = AgentConfig(workspace=self.tmp, task_file=__file__,
                               limits=Limits(max_files_per_run=1, max_repair_attempts=0,
                                             max_output_tokens=500),
                               evidence_dir=self.ev)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)
        shutil.rmtree(self.ev, ignore_errors=True)


class TestPatchAgent(_PatchFixture):
    def test_applies_edits_single_call(self):
        a = modes.PatchAgent(self.cfg, target="src/Widget.tsx")
        a.client = _StubClient(text='{"summary":"x","edits":[{"find":"Old","replace":"New"}]}')
        ops, meta = a._request_ops("Rename label to New", "", "", "initial")
        self.assertEqual(len(ops), 1)
        self.assertIn("<button>New</button>", ops[0]["content"])
        self.assertEqual(meta["mode"], "patch")
        self.assertEqual(meta["edit_count"], 1)
        self.assertEqual(len(a.client.calls), 1)                       # no recovery
        self.assertEqual(a.client.calls[0][1]["fmt"], modes.PATCH_SCHEMA)  # schema-constrained

    def test_ambiguous_find_rejected_no_write(self):
        a = modes.PatchAgent(self.cfg, target="src/Widget.tsx")
        a.client = _StubClient(text='{"edits":[{"find":"e","replace":"E"}]}')  # 'e' appears many times
        with self.assertRaises(modes.PatchError):
            a._request_ops("x", "", "", "initial")

    def test_truncation_rejected(self):
        a = modes.PatchAgent(self.cfg, target="src/Widget.tsx")
        a.client = _StubClient(text='{"edits":[{"find":"Old","replace":"New"}]}', truncated=True)
        with self.assertRaises(RuntimeError):
            a._request_ops("x", "", "", "initial")

    def test_boilerplate_introduction_rejected(self):
        a = modes.PatchAgent(self.cfg, target="src/Widget.tsx")
        a.client = _StubClient(text='{"edits":[{"find":"Old","replace":"<svg><path d=\\"M0\\"/></svg>"}]}')
        with self.assertRaises(RuntimeError):
            a._request_ops("x", "", "", "initial")

    def test_missing_target_rejected(self):
        with self.assertRaises(SafetyError):
            modes.PatchAgent(self.cfg, target="src/DoesNotExist.tsx")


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


def _good_raw():
    return {
        "brand": "ACME", "eyebrow": "Local inference", "title": "Build locally",
        "lede": "A disciplined local engine.",
        "cta": {"label": "Start", "href": "https://example.com"},
        "secondary": {"label": "Docs", "href": "https://example.com/docs"},
        "meta": {"label": "Engine", "items": [{"k": "Model", "v": "Qwen 3.5 4B"},
                                              {"k": "Compute", "v": "CPU only"}]},
        "layout": "split-right", "display": "grotesk", "motion": "calm",
        "colors": {"surface": "#F3F1EB", "ink": "#141210", "accent": "#9A3412"},
        "scene": {"enabled": True, "geometry": "octahedron", "color": "#C2692E", "motion": "calm"},
    }


class TestContrast(unittest.TestCase):
    def test_black_white(self):
        self.assertAlmostEqual(modes.contrast("#000000", "#FFFFFF"), 21.0, places=1)

    def test_ivory_ink_is_aa(self):
        self.assertGreaterEqual(modes.contrast("#141210", "#F3F1EB"), 4.5)


class TestValidateSpec(unittest.TestCase):
    def test_completes_palette_aa(self):
        spec = modes.validate_and_complete_spec(_good_raw())
        p = spec["palette"]
        self.assertEqual(set(p), {"surface", "ink", "muted", "accent", "accentInk", "panel", "panelInk"})
        self.assertGreaterEqual(modes.contrast(p["ink"], p["surface"]), 4.5)
        self.assertGreaterEqual(modes.contrast(p["muted"], p["surface"]), 4.5)
        self.assertGreaterEqual(modes.contrast(p["accentInk"], p["accent"]), 4.5)
        self.assertGreaterEqual(modes.contrast(p["panelInk"], p["panel"]), 4.5)
        self.assertEqual(spec["layout"], "split-right")
        self.assertEqual(spec["scene"]["geometry"], "octahedron")

    def test_low_ink_surface_contrast_rejected(self):
        raw = _good_raw(); raw["colors"]["ink"] = "#CCCCCC"   # light grey on ivory -> fails AA
        with self.assertRaises(modes.ComposeError):
            modes.validate_and_complete_spec(raw)

    def test_bad_layout_rejected(self):
        raw = _good_raw(); raw["layout"] = "diagonal"
        with self.assertRaises(modes.ComposeError):
            modes.validate_and_complete_spec(raw)

    def test_bad_hex_rejected(self):
        raw = _good_raw(); raw["colors"]["surface"] = "ivory"
        with self.assertRaises(modes.ComposeError):
            modes.validate_and_complete_spec(raw)

    def test_javascript_href_rejected(self):
        raw = _good_raw(); raw["cta"]["href"] = "javascript:alert(1)"
        with self.assertRaises(modes.ComposeError):
            modes.validate_and_complete_spec(raw)

    def test_meta_items_count_enforced(self):
        raw = _good_raw(); raw["meta"]["items"] = [{"k": "a", "v": "b"}] * 9
        with self.assertRaises(modes.ComposeError):
            modes.validate_and_complete_spec(raw)

    def test_bad_geometry_rejected(self):
        raw = _good_raw(); raw["scene"]["geometry"] = "dodecahedron"
        with self.assertRaises(modes.ComposeError):
            modes.validate_and_complete_spec(raw)

    def test_ts_serialization_roundtrips(self):
        spec = modes.validate_and_complete_spec(_good_raw())
        ts = modes.hero_spec_ts(spec)
        self.assertIn("export const heroSpec: HeroSpec =", ts)
        import json as _j
        body = ts.split("=", 1)[1].strip().rstrip("\n")
        self.assertEqual(_j.loads(body)["brand"], "ACME")


if __name__ == "__main__":
    unittest.main(verbosity=2)
