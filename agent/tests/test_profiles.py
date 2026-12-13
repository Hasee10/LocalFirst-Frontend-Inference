"""Phase A: model-profile resolution, selection, recommendation, and profile-driven config.
Pure logic — no network, no inference, never touches the real config/local.json."""
from __future__ import annotations
import json, os, sys, tempfile, shutil, unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from localforge import profiles, doctor  # noqa: E402


class _TmpLocal(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="forge_prof_")
        self._orig = profiles.LOCAL_PATH
        profiles.LOCAL_PATH = os.path.join(self.tmp, "local.json")
        self._env = {k: os.environ.pop(k) for k in ("LF_PROFILE", "LF_MODEL", "LF_NUM_CTX") if k in os.environ}

    def tearDown(self):
        profiles.LOCAL_PATH = self._orig
        os.environ.update(self._env)
        for k in ("LF_PROFILE", "LF_MODEL", "LF_NUM_CTX"):
            if k not in self._env:
                os.environ.pop(k, None)
        shutil.rmtree(self.tmp, ignore_errors=True)


class TestResolve(_TmpLocal):
    def test_default_is_lite_with_validated_model(self):
        p = profiles.resolve()
        self.assertEqual(p["name"], "lite")
        self.assertEqual(p["num_ctx"], 4096)
        self.assertTrue(p["model"])

    def test_all_profiles_share_required_keys(self):
        allp = profiles.load_all()["profiles"]
        keys = {"num_ctx", "plan_max_tokens", "section_max_tokens", "refine_max_tokens",
                "patch_max_tokens", "create_max_tokens", "page_call_budget", "refine_call_budget"}
        for name, p in allp.items():
            self.assertTrue(keys <= set(p), f"{name} missing {keys - set(p)}")

    def test_unconfigured_standard_refuses_instead_of_guessing(self):
        with self.assertRaises(profiles.ProfileError):
            profiles.resolve("standard")

    def test_env_overrides_local(self):
        profiles.select("lite", num_ctx=2048)
        self.assertEqual(profiles.resolve()["num_ctx"], 2048)
        os.environ["LF_NUM_CTX"] = "3072"
        self.assertEqual(profiles.resolve()["num_ctx"], 3072)

    def test_explicit_model_beats_env(self):
        os.environ["LF_MODEL"] = "env-model"
        self.assertEqual(profiles.resolve("lite", "arg-model")["model"], "arg-model")
        self.assertEqual(profiles.resolve("lite")["model"], "env-model")

    def test_select_persists_model_for_profile(self):
        profiles.select("standard", model="my-9b:q4")
        with open(profiles.LOCAL_PATH, encoding="utf-8") as f:
            self.assertEqual(json.load(f)["models"]["standard"], "my-9b:q4")
        p = profiles.resolve()
        self.assertEqual((p["name"], p["model"]), ("standard", "my-9b:q4"))

    def test_unknown_profile_rejected(self):
        with self.assertRaises(profiles.ProfileError):
            profiles.resolve("ultra")


class TestRecommend(unittest.TestCase):
    def setUp(self):
        self.allp = profiles.load_all()

    def hw(self, ram, gpus=()):
        return {"ram_total_gb": ram, "gpus": list(gpus)}

    def test_cpu_laptop_gets_lite(self):
        r = doctor.recommend(self.hw(15.8, [{"name": "Intel UHD 620", "vram_gb": 1.0, "dedicated": False}]),
                             ["qwen3.5:4b-q4_K_M"], self.allp)
        self.assertEqual(r["profile"], "lite")
        self.assertEqual(r["note"], "")

    def test_big_ram_gets_standard_with_config_note(self):
        r = doctor.recommend(self.hw(64), [], self.allp)
        self.assertEqual(r["profile"], "standard")
        self.assertIn("configure a model", r["note"])

    def test_gpu_workstation_gets_pro(self):
        r = doctor.recommend(self.hw(32, [{"name": "RTX", "vram_gb": 16, "dedicated": True}]), [], self.allp)
        self.assertEqual(r["profile"], "pro")

    def test_virtual_adapter_is_not_inference_gpu(self):
        r = doctor.recommend(self.hw(16, [{"name": "Parsec Virtual Display Adapter", "vram_gb": 24,
                                          "dedicated": False}]), [], self.allp)
        self.assertEqual(r["profile"], "lite")

    def test_probe_png_is_valid(self):
        import base64
        self.assertTrue(base64.b64decode(doctor._png_red()).startswith(b"\x89PNG"))


class TestProfileDrivenConfig(_TmpLocal):
    def test_build_cfg_uses_profile_caps(self):
        sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
        import importlib
        forge = importlib.import_module("forge")
        root = Path(os.path.dirname(os.path.dirname(HERE)))
        cfg = forge.build_cfg(root, "x.md", max_output_tokens=None, max_repairs=0, kind="page",
                              budget_override=24, browser=False)
        lite = profiles.resolve("lite")
        self.assertEqual(cfg.limits.max_output_tokens, lite["section_max_tokens"])
        self.assertEqual(cfg.limits.max_total_inference_calls, lite["page_call_budget"])
        self.assertEqual(cfg.profile["name"], "lite")
        cfg2 = forge.build_cfg(root, "x.md", max_output_tokens=123, max_repairs=0, kind="patch", browser=False)
        self.assertEqual(cfg2.limits.max_output_tokens, 123)     # explicit CLI value wins


if __name__ == "__main__":
    unittest.main()
