"""Release gate: workstation setup logic (scripts/setup.py) — model-free, network-free, temp dirs only."""
from __future__ import annotations
import hashlib, importlib.util, json, os, shutil, sys, tempfile, unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = Path(HERE).parent.parent
spec = importlib.util.spec_from_file_location("lf_setup", ROOT / "scripts" / "setup.py")
setup = importlib.util.module_from_spec(spec); spec.loader.exec_module(setup)


def make_store(base: Path, tag="qwen3.5:4b-q4_K_M", payloads=(b"config", b"weights-1", b"weights-2")) -> Path:
    name, _, ver = tag.partition(":")
    (base / "blobs").mkdir(parents=True)
    digests = []
    for data in payloads:
        h = hashlib.sha256(data).hexdigest()
        (base / "blobs" / f"sha256-{h}").write_bytes(data)
        digests.append(f"sha256:{h}")
    man = {"config": {"digest": digests[0]}, "layers": [{"digest": d} for d in digests[1:]]}
    p = base / "manifests" / "registry.ollama.ai" / "library" / name / ver
    p.parent.mkdir(parents=True)
    p.write_text(json.dumps(man))
    return base


class TestModelCopy(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="lf_setup_"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_copy_verifies_and_is_idempotent(self):
        src = make_store(self.tmp / "src"); dst = self.tmp / "dst"
        self.assertFalse(setup.model_present(dst, "qwen3.5:4b-q4_K_M"))
        msg = setup.copy_model(src, dst, "qwen3.5:4b-q4_K_M")
        self.assertIn("3 blobs", msg)
        self.assertTrue(setup.model_present(dst, "qwen3.5:4b-q4_K_M"))
        before = {p.name: p.stat().st_mtime for p in (dst / "blobs").iterdir()}
        setup.copy_model(src, dst, "qwen3.5:4b-q4_K_M")                 # re-run: verified blobs not rewritten
        self.assertEqual(before, {p.name: p.stat().st_mtime for p in (dst / "blobs").iterdir()})

    def test_corrupt_source_blob_is_rejected_and_not_left_behind(self):
        src = make_store(self.tmp / "src"); dst = self.tmp / "dst"
        victim = sorted((src / "blobs").iterdir())[1]
        victim.write_bytes(b"tampered")
        with self.assertRaises(RuntimeError):
            setup.copy_model(src, dst, "qwen3.5:4b-q4_K_M")
        self.assertFalse((dst / "blobs" / victim.name).exists())
        self.assertFalse(setup.model_present(dst, "qwen3.5:4b-q4_K_M"))  # no manifest => model not "installed"

    def test_missing_tag_is_a_clear_error(self):
        src = make_store(self.tmp / "src")
        with self.assertRaises(RuntimeError) as cm:
            setup.copy_model(src, self.tmp / "dst", "other:7b")
        self.assertIn("not found", str(cm.exception))

    def test_copy_never_writes_outside_destination(self):
        src = make_store(self.tmp / "src"); dst = self.tmp / "dst"
        snapshot = sorted(str(p) for p in src.rglob("*"))
        setup.copy_model(src, dst, "qwen3.5:4b-q4_K_M")
        self.assertEqual(snapshot, sorted(str(p) for p in src.rglob("*")))   # source only read


class TestRuntimeConfig(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="lf_root_"))
        (self.root / "config").mkdir()
        self.exe = self.root / "fake-ollama.exe"; self.exe.write_text("x")
        setup.RESULTS.clear()

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def args(self, **kw):
        base = dict(ollama_bin=None, copy_runtime_from=None, check=False)
        base.update(kw)
        return type("A", (), base)

    def test_external_binary_recorded_in_local_config_only(self):
        (self.root / "config" / "local.json").write_text(json.dumps({"profile": "lite"}))
        got = setup.ensure_runtime(self.root, self.args(ollama_bin=str(self.exe)))
        self.assertEqual(got, self.exe.resolve())
        cfg = json.loads((self.root / "config" / "local.json").read_text())
        self.assertEqual(cfg["ollama_bin"], str(self.exe.resolve()))
        self.assertEqual(cfg["profile"], "lite")                       # other keys preserved

    def test_check_mode_changes_nothing(self):
        setup.ensure_runtime(self.root, self.args(ollama_bin=str(self.exe), check=True))
        self.assertFalse((self.root / "config" / "local.json").exists())

    def test_missing_runtime_fails_with_instructions(self):
        old = shutil.which
        try:
            setup.shutil.which = lambda *_a, **_k: None
            self.assertIsNone(setup.ensure_runtime(self.root, self.args()))
        finally:
            setup.shutil.which = old
        self.assertIn("--ollama-bin", setup.RESULTS[-1][2])


class TestStopScriptIsPidScoped(unittest.TestCase):
    def test_stop_uses_recorded_pid_and_port(self):
        s = (ROOT / "scripts" / "stop-runtime.ps1").read_text(encoding="utf-8")
        self.assertIn("server.pid", s)
        self.assertIn("-LocalPort 11435", s)            # only a process listening on OUR port is stopped
        self.assertIn("$listeners -contains $p", s)


if __name__ == "__main__":
    unittest.main()
