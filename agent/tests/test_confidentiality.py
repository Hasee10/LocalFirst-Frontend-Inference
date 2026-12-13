"""Release-critical confidentiality regression tests (the GitHub repo is PUBLIC).

Proves, against the REAL git index and ignore rules of this checkout, that private project artifacts
(briefs, specs, generated source of the active project, candidates, feedback, run logs, exports,
private evidence) cannot be tracked by accident, and that nothing private is currently tracked.
Pure git queries — no network, no inference. Skips cleanly when git or a checkout is unavailable."""
from __future__ import annotations
import os, shutil, subprocess, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from localforge import core  # noqa: E402

ROOT = core.LF_ROOT


def _git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True)


@unittest.skipUnless(shutil.which("git") and os.path.isdir(os.path.join(ROOT, ".git")), "no git checkout")
class TestConfidentialArtifactsIgnored(unittest.TestCase):
    # Paths an engineer could plausibly create while working on a client project.
    PRIVATE_EXAMPLES = [
        "projects/acme/BRIEF.md",
        "projects/acme/page.spec.json",
        "projects/acme/project.json",
        "projects/acme/candidates/1/page.spec.json",
        "projects/acme/feedback.jsonl",
        "projects/acme/shots/screenshot_1440.png",
        "projects/active.txt",
        "frontend/BRIEF_acme.md",
        "frontend/TASK_acme.md",
        "frontend/REFINE_acme.md",
        "frontend/notes.md",
        "frontend/src/generated/pageSpec.ts",
        "frontend/src/generated/candidates.ts",
        "evidence/agent_runs/20990101_000000/infer_001_plan.json",
        "evidence/private/client_shot.png",
        "evidence/perf/run.json",
        "evidence/vision/out.json",
        "exports/acme-site/src/App.tsx",
        ".env",
        "frontend/.env.local",
    ]

    def test_private_paths_are_ignored(self):
        not_ignored = []
        for p in self.PRIVATE_EXAMPLES:
            r = _git("check-ignore", "-q", "--no-index", p)
            if r.returncode != 0:
                not_ignored.append(p)
        self.assertEqual(not_ignored, [], f"private paths NOT ignored: {not_ignored}")

    def test_engine_foundations_are_not_ignored(self):
        # The opposite failure: engine source must stay versionable.
        for p in ["frontend/src/foundation/page.ts", "agent/localforge/core.py",
                  "examples/briefs/BRIEF_new_demo.md", "config/profiles.json",
                  "frontend/scripts/ensure-generated.mjs"]:
            self.assertNotEqual(_git("check-ignore", "-q", "--no-index", p).returncode, 0,
                                f"engine path unexpectedly ignored: {p}")

    def test_nothing_private_is_currently_tracked(self):
        tracked = _git("ls-files").stdout.splitlines()
        bad = [f for f in tracked if f.startswith("projects/")
               or f.startswith("frontend/src/generated/")
               or f.startswith("evidence/private/") or f.startswith("exports/")
               or (f.startswith("frontend/") and f.count("/") == 1 and f.endswith(".md"))
               or os.path.basename(f).startswith(".env")]
        self.assertEqual(bad, [], f"private artifacts are TRACKED: {bad}")


class TestProjectStorageIsPrivate(unittest.TestCase):
    def test_default_projects_root_is_ignored_location(self):
        from localforge import project
        if os.environ.get("LF_PROJECTS"):
            self.skipTest("LF_PROJECTS overridden")
        self.assertEqual(os.path.normcase(os.path.realpath(project.PROJECTS_ROOT)),
                         os.path.normcase(os.path.realpath(os.path.join(ROOT, "projects"))))


if __name__ == "__main__":
    unittest.main()
