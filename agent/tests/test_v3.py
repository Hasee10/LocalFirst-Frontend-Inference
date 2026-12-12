"""V3 slice-1 infrastructure tests: portable roots, Project model, inference budget, and the
MaxRepairs=0 -> no-corrective guarantee. Pure logic — no network, no inference."""
from __future__ import annotations
import os, sys, tempfile, shutil, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from localforge import core, project, modes  # noqa: E402
from localforge.core import AgentConfig, Limits, BudgetError  # noqa: E402


class TestPortableRoots(unittest.TestCase):
    def test_lf_root_is_a_real_dir(self):
        self.assertTrue(os.path.isdir(core.LF_ROOT))

    def test_forbidden_prefixes_derive_from_root(self):
        agent_prefix = os.path.normcase(os.path.join(core.LF_ROOT, "agent"))
        self.assertIn(agent_prefix, core.FORBIDDEN_WORKSPACE_PREFIXES)


class TestProjectModel(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="forge_projroot_")
        self._orig = project.PROJECTS_ROOT
        project.PROJECTS_ROOT = self.tmp

    def tearDown(self):
        project.PROJECTS_ROOT = self._orig
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_create_list_active_spec_roundtrip(self):
        project.create("acme-site", brief="an acme brief")
        self.assertTrue(project.exists("acme-site"))
        self.assertIn("acme-site", project.list_projects())
        project.save_spec("acme-site", {"sections": [{"id": "hero"}]})
        self.assertEqual(project.load_spec("acme-site")["sections"][0]["id"], "hero")
        project.set_active("acme-site")
        self.assertEqual(project.active(), "acme-site")

    def test_create_refuses_overwrite(self):
        project.create("dup")
        with self.assertRaises(project.ProjectError):
            project.create("dup")                       # no force -> refuse
        project.create("dup", force=True)               # force -> ok

    def test_invalid_name_rejected(self):
        for bad in ("A", "x", "../evil", "a b", "", "x" * 60):
            with self.assertRaises(project.ProjectError):
                project.create(bad)

    def test_history_append(self):
        project.create("hist")
        project.add_history("hist", {"event": "generate", "tokens": 300})
        self.assertEqual(project.load_meta("hist")["history"][-1]["event"], "generate")


class _Stub:
    def __init__(self, text):
        self.text, self.calls = text, []

    def generate(self, prompt, **kw):
        self.calls.append(kw)
        return {"text": self.text, "error": None,
                "timing": {"truncated": False, "done_reason": "stop", "num_predict": kw.get("num_predict")}}


BAD_SPEC = '{"brand":"X","eyebrow":"e","title":"t","lede":"l","cta":{"label":"c","href":"https://x.io"},' \
           '"meta":{"label":"m","items":[{"k":"a","v":"b"},{"k":"c","v":"d"}]},"layout":"diagonal",' \
           '"display":"grotesk","motion":"calm","colors":{"surface":"#F3F1EB","ink":"#141210",' \
           '"accent":"#9A3412"},"scene":{"geometry":"octahedron"}}'   # layout 'diagonal' is invalid


class TestComposeCorrectiveGating(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="forge_ws_")
        os.makedirs(os.path.join(self.tmp, "src", "generated"), exist_ok=True)
        self.ev = tempfile.mkdtemp(prefix="forge_ev_")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)
        shutil.rmtree(self.ev, ignore_errors=True)

    def _agent(self, allow_corrective):
        cfg = AgentConfig(workspace=self.tmp, task_file=__file__,
                          limits=Limits(allow_corrective=allow_corrective, max_total_inference_calls=0),
                          evidence_dir=self.ev)
        a = modes.ComposeAgent(cfg)
        a.client = _Stub(BAD_SPEC)
        return a

    def test_no_corrective_when_disabled(self):
        a = self._agent(allow_corrective=False)
        with self.assertRaises(modes.ComposeError):
            a._request_ops("brief", "", "", "initial")
        self.assertEqual(len(a.client.calls), 1)       # exactly one call, no retry

    def test_one_corrective_when_enabled(self):
        a = self._agent(allow_corrective=True)
        with self.assertRaises(modes.ComposeError):
            a._request_ops("brief", "", "", "initial")
        self.assertEqual(len(a.client.calls), 2)       # initial + one corrective retry


class TestInferenceBudget(unittest.TestCase):
    def test_client_enforces_call_cap(self):
        from localforge.client import OllamaClient
        ev = tempfile.mkdtemp(prefix="forge_ev_")
        try:
            c = OllamaClient("http://127.0.0.1:11435", "m", ev, max_calls=1)
            c._post = lambda path, body: {"response": "{}", "eval_count": 1, "done_reason": "stop"}
            c.generate("hi", fmt=None, tag="t1")        # call 1 ok
            with self.assertRaises(BudgetError):
                c.generate("hi", fmt=None, tag="t2")    # call 2 exceeds cap
        finally:
            shutil.rmtree(ev, ignore_errors=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
