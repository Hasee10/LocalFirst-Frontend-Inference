"""V3 multi-section composer tests: plan + per-section validation, deterministic refine, assembly.
Pure logic — no inference, no network."""
from __future__ import annotations
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from localforge import compose_page as cp  # noqa: E402
from localforge.modes import ComposeError  # noqa: E402

CTX = {"primary_href": "https://example.com", "accent": "#9A3412"}


def good_plan():
    return {
        "brand": "ACME", "tagline": "Local-first everything.", "primary_href": "https://acme.dev",
        "nav_cta": "Start", "tokens": {"surface": "#F3F1EB", "ink": "#141210", "accent": "#9A3412",
                                       "display": "grotesk", "density": "comfortable"},
        "sections": [
            {"id": "hero", "type": "hero", "intent": "intro", "nav": "Home"},
            {"id": "feat", "type": "feature-grid", "intent": "features", "nav": "Features"},
            {"id": "go", "type": "cta", "intent": "signup"},
        ],
    }


class TestPlan(unittest.TestCase):
    def test_good_plan_completes(self):
        p = cp.validate_and_complete_plan(good_plan())
        self.assertEqual(set(p["palette"]), {"surface", "ink", "muted", "accent", "accentInk", "panel", "panelInk"})
        self.assertEqual(p["sections"][0]["type"], "hero")
        self.assertEqual(len(p["sections"]), 3)

    def test_hero_moved_first(self):
        raw = good_plan()
        raw["sections"] = [raw["sections"][1], raw["sections"][0], raw["sections"][2]]
        p = cp.validate_and_complete_plan(raw)
        self.assertEqual(p["sections"][0]["type"], "hero")

    def test_missing_hero_rejected(self):
        raw = good_plan(); raw["sections"][0]["type"] = "editorial"
        with self.assertRaises(ComposeError):
            cp.validate_and_complete_plan(raw)

    def test_too_few_sections_rejected(self):
        raw = good_plan(); raw["sections"] = raw["sections"][:2]
        with self.assertRaises(ComposeError):
            cp.validate_and_complete_plan(raw)

    def test_bad_token_hex_rejected(self):
        raw = good_plan(); raw["tokens"]["accent"] = "red"
        with self.assertRaises(ComposeError):
            cp.validate_and_complete_plan(raw)

    def test_low_contrast_rejected(self):
        raw = good_plan(); raw["tokens"]["ink"] = "#EEEEEE"
        with self.assertRaises(ComposeError):
            cp.validate_and_complete_plan(raw)


class TestSections(unittest.TestCase):
    def test_hero(self):
        cfg = cp.validate_section("hero", {"title": "Hi", "lede": "Lede.", "ctaLabel": "Go",
                                           "layout": "split-right", "sceneKind": "orbital"}, CTX)
        self.assertEqual(cfg["cta"]["href"], CTX["primary_href"])
        self.assertTrue(cfg["scene"]["enabled"])
        self.assertEqual(cfg["scene"]["kind"], "orbital")
        self.assertEqual(cfg["scene"]["color"], CTX["accent"])

    def test_feature_grid_requires_items(self):
        with self.assertRaises(ComposeError):
            cp.validate_section("feature-grid", {"title": "T", "items": [{"title": "a", "body": "b"}]}, CTX)
        cfg = cp.validate_section("feature-grid", {"title": "T", "columns": 3,
            "items": [{"title": "a", "body": "b"}, {"title": "c", "body": "d"}, {"title": "e", "body": "f"}]}, CTX)
        self.assertEqual(len(cfg["items"]), 3)

    def test_editorial(self):
        cfg = cp.validate_section("editorial", {"title": "T", "body": ["one", "two"], "pullquote": "q"}, CTX)
        self.assertEqual(len(cfg["body"]), 2)
        self.assertEqual(cfg["pullquote"], "q")

    def test_metrics_and_cta_and_scene(self):
        m = cp.validate_section("metrics", {"columns": 3, "items": [{"value": "1", "label": "a"},
            {"value": "2", "label": "b"}, {"value": "3", "label": "c"}]}, CTX)
        self.assertEqual(len(m["items"]), 3)
        c = cp.validate_section("cta", {"title": "T", "ctaLabel": "Go"}, CTX)
        self.assertEqual(c["cta"]["href"], CTX["primary_href"])
        s = cp.validate_section("scene", {"caption": "A 3D moment.", "sceneKind": "orbital"}, CTX)
        self.assertTrue(s["scene"]["enabled"])


class TestDeterministicRefine(unittest.TestCase):
    def _spec(self):
        p = cp.validate_and_complete_plan(good_plan())
        return cp.assemble_page(p, [{"id": s["id"], "type": s["type"], "nav": s.get("nav", ""),
                                     "config": {}} for s in p["sections"]])

    def test_recolor_accent(self):
        spec = self._spec()
        out = cp.try_deterministic_refine(spec, "change the accent to #0A7D5A please")
        self.assertIsNotNone(out)
        page, summary = out
        self.assertEqual(page["tokens"]["palette"]["accent"], "#0A7D5A")
        self.assertIn("accent", summary)

    def test_density(self):
        spec = self._spec()
        out = cp.try_deterministic_refine(spec, "make it spacious")
        self.assertEqual(out[0]["tokens"]["density"], "spacious")

    def test_non_deterministic_returns_none(self):
        spec = self._spec()
        self.assertIsNone(cp.try_deterministic_refine(spec, "rewrite the hero headline to be punchier"))


class TestAssemble(unittest.TestCase):
    def test_assemble_and_serialize(self):
        p = cp.validate_and_complete_plan(good_plan())
        sections = [{"id": s["id"], "type": s["type"], "nav": s.get("nav", ""),
                     "config": {"title": "x"}} for s in p["sections"]]
        page = cp.assemble_page(p, sections)
        self.assertEqual(page["brand"], "ACME")
        self.assertEqual(len(page["sections"]), 3)
        self.assertEqual(page["sections"][-1]["type"], "cta")
        self.assertEqual(page["sections"][-1]["background"], "ink")
        ts = cp.page_spec_ts(page)
        self.assertIn("export const pageSpec: PageSpec =", ts)
        import json as _j
        self.assertEqual(_j.loads(ts.split("=", 1)[1].strip())["brand"], "ACME")


if __name__ == "__main__":
    unittest.main(verbosity=2)
