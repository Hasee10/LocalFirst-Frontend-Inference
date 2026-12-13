"""V4 model-free tests: deterministic composition + candidates, preference records, retrieval (with and
without the optional MiniLM), manual-edit protection of the generated spec."""
from __future__ import annotations
import json, os, shutil, sys, tempfile, unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
from localforge import design_rules as dr, preferences as pref, retrieval, project  # noqa: E402
from fixtures_foundation import fixture_page  # noqa: E402


class TestComposition(unittest.TestCase):
    def test_structure_is_never_changed(self):
        page = fixture_page("swiss")
        out, _ = dr.compose(page)
        self.assertEqual([s["id"] for s in out["sections"]], [s["id"] for s in page["sections"]])
        self.assertEqual([s["type"] for s in out["sections"]], [s["type"] for s in page["sections"]])

    def test_directions_produce_different_structures(self):
        a, _ = dr.compose(fixture_page("swiss"))
        b, _ = dr.compose(fixture_page("cinematic"))
        va = [s["config"].get("variant") or s["config"].get("layout") for s in a["sections"]]
        vb = [s["config"].get("variant") or s["config"].get("layout") for s in b["sections"]]
        self.assertNotEqual(va, vb)

    def test_fullbleed_never_chosen_without_scene(self):
        p = fixture_page("cinematic"); p["sections"][0]["config"]["scene"]["enabled"] = False
        out, _ = dr.compose(p)
        self.assertNotEqual(out["sections"][0]["config"]["layout"], "fullbleed")

    def test_bento_needs_four_items(self):
        p = fixture_page("cinematic"); p["sections"][2]["config"]["items"] = p["sections"][2]["config"]["items"][:3]
        out, _ = dr.compose(p)
        self.assertNotEqual(out["sections"][2]["config"]["variant"], "bento")

    def test_no_adjacent_identical_dark_bands(self):
        out, _ = dr.compose(fixture_page("cinematic"))
        bgs = [s.get("background") or "surface" for s in out["sections"]]
        self.assertFalse(any(x == y and x != "surface" for x, y in zip(bgs, bgs[1:])))

    def test_direction_inferred_when_missing(self):
        p = fixture_page("swiss"); del p["tokens"]["direction"]
        _, d = dr.compose(p, "An architecture practice with blueprint precision")
        self.assertEqual(d["direction"], "architectural")

    def test_candidates_differ_in_structure_and_cost_nothing(self):
        cands = dr.candidates(fixture_page("swiss"), "", 3)
        self.assertEqual(len(cands), 3)
        self.assertEqual(len({c["direction"] for c in cands}), 3)
        sigs = {tuple(c["decisions"]["variants"].values()) for c in cands}
        self.assertEqual(len(sigs), 3)                        # layout/variants differ, not only colors
        for c in cands:                                       # same content in every candidate
            self.assertEqual([s["config"].get("title") for s in c["page"]["sections"]],
                             [s["config"].get("title") for s in fixture_page()["sections"]])

    def test_score_is_bounded_and_explained(self):
        s = dr.score(dr.compose(fixture_page())[0])
        self.assertTrue(0 <= s["score"] <= 100)
        self.assertTrue(all("check" in c and "ok" in c for c in s["checks"]))


class TestPreferences(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="forge_pref_"); self._o = project.PROJECTS_ROOT
        project.PROJECTS_ROOT = self.tmp; project.create("p1")

    def tearDown(self):
        project.PROJECTS_ROOT = self._o; shutil.rmtree(self.tmp, ignore_errors=True)

    def test_features_flat_and_jsonable(self):
        f = pref.features(dr.compose(fixture_page("luxe"))[0])
        self.assertEqual(f["direction"], "luxe")
        self.assertTrue(all(isinstance(v, (str, int, float, bool, type(None))) for v in f.values()))
        json.dumps(f)

    def test_records_are_append_only(self):
        pref.record("p1", {"event": "select", "candidate": 1})
        pref.record("p1", {"event": "reject", "candidate": 2, "reason": "too dark"})
        rows = pref.load("p1")
        self.assertEqual([r["event"] for r in rows], ["select", "reject"])

    def test_diff_count(self):
        self.assertEqual(pref.diff_count({"a": 1, "b": [1, 2]}, {"a": 2, "b": [1, 2, 3]}), 2)


class TestRetrieval(unittest.TestCase):
    def test_bm25_and_keyword_work_without_optional_deps(self):
        corpus = retrieval.load_corpus()
        for r in (retrieval.KeywordRetriever(corpus), retrieval.BM25Retriever(corpus)):
            hits = r.search("exploded view of a hardware device assembly", 5)
            self.assertEqual(len(hits), 5)
            self.assertIn("scene.assembly", [h for h, _ in hits])

    def test_missing_model_raises_and_bm25_remains_available(self):
        corpus = retrieval.load_corpus()
        with self.assertRaises(Exception):
            retrieval.MiniLMRetriever(corpus, model_dir=os.path.join(tempfile.gettempdir(), "no_such_model_dir"))
        self.assertIsInstance(retrieval.get("bm25", corpus), retrieval.BM25Retriever)

    def test_guidance_is_bounded(self):
        text, used = retrieval.guidance("luxury hotel by the sea", k=8, kind="bm25", max_chars=300)
        self.assertLessEqual(len(text), 300)
        self.assertTrue(used)


class TestManualEditGuard(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
        import importlib
        self.forge = importlib.import_module("forge")
        self.root = Path(tempfile.mkdtemp(prefix="forge_root_"))
        (self.root / "frontend" / "src" / "generated").mkdir(parents=True)
        self.tmp = tempfile.mkdtemp(prefix="forge_pg_"); self._o = project.PROJECTS_ROOT
        project.PROJECTS_ROOT = self.tmp

    def tearDown(self):
        project.PROJECTS_ROOT = self._o
        shutil.rmtree(self.tmp, ignore_errors=True); shutil.rmtree(self.root, ignore_errors=True)

    def test_hand_edit_blocks_overwrite_until_adopted_or_forced(self):
        gp = self.root / "frontend" / "src" / "generated" / "pageSpec.ts"
        gp.write_text("// GENERATED\nexport const pageSpec: PageSpec = {\"brand\": \"A\"}\n", encoding="utf-8")
        self.forge.stamp_generated(self.root)
        self.forge.guard_generated(self.root)                       # untouched -> allowed
        gp.write_text("// GENERATED\nexport const pageSpec: PageSpec = {\"brand\": \"HAND\"}\n", encoding="utf-8")
        with self.assertRaises(SystemExit):
            self.forge.guard_generated(self.root)                   # hand edit -> refuse
        self.forge.guard_generated(self.root, force=True)           # explicit discard allowed

    def test_seed_is_never_protected(self):
        gp = self.root / "frontend" / "src" / "generated" / "pageSpec.ts"
        gp.write_text("// Neutral seed (git-ignored).\n", encoding="utf-8")
        self.forge.guard_generated(self.root)


if __name__ == "__main__":
    unittest.main()


class TestRelativeDarkBands(unittest.TestCase):
    def test_cinematic_hero_on_dark_palette_stays_on_dark_surface(self):
        p = fixture_page("cinematic")
        p["tokens"]["palette"].update({"surface": "#0B0B0D", "ink": "#ECECEC"})
        out, _ = dr.compose(p)
        self.assertNotIn("background", out["sections"][0])      # not inverted to a light 'ink' band

    def test_cinematic_hero_on_light_palette_gets_dark_band(self):
        out, _ = dr.compose(fixture_page("cinematic"))
        self.assertEqual(out["sections"][0].get("background"), "ink")
