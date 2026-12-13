"""LocalForge recovery + safety regression suite (M10.4).

Tests the ACTUAL current implementation: non-destructive WorkspaceSnapshot recovery and the
application-level file-operation safety boundary. Pure stdlib unittest; uses temp workspaces.

Run:  py -3.10 agent\\tests\\test_safety.py
"""
import os, sys, tempfile, shutil, subprocess, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
AGENT_DIR = os.path.dirname(HERE)
sys.path.insert(0, AGENT_DIR)

from localforge.core import (resolve_in_workspace, SafetyError, validate_fileops, Limits,
                             AgentConfig, LF_ROOT, ERP_ROOT)
from localforge.agent import WorkspaceSnapshot
from localforge import agent as agent_mod


def mkfile(p, content):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(content)


class PathBoundary(unittest.TestCase):
    def setUp(self):
        self.ws = tempfile.mkdtemp(prefix="lf_ws_")
    def tearDown(self):
        shutil.rmtree(self.ws, ignore_errors=True)

    def test_relative_ok(self):
        t = resolve_in_workspace(self.ws, "src/App.tsx")
        self.assertTrue(os.path.normcase(t).startswith(os.path.normcase(self.ws)))

    def test_traversal_blocked(self):
        for p in ("../x", "../../etc/passwd", "a/../../b", "src/../../x"):
            with self.assertRaises(SafetyError, msg=p):
                resolve_in_workspace(self.ws, p)

    def test_drive_absolute_blocked(self):
        for p in ("C:/Windows/x", r"C:\Windows\x", "D:/Local_Frontend_Inference/x"):
            with self.assertRaises(SafetyError, msg=p):
                resolve_in_workspace(self.ws, p)

    def test_leading_slash_is_contained_not_escape(self):
        # A POSIX-absolute-looking path is neutralized to a workspace-relative path: it stays INSIDE
        # the workspace (contained), which is the real security property (no escape).
        t = resolve_in_workspace(self.ws, "/etc/passwd")
        self.assertTrue(os.path.normcase(t).startswith(os.path.normcase(self.ws) + os.sep))

    def test_protected_components_blocked(self):
        for p in (".git/config", "node_modules/evil.js", "a/.git/x", "package-lock.json"):
            with self.assertRaises(SafetyError, msg=p):
                resolve_in_workspace(self.ws, p)

    def test_junction_escape_blocked(self):
        # Create a junction inside ws pointing outside, then try to resolve a path through it.
        outside = tempfile.mkdtemp(prefix="lf_out_")
        link = os.path.join(self.ws, "linkdir")
        r = subprocess.run(["cmd", "/c", "mklink", "/J", link, outside],
                           capture_output=True, text=True)
        try:
            if r.returncode != 0 or not os.path.exists(link):
                self.skipTest("could not create junction (privilege?) — skipping")
            with self.assertRaises(SafetyError):
                resolve_in_workspace(self.ws, "linkdir/evil.txt")
        finally:
            # remove junction without touching target contents
            subprocess.run(["cmd", "/c", "rmdir", link], capture_output=True, text=True)
            shutil.rmtree(outside, ignore_errors=True)


class ForbiddenWorkspace(unittest.TestCase):
    def _cfg(self, ws):
        return AgentConfig(workspace=ws, task_file="x")

    def test_agent_and_scripts_and_models_rejected(self):
        for sub in ("agent", "scripts", "runtime", "models", "benchmark"):
            ws = os.path.join(LF_ROOT, sub)
            if not os.path.isdir(ws):
                continue
            with self.assertRaises(SafetyError, msg=sub):
                self._cfg(ws).canonical_workspace()

    def test_erp_rejected(self):
        if os.path.isdir(ERP_ROOT):
            with self.assertRaises(SafetyError):
                self._cfg(ERP_ROOT).canonical_workspace()
        else:
            self.skipTest("ERP root not present")


class FileOpsSchema(unittest.TestCase):
    def test_rejects_bad_ops(self):
        lim = Limits()
        with self.assertRaises(SafetyError):
            validate_fileops({"operations": []}, lim)                       # empty
        with self.assertRaises(SafetyError):
            validate_fileops({"operations": [{"op": "delete", "path": "a"}]}, lim)  # non-write
        with self.assertRaises(SafetyError):
            validate_fileops({"operations": [{"op": "write", "path": "a", "content": "x" * 300000}]}, lim)  # too big
        with self.assertRaises(SafetyError):
            validate_fileops({"operations": [{"op": "write", "path": "a"}]}, lim)  # missing content
        # NOTE: path traversal ("../a") is enforced at apply time by resolve_in_workspace
        # (see PathBoundary.test_traversal_blocked), not by validate_fileops.
    def test_accepts_good_ops(self):
        clean = validate_fileops({"summary": "s",
            "operations": [{"op": "write", "path": "src/A.tsx", "content": "ok"}]}, Limits())
        self.assertEqual(clean[0]["path"], "src/A.tsx")


class SnapshotRecovery(unittest.TestCase):
    def setUp(self):
        self.ws = tempfile.mkdtemp(prefix="lf_ws_")
        self.snapdir = tempfile.mkdtemp(prefix="lf_snap_")
    def tearDown(self):
        shutil.rmtree(self.ws, ignore_errors=True)
        shutil.rmtree(self.snapdir, ignore_errors=True)

    def test_restore_reverts_task_changes_and_preserves_unrelated(self):
        mkfile(os.path.join(self.ws, "src", "A.tsx"), "ORIGINAL_A")
        mkfile(os.path.join(self.ws, "unrelated.txt"), "KEEP_ME")        # pre-existing unrelated file
        snap = WorkspaceSnapshot(self.ws, self.snapdir)
        snap.snapshot()
        # simulate a failed task: the agent modifies A and creates B (both tracked, as apply_ops does)
        snap.track("src/A.tsx"); mkfile(os.path.join(self.ws, "src", "A.tsx"), "MODIFIED_A")
        snap.track("src/B.tsx"); mkfile(os.path.join(self.ws, "src", "B.tsx"), "NEW_B")
        snap.restore()
        with open(os.path.join(self.ws, "src", "A.tsx")) as f:
            self.assertEqual(f.read(), "ORIGINAL_A")                                        # reverted
        self.assertFalse(os.path.exists(os.path.join(self.ws, "src", "B.tsx")))             # created->removed
        with open(os.path.join(self.ws, "unrelated.txt")) as f:
            self.assertEqual(f.read(), "KEEP_ME")                                           # preserved

    def test_restore_does_not_touch_outside_workspace(self):
        outside = tempfile.mkdtemp(prefix="lf_out_")
        sentinel = os.path.join(outside, "sentinel.txt")
        mkfile(sentinel, "OUTSIDE")
        try:
            mkfile(os.path.join(self.ws, "src", "A.tsx"), "A")
            snap = WorkspaceSnapshot(self.ws, self.snapdir)
            snap.snapshot()
            snap.track("src/A.tsx"); mkfile(os.path.join(self.ws, "src", "A.tsx"), "A2")
            snap.restore()
            self.assertTrue(os.path.exists(sentinel))
            with open(sentinel) as f:
                self.assertEqual(f.read(), "OUTSIDE")
        finally:
            shutil.rmtree(outside, ignore_errors=True)


class ConcurrentHumanWorkPreserved(unittest.TestCase):
    """Regression (2026-12-13): a failed run's rollback deleted a file an engineer created mid-run.
    Restore must touch ONLY what the run wrote."""
    def setUp(self):
        self.ws = tempfile.mkdtemp(prefix="lf_ws_"); self.snapdir = tempfile.mkdtemp(prefix="lf_snap_")

    def tearDown(self):
        shutil.rmtree(self.ws, ignore_errors=True); shutil.rmtree(self.snapdir, ignore_errors=True)

    def test_human_files_created_or_edited_during_run_survive_rollback(self):
        mkfile(os.path.join(self.ws, "src", "generated", "pageSpec.ts"), "ACCEPTED")
        mkfile(os.path.join(self.ws, "src", "Mine.tsx"), "HUMAN_V1")
        snap = WorkspaceSnapshot(self.ws, self.snapdir); snap.snapshot()
        snap.track("src/generated/pageSpec.ts")
        mkfile(os.path.join(self.ws, "src", "generated", "pageSpec.ts"), "AGENT_FAILED_OUTPUT")
        mkfile(os.path.join(self.ws, "tests", "perf.mjs"), "HUMAN_NEW_FILE")   # engineer, mid-run
        mkfile(os.path.join(self.ws, "src", "Mine.tsx"), "HUMAN_V2")            # engineer, mid-run
        snap.restore()
        with open(os.path.join(self.ws, "src", "generated", "pageSpec.ts")) as f:
            self.assertEqual(f.read(), "ACCEPTED")
        with open(os.path.join(self.ws, "tests", "perf.mjs")) as f:
            self.assertEqual(f.read(), "HUMAN_NEW_FILE")
        with open(os.path.join(self.ws, "src", "Mine.tsx")) as f:
            self.assertEqual(f.read(), "HUMAN_V2")


class NoDestructiveGit(unittest.TestCase):
    def test_agent_source_has_no_destructive_git(self):
        with open(agent_mod.__file__, encoding="utf-8") as f:
            src = f.read().lower()
        for banned in ("reset --hard", "git clean", "push --force", "--force", "checkout -b", "GitCheckpoint".lower()):
            self.assertNotIn(banned, src, f"agent must not reference '{banned}'")


class WriteAllowlistAndProtections(unittest.TestCase):
    def setUp(self):
        self.ws = tempfile.mkdtemp(prefix="lf_ws_")
    def tearDown(self):
        shutil.rmtree(self.ws, ignore_errors=True)

    def test_write_allowlist_allows_src(self):
        self.assertTrue(resolve_in_workspace(self.ws, "src/Hero.tsx", allowed_subdirs=("src",)))
        self.assertTrue(resolve_in_workspace(self.ws, "src/components/Btn.tsx", allowed_subdirs=("src",)))

    def test_write_allowlist_blocks_outside_src(self):
        for p in ("config.ts", "Hero.tsx", "public/favicon.svg", "docs/readme.md"):
            with self.assertRaises(SafetyError, msg=p):
                resolve_in_workspace(self.ws, p, allowed_subdirs=("src",))

    def test_protected_manifests_configs_env_decls(self):
        for p in ("package.json", "package-lock.json", "tsconfig.json", "vite.config.ts",
                  "tailwind.config.js", "postcss.config.js", "src/app.config.ts",
                  "src/types.d.ts", ".env", "src/.env.local", "index.html"):
            with self.assertRaises(SafetyError, msg=p):
                resolve_in_workspace(self.ws, p)

    def test_case_insensitive_protected(self):
        for p in ("Package.json", "NODE_MODULES/x.js", "src/.GIT/x", "Tests/x.ts", "Vite.Config.TS"):
            with self.assertRaises(SafetyError, msg=p):
                resolve_in_workspace(self.ws, p)

    def test_tests_and_scripts_dirs_protected(self):
        for p in ("tests/verify.mjs", "scripts/run.ps1", ".github/workflows/ci.yml"):
            with self.assertRaises(SafetyError, msg=p):
                resolve_in_workspace(self.ws, p)


if __name__ == "__main__":
    unittest.main(verbosity=2)
