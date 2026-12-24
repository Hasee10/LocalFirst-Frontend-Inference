"""MONOLITH-fix regression suite (V4 planning): mandatory structure vs creative decisions.

Model-free: deterministic requirement extraction, schema construction, reconciliation, and full
ComposePageAgent runs against a FAKE inference client that counts calls — proving which defects are
recovered with ZERO extra inference, which fail fast BEFORE any inference, and that a failed plan
never mutates the project. Includes a replay of the real failed MONOLITH plan (2026-12-13)."""
from __future__ import annotations
import json, os, shutil, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from localforge import compose_page as cp, requirements as rq, project  # noqa: E402
from localforge.core import AgentConfig, Limits  # noqa: E402
from localforge.modes import ComposeError  # noqa: E402

MONOLITH_BRIEF = """Brand: MONOLITH
Industry: Digital architecture and creative engineering.
Audience: Enterprise technology companies.

Create a distinctive premium studio website.

Art direction:
- Swiss editorial design.
- Oversized architectural typography.

Create six coherent sections:
1. Cinematic hero with interactive orbital 3D.
2. Editorial studio introduction.
3. Engineering capabilities.
4. Selected conceptual project showcases.
5. Three-stage design process.
6. Final conversion section.

Include navigation and footer.

Primary CTA: Explore prototype source
URL: https://github.com/Hasee10/LocalFirst-Frontend-Inference
"""

# Verbatim response_text of evidence/agent_runs/20261213_131750/infer_001_plan.json (the failed run).
MONOLITH_RAW_PLAN = {
    "brand": "MONOLITH",
    "tagline": "Architecting the invisible infrastructure of digital reality.",
    "primary_href": "https://github.com/Hasee10/LocalFirst-Frontend-Inference",
    "tokens": {"surface": "#F2F0E9", "ink": "#0A0A08", "accent": "#C4B5A6", "display": "mono", "density": "compact"},
    "sections": [
        {"id": "hero", "type": "scene", "intent": "An immersive WebGL orbital sculpture floats in negative space, rotating slowly to reveal the brand name in massive, asymmetric Swiss typography."},
        {"id": "intro", "type": "editorial", "intent": "A stark typographic manifesto defining Monolith as the intersection of structural engineering and digital creativity for enterprise scale."},
        {"id": "capabilities", "type": "feature-grid", "intent": "Four dense, high-contrast cards visualizing Digital Experience Design, WebGL Engineering, Enterprise Frontend, and Design Systems with technical schematic icons."},
        {"id": "showcase", "type": "showcase", "intent": "A horizontal scroll of three project thumbnails where the architecture itself acts as the frame for the work, emphasizing structural integrity over decoration."},
        {"id": "process", "type": "feature-grid", "intent": "Three vertical timeline steps illustrating the rigorous workflow from discovery to deployment, using line-art diagrams instead of photos."},
        {"id": "cta", "type": "cta", "intent": "A massive button labeled 'Explore prototype source' that anchors the page bottom, directing users to the GitHub repository."},
    ],
}

TOKENS = {"surface": "#F3F1EB", "ink": "#141210", "accent": "#9A3412", "display": "grotesk", "density": "comfortable"}


def plan(sections, **kw):
    return {"brand": "ACME", "tagline": "t", "primary_href": "https://acme.dev", "tokens": dict(TOKENS),
            "sections": sections, **kw}


def S(t, i=None):
    return {"id": i or t, "type": t, "intent": f"{t} intent"}


# ------------------------------------------------------------------------------- requirements
class TestRequirementExtraction(unittest.TestCase):
    def test_monolith_brief(self):
        r = rq.analyze(MONOLITH_BRIEF)
        self.assertEqual(r.kind, "marketing")
        self.assertEqual(r.count, 6)
        self.assertEqual([s.type for s in r.slots], ["hero", "editorial", "feature-grid", "showcase", "process", "cta"])
        self.assertEqual(r.slots[0].scene, "orbital")            # requested 3D carried per section
        self.assertEqual(r.cta_label, "Explore prototype source")
        self.assertTrue(r.cta_href.startswith("https://github.com/"))

    def test_application_brief_is_not_forced_to_have_a_hero(self):
        r = rq.analyze("An internal operations dashboard for a logistics team: shipment table, KPIs, intake form.")
        self.assertEqual(r.kind, "application")
        schema = cp.build_plan_schema(r)
        self.assertNotIn("hero", schema["properties"])
        self.assertNotIn("hero", schema["required"])

    def test_product_story_is_editorial_not_showcase(self):
        r = rq.analyze("Six sections:\n1. Hero\n2. Product story introducing the modular idea.\n3. Core modules and capabilities.\n"
                       "4. Product showcase with an interface preview.\n5. Deployment process in three stages.\n6. Final conversion section.")
        self.assertEqual([s.type for s in r.slots], ["hero", "editorial", "feature-grid", "showcase", "process", "cta"])

    def test_application_list_without_the_word_section(self):
        r = rq.analyze("Page type: application\nCreate an interface with:\n1. Key shift metrics at a glance.\n"
                       "2. A shipments table that can be filtered.\n3. A dispatch request form.")
        self.assertEqual(r.kind, "application")
        self.assertEqual([s.type for s in r.slots], ["metrics", "data-table", "form"])

    def test_unrelated_numbered_list_ignored_when_not_about_sections(self):
        r = rq.analyze("A bakery website.\nOur values:\n1. Sourdough every morning\n2. Kindness")
        self.assertEqual(r.slots, [])

    def test_identifier_titles_and_token_dumps_cleaned(self):
        notes = []
        cfg = cp.validate_section("editorial", {"title": "01_STUDIO_MANIFESTO", "body": ["x"]},
                                  {"primary_href": "https://x.dev", "accent": "#9A3412", "notes": notes})
        self.assertEqual(cfg["title"], "Studio Manifesto")
        hero = cp.validate_section("hero", {"title": "T", "lede": "L", "ctaLabel": "Go", "layout": "monumental",
                                            "metaItems": [{"k": "surface", "v": "#050505"}, {"k": "Scope", "v": "Enterprise"}]},
                                   {"primary_href": "https://x.dev", "accent": "#9A3412", "notes": notes})
        self.assertEqual(hero["meta"]["items"], [{"k": "Scope", "v": "Enterprise"}])
        self.assertEqual(len(notes), 2)

    def test_explicit_page_type_line_wins(self):
        self.assertEqual(rq.analyze("Page type: marketing\nA dashboard product launch site").kind, "marketing")

    def test_conflict_count_vs_list(self):
        with self.assertRaises(rq.RequirementConflict) as cm:
            rq.analyze("Create four sections:\n1. Hero\n2. Capabilities\n3. Process\n4. Showcase\n5. Contact")
        self.assertIn("asks for 4 sections but lists 5", str(cm.exception))

    def test_conflict_no_3d_vs_interactive_3d(self):
        with self.assertRaises(rq.RequirementConflict):
            rq.analyze("No 3D anywhere.\nSections:\n1. Hero with interactive 3D sculpture\n2. Contact")

    def test_conflict_two_heroes(self):
        with self.assertRaises(rq.RequirementConflict):
            rq.analyze("Sections:\n1. Hero\n2. Features\n3. Second hero banner\n4. Contact")

    def test_unmappable_requested_section_is_a_clear_error(self):
        with self.assertRaises(rq.RequirementConflict) as cm:
            rq.analyze("Sections:\n1. Hero\n2. Xyzzy plugh")
        self.assertIn("does not map", str(cm.exception))


# ------------------------------------------------------------------------------- schema
class TestPlanSchema(unittest.TestCase):
    def test_explicit_list_becomes_fixed_slots(self):
        r = rq.analyze(MONOLITH_BRIEF)
        sch = cp.build_plan_schema(r)
        slots = sch["properties"]["slots"]
        self.assertEqual(slots["required"], [f"s{i}" for i in range(1, 7)])
        self.assertEqual(slots["properties"]["s1"]["properties"]["type"]["enum"], ["hero"])
        self.assertEqual(slots["properties"]["s5"]["properties"]["type"]["enum"], ["process"])

    def test_marketing_without_list_requires_hero_object(self):
        sch = cp.build_plan_schema(rq.analyze("A boutique hotel website with a CTA."))
        self.assertIn("hero", sch["required"])
        self.assertNotIn("hero", sch["properties"]["sections"]["items"]["properties"]["type"]["enum"])

    def test_explicit_count_without_list_bounds_the_array(self):
        sch = cp.build_plan_schema(rq.analyze("A studio site with five sections."))
        self.assertEqual((sch["properties"]["sections"]["minItems"], sch["properties"]["sections"]["maxItems"]), (4, 4))

    def test_required_3d_narrows_the_section_scene_enum(self):
        sch = cp.section_schema("hero", "orbital")
        self.assertEqual(sch["properties"]["sceneKind"]["enum"], ["orbital"])
        self.assertIn("sceneKind", sch["required"])


# ------------------------------------------------------------------------------- reconciliation
class TestReconcile(unittest.TestCase):
    def test_missing_mandatory_hero_promoted(self):
        p = cp.validate_and_complete_plan(plan([S("scene", "opening"), S("feature-grid"), S("cta")]))
        self.assertEqual(p["sections"][0]["type"], "hero")
        self.assertTrue(any("-> 'hero'" in n for n in p["normalized"]))

    def test_duplicate_hero_demoted(self):
        p = cp.validate_and_complete_plan(plan([S("hero"), S("hero", "hero2"), S("cta")]))
        self.assertEqual([s["type"] for s in p["sections"]].count("hero"), 1)
        self.assertTrue(any("duplicate hero" in n for n in p["normalized"]))

    def test_incorrect_ordering_hero_moved_first(self):
        p = cp.validate_and_complete_plan(plan([S("feature-grid"), S("hero"), S("cta")]))
        self.assertEqual(p["sections"][0]["type"], "hero")

    def test_explicit_slot_order_and_types_enforced(self):
        r = rq.analyze(MONOLITH_BRIEF)
        raw = plan([S("hero"), S("editorial"), S("feature-grid"), S("showcase"), S("feature-grid", "steps"), S("cta")])
        p = cp.validate_and_complete_plan(raw, r)
        self.assertEqual([s["type"] for s in p["sections"]], [s.type for s in r.slots])

    def test_explicit_count_missing_slot_synthesized_from_brief_words(self):
        r = rq.analyze(MONOLITH_BRIEF)
        raw = plan([S("hero"), S("editorial"), S("feature-grid"), S("showcase"), S("cta")])   # no process
        p = cp.validate_and_complete_plan(raw, r)
        self.assertEqual(len(p["sections"]), 6)
        proc = p["sections"][4]
        self.assertEqual(proc["type"], "process")
        self.assertEqual(proc["intent"], "Three-stage design process.")     # the engineer's words, not invented

    def test_explicit_count_without_list_mismatch_is_rejected(self):
        r = rq.analyze("A studio site with five sections.")
        with self.assertRaises(ComposeError) as cm:
            cp.validate_and_complete_plan(plan([S("hero"), S("editorial"), S("cta")]), r)
        self.assertIn("exactly 5 sections", str(cm.exception))

    def test_unknown_type_alias_normalized_and_garbage_rejected(self):
        p = cp.validate_and_complete_plan(plan([S("hero"), S("gallery"), S("contact")]))
        self.assertEqual([s["type"] for s in p["sections"]], ["hero", "showcase", "cta"])
        with self.assertRaises(ComposeError):
            cp.validate_and_complete_plan(plan([S("hero"), S("testimonials"), S("cta")]))

    def test_missing_requested_cta_appended(self):
        r = rq.analyze("A boutique hotel site.\nPrimary CTA: Book a stay\nURL: https://hotel.example")
        p = cp.validate_and_complete_plan(plan([S("hero"), S("editorial"), S("showcase")]), r)
        self.assertEqual(p["sections"][-1]["type"], "cta")
        self.assertIn("Book a stay", p["sections"][-1]["intent"])
        self.assertEqual(p["primary_href"], "https://hotel.example")       # explicit URL is mandatory
        self.assertEqual(p["nav_cta"], "Book a stay")

    def test_requested_3d_preserved_into_section_validation(self):
        notes = []
        ctx = {"primary_href": "https://x.dev", "accent": "#9A3412", "required_scene": "orbital", "notes": notes}
        cfg = cp.validate_section("hero", {"title": "T", "lede": "L", "ctaLabel": "Go", "layout": "split-right",
                                           "sceneKind": "none"}, ctx)
        self.assertTrue(cfg["scene"]["enabled"])
        self.assertEqual(cfg["scene"]["kind"], "orbital")
        self.assertTrue(notes)

    def test_application_layout_accepts_no_hero(self):
        r = rq.analyze("Internal operations dashboard: KPIs, a shipment table and an intake form.")
        p = cp.validate_and_complete_plan(plan([S("metrics"), S("data-table"), S("form")]), r)
        self.assertEqual([s["type"] for s in p["sections"]], ["metrics", "data-table", "form"])
        self.assertEqual(p["kind"], "application")

    def test_application_rejects_marketing_only_types(self):
        r = rq.analyze("Internal operations dashboard.")
        with self.assertRaises(ComposeError):
            cp.validate_and_complete_plan(plan([S("metrics"), S("showcase"), S("form")]), r)

    def test_monolith_replay_recovers_without_inference(self):
        r = rq.analyze(MONOLITH_BRIEF)
        p = cp.validate_and_complete_plan(json.loads(json.dumps(MONOLITH_RAW_PLAN)), r)
        self.assertEqual([s["type"] for s in p["sections"]], ["hero", "editorial", "feature-grid", "showcase", "process", "cta"])
        self.assertEqual(p["sections"][0]["scene"], "orbital")
        self.assertEqual(len(p["normalized"]), 2)        # s1 scene->hero, s5 feature-grid->process
        self.assertEqual(p["nav_cta"], "Explore prototype source")


# ------------------------------------------------------------------------------- full agent, fake model
class FakeClient:
    """Stands in for OllamaClient: returns canned JSON per call tag and counts every call."""
    def __init__(self, plan_obj, fail_plan=False):
        self.plan_obj, self.calls = plan_obj, []
        self.fail_plan = fail_plan

    def version(self):
        return "fake"

    def generate(self, prompt, *, system=None, num_ctx=4096, num_predict=None, think=False, fmt=None,
                 images=None, stop=None, tag="gen", cache_prefix=None):
        self.calls.append({"tag": tag, "prompt": prompt, "fmt": fmt})
        if tag.startswith("plan"):
            body = self.plan_obj
        else:
            body = SECTION_FIXTURES[self._type_for(fmt)]
        t = {"prompt_tokens": 100, "gen_tokens": 50, "done_reason": "stop", "truncated": False}
        return {"text": json.dumps(body), "error": None, "timing": t}

    @staticmethod
    def _type_for(fmt):
        p = fmt["properties"]
        if "layout" in p: return "hero"
        if "steps" in p: return "process"
        if "pullquote" in p: return "editorial"
        if "alternate" in p: return "showcase"
        if "ctaLabel" in p: return "cta"
        if "fields" in p: return "form"
        if "rows" in p: return "data-table"
        if "caption" in p: return "scene"
        if "items" in p and "columns" in p and p["items"]["items"]["properties"].get("value"): return "metrics"
        return "feature-grid"


SECTION_FIXTURES = {
    "hero": {"title": "Structure, rendered", "lede": "A studio.", "ctaLabel": "Explore", "layout": "split-right",
             "sceneKind": "orbital"},
    "editorial": {"title": "Studio", "body": ["We build."]},
    "feature-grid": {"title": "Capabilities", "items": [{"title": "A", "body": "a"}, {"title": "B", "body": "b"},
                                                        {"title": "C", "body": "c"}, {"title": "D", "body": "d"}]},
    "showcase": {"items": [{"title": "P1", "body": "x"}, {"title": "P2", "body": "y"}]},
    "process": {"title": "Process", "steps": [{"title": "1", "body": "a"}, {"title": "2", "body": "b"},
                                              {"title": "3", "body": "c"}]},
    "cta": {"title": "Start", "ctaLabel": "Explore prototype source"},
    "metrics": {"items": [{"value": "1", "label": "a"}, {"value": "2", "label": "b"}]},
    "scene": {"caption": "c", "sceneKind": "orbital"},
    "data-table": {"title": "T", "columns": [{"key": "a", "label": "A"}, {"key": "b", "label": "B"}, {"key": "c", "label": "C"}],
                   "rows": [["1", "2", "3"], ["4", "5", "6"], ["7", "8", "9"], ["1", "1", "1"]]},
    "form": {"title": "F", "submitLabel": "Send", "fields": [{"label": "Name", "type": "text"}, {"label": "Email", "type": "email"}]},
}


class _AgentCase(unittest.TestCase):
    def setUp(self):
        self.ws = tempfile.mkdtemp(prefix="forge_ws_")
        os.makedirs(os.path.join(self.ws, "src", "generated"), exist_ok=True)
        with open(os.path.join(self.ws, "src", "generated", "pageSpec.ts"), "w") as f:
            f.write("// previous accepted page\n")
        self.ev = tempfile.mkdtemp(prefix="forge_ev_")
        self.proot = tempfile.mkdtemp(prefix="forge_proj_")
        self._op = project.PROJECTS_ROOT
        project.PROJECTS_ROOT = self.proot
        project.create("mono")
        project.save_spec("mono", {"brand": "PREVIOUS", "sections": []})
        self.brief = os.path.join(self.ws, "brief.md")
        with open(self.brief, "w", encoding="utf-8") as f:
            f.write(MONOLITH_BRIEF)

    def tearDown(self):
        project.PROJECTS_ROOT = self._op
        for d in (self.ws, self.ev, self.proot):
            shutil.rmtree(d, ignore_errors=True)

    def run_agent(self, plan_obj, validation_ok=True, brief=None):
        if brief:
            with open(self.brief, "w", encoding="utf-8") as f:
                f.write(brief)
        cfg = AgentConfig(workspace=self.ws, task_file=self.brief, use_skills=False,
                          validation_commands=[["cmd", "/c", "exit 0" if validation_ok else "exit 1"]],
                          limits=Limits(max_repair_attempts=0, allow_corrective=False, max_total_inference_calls=24),
                          evidence_dir=self.ev)
        agent = cp.ComposePageAgent(cfg, project="mono")
        agent.client = FakeClient(plan_obj)
        report = agent.run()
        return agent, report


@unittest.skipUnless(sys.platform == "win32", "validation command uses cmd.exe")
class TestAgentWithFakeModel(_AgentCase):
    def test_monolith_replay_full_run_needs_no_extra_call(self):
        agent, report = self.run_agent(json.loads(json.dumps(MONOLITH_RAW_PLAN)))
        self.assertEqual(report["result"], "PASS", report.get("error"))
        tags = [c["tag"] for c in agent.client.calls]
        self.assertEqual(tags.count("plan"), 1)
        self.assertFalse([t for t in tags if t.endswith("_fix")])          # no corrective call
        self.assertEqual(len(tags), 1 + 6)                                  # plan + one call per section
        spec = project.load_spec("mono")
        self.assertEqual([s["type"] for s in spec["sections"]],
                         ["hero", "editorial", "feature-grid", "showcase", "process", "cta"])
        hero = spec["sections"][0]["config"]
        self.assertTrue(hero["scene"]["enabled"])
        self.assertEqual(hero["scene"]["kind"], "orbital")
        hero_call = agent.client.calls[1]
        self.assertIn("MUST INCLUDE THE INTERACTIVE 3D SCENE", hero_call["prompt"])  # requirement carried
        self.assertEqual(hero_call["fmt"]["properties"]["sceneKind"]["enum"], ["orbital"])

    def test_conflicting_brief_fails_before_any_inference(self):
        agent, report = self.run_agent(MONOLITH_RAW_PLAN,
                                       brief="Create four sections:\n1. Hero\n2. Capabilities\n3. Process\n4. Showcase\n5. Contact")
        self.assertEqual(report["result"], "ERROR")
        self.assertIn("no inference spent", report["error"])
        self.assertEqual(agent.client.calls, [])
        self.assertEqual(project.load_spec("mono")["brand"], "PREVIOUS")

    def test_failed_plan_preserves_project_and_source(self):
        bad = json.loads(json.dumps(MONOLITH_RAW_PLAN)); bad["tokens"]["ink"] = bad["tokens"]["surface"]  # no contrast
        agent, report = self.run_agent(bad)
        self.assertNotEqual(report["result"], "PASS")
        self.assertEqual(project.load_spec("mono")["brand"], "PREVIOUS")
        self.assertEqual(len(agent.client.calls), 1)                        # corrective disabled -> 1 call
        with open(os.path.join(self.ws, "src", "generated", "pageSpec.ts")) as f:
            self.assertEqual(f.read(), "// previous accepted page\n")

    def test_failed_build_rolls_back_and_preserves_project(self):
        agent, report = self.run_agent(json.loads(json.dumps(MONOLITH_RAW_PLAN)), validation_ok=False)
        self.assertNotEqual(report["result"], "PASS")
        self.assertEqual(project.load_spec("mono")["brand"], "PREVIOUS")
        with open(os.path.join(self.ws, "src", "generated", "pageSpec.ts")) as f:
            self.assertEqual(f.read(), "// previous accepted page\n")


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(sys.platform == "win32", "validation command uses cmd.exe")
class TestRefinePreservation(_AgentCase):
    def test_refine_changes_only_named_section_and_keeps_manual_edits_and_variant(self):
        page = {"brand": "MONO", "tokens": {"palette": {"surface": "#F3F1EB", "ink": "#141210", "muted": "#555",
                "accent": "#9A3412", "accentInk": "#FFFFFF", "panel": "#111", "panelInk": "#EEE"},
                "display": "grotesk", "density": "compact", "direction": "swiss"},
                "nav": {"links": [], "cta": {"label": "Go", "href": "https://x.dev"}},
                "sections": [
                    {"id": "capabilities", "type": "feature-grid", "config": {"title": "HAND EDITED TITLE", "variant": "index",
                     "items": [{"title": "a", "body": "b"}] * 3, "columns": 3, "align": "left", "eyebrow": "", "intro": ""}},
                    {"id": "process", "type": "process", "config": {"title": "Process", "variant": "timeline",
                     "orientation": "horizontal", "eyebrow": "", "steps": [{"title": "x", "body": "y"}] * 3}}],
                "footer": {}}
        project.save_spec("mono", page)
        req = os.path.join(self.ws, "req.md")
        with open(req, "w", encoding="utf-8") as f:
            f.write("Make the stages more concrete.")
        cfg = AgentConfig(workspace=self.ws, task_file=req, use_skills=False,
                          validation_commands=[["cmd", "/c", "exit 0"]],
                          limits=Limits(max_repair_attempts=0, allow_corrective=False, max_total_inference_calls=6),
                          evidence_dir=self.ev)
        agent = cp.RefinePageAgent(cfg, project="mono", section="process")
        agent.client = FakeClient({})
        report = agent.run()
        self.assertEqual(report["result"], "PASS", report.get("error"))
        self.assertEqual(len(agent.client.calls), 1)
        after = project.load_spec("mono")
        self.assertEqual(json.dumps(after["sections"][0], sort_keys=True), json.dumps(page["sections"][0], sort_keys=True))
        self.assertEqual(after["sections"][1]["config"]["variant"], "timeline")       # composition kept
        self.assertNotEqual(after["sections"][1]["config"]["steps"], page["sections"][1]["config"]["steps"])


class TestEditorialEcho(unittest.TestCase):
    def test_paragraph_repeating_pullquote_is_dropped(self):
        notes = []
        cfg = cp.validate_section("editorial", {"title": "T", "pullquote": "The machine evolves with your workflow.",
                                                "body": ["A real paragraph about modular robots.",
                                                         '"The machine evolves with your workflow."']},
                                  {"primary_href": "https://x.dev", "accent": "#9A3412", "notes": notes})
        self.assertEqual(cfg["body"], ["A real paragraph about modular robots."])
        self.assertTrue(notes)


class TestClampAtSentence(unittest.TestCase):
    def test_clamp_prefers_sentence_end_else_ellipsis(self):
        from localforge.modes import _clamp_words
        self.assertEqual(_clamp_words("First complete sentence here. Second sentence runs on and on and on.", 45),
                         "First complete sentence here.")
        self.assertTrue(_clamp_words("word " * 40, 40).endswith("…"))
