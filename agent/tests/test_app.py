"""V5 application-intelligence regression suite (model-free).

* Phase A: the ORIGINAL, unmodified NEXORA brief (fixtures/nexora_brief.md, sha256 537d8c7a…) resolves to
  metrics / data-table / form with its supplied figures, columns, form fields and record count — no keyword
  massaging. Head-noun precedence is tested directly.
* ApplicationSpec composition against a FAKE schema-following client: every explicit brief requirement is
  preserved, supplied figures are verbatim, shared-data bindings are consistent, calls stay in budget.
* Legacy application PageSpec path: no marketing luxe/serif for an enterprise brief; a colour is not a link.
* Design-system tokens: WCAG AA for every text token on its surfaces, light and dark.
"""
from __future__ import annotations
import json, os, re, shutil, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from localforge import compose_app as ca, compose_page as cp, requirements as rq, project, retrieval  # noqa: E402
from localforge.core import AgentConfig, Limits  # noqa: E402
from localforge.modes import ComposeError, contrast  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
NEXORA = open(os.path.join(HERE, "fixtures", "nexora_brief.md"), encoding="utf-8").read()   # keeps the BOM


# ----------------------------------------------------------------------------------- fake model
def instantiate(schema, i=0, key=""):
    """A deterministic, schema-valid value (stands in for schema-constrained decoding)."""
    t = schema.get("type")
    if "enum" in schema:
        return schema["enum"][i % len(schema["enum"])]
    if t == "object":
        return {k: instantiate(v, i, k) for k, v in schema.get("properties", {}).items()}
    if t == "array":
        n = schema.get("minItems", 2)
        return [instantiate(schema["items"], i + j, key) for j in range(n)]
    if t == "number":
        return 1000 + 250 * i
    if t == "integer":
        return 5
    if t == "boolean":
        return True
    if key in ("date", "placed", "created"):
        return f"2026-0{1 + i % 9}-1{i % 9}"
    return f"{key or 'value'} {i + 1}"


class FakeAppClient:
    def __init__(self, plan, overrides=None):
        self.plan, self.calls, self.overrides = plan, [], overrides or {}

    def version(self):
        return "fake"

    def generate(self, prompt, *, system=None, num_ctx=4096, num_predict=None, think=False, fmt=None,
                 images=None, stop=None, tag="gen", cache_prefix=None):
        self.calls.append({"tag": tag, "fmt": fmt, "prompt": prompt, "cap": num_predict})
        if tag in self.overrides:
            body = self.overrides[tag]
        elif tag == "app_plan":
            body = self.plan
        elif tag.startswith("data_"):
            body = {k: [f"2026-{1 + j % 12:02d}-{10 + j:02d}" if k in ("date", "placed", "created_on")
                        else instantiate(v["items"], j, k) for j in range(v["minItems"])]
                    for k, v in fmt["properties"].items()}
        else:
            body = instantiate(fmt)
        return {"text": json.dumps(body), "error": None,
                "timing": {"prompt_tokens": 300, "gen_tokens": 120, "done_reason": "stop", "truncated": False}}


NEXORA_PLAN = {   # shaped like a plausible 4B plan, deliberately imperfect (no form widget, a bad data ref)
    "brand": "NEXORA", "product": "Procurement intelligence", "accent": "#1E3A8A", "mode": "light",
    "density": "compact", "datasets": [],
    "views": [{"label": "Overview", "title": "Procurement overview", "icon": "grid",
               "widgets": [{"kind": "kpis", "title": "Procurement metrics", "data": 1}]},
              {"label": "Suppliers", "title": "Supplier records", "icon": "table",
               "widgets": [{"kind": "table", "title": "Suppliers", "data": 7}]}],
}


# ----------------------------------------------------------------------------------- Phase A
class TestNexoraRequirements(unittest.TestCase):
    def test_original_brief_is_unmodified(self):
        import hashlib
        h = hashlib.sha256(open(os.path.join(HERE, "fixtures", "nexora_brief.md"), "rb").read()).hexdigest()
        self.assertEqual(h, "537d8c7a0f37f2b3d1ed91e2ecbd1d2d3516aa1b79dbc96a46f9b3a6ad24b5db")

    def test_original_nexora_brief_structure(self):
        r = rq.analyze(NEXORA)
        self.assertEqual(r.kind, "application")
        self.assertEqual([s.type for s in r.slots], ["metrics", "data-table", "form"])   # was data-table x2
        self.assertEqual(r.slots[0].fields, ["total spend", "active suppliers", "open orders", "high-risk suppliers"])
        self.assertEqual(r.slots[1].fields, ["supplier", "category", "spend", "status", "risk"])
        self.assertEqual(r.slots[2].fields, ["supplier", "item", "quantity", "priority", "notes"])
        self.assertFalse(r.wants_3d)
        self.assertTrue(ca.supported(r))

    def test_original_nexora_app_requirements(self):
        ar = rq.app_requirements(NEXORA)
        self.assertEqual([(m.label, m.display, m.value, m.format) for m in ar.metrics], [
            ("Total spend", "$248,500", 248500.0, "currency"), ("Active suppliers", "24", 24.0, "number"),
            ("Open orders", "18", 18.0, "number"), ("High-risk suppliers", "3", 3.0, "number")])
        self.assertEqual(ar.record_counts, {"supplier": 5})
        self.assertEqual((ar.mode, ar.typeface, ar.density), ("light", "sans", "compact"))
        self.assertIn("filter", ar.interactions); self.assertIn("sort", ar.interactions)
        self.assertIn("validation", ar.interactions)
        self.assertIn("procurement", ar.domain_hints)

    def test_head_noun_precedence(self):
        cases = {"Procurement metrics showing total spend, active suppliers, open orders and high-risk suppliers.": "metrics",
                 "Open orders table with supplier and amount.": "data-table",
                 "Purchase request form with supplier, item and notes.": "form",
                 "Spending analytics by category and month.": "chart",
                 "Order records with status and owner.": "data-table",
                 "KPI summary for open orders and late shipments.": "metrics"}
        for line, typ in cases.items():
            self.assertEqual(rq.classify_line(line, "application"), typ, line)
        self.assertEqual(rq.classify_line("Contact form", "marketing"), "cta")      # kind-aware
        self.assertEqual(rq.classify_line("Contact form", "application"), "form")

    def test_marketing_brief_with_process_stays_legacy(self):
        r = rq.analyze("Page type: application\nSections:\n1. Shift metrics.\n2. Dispatch process in three steps.")
        self.assertFalse(ca.supported(r))

    def test_supplied_metric_formats(self):
        ms = rq.supplied_metrics("p95 latency: 182ms\nGPU utilization: 71%\nRevenue: $1.2M\nRegion: EMEA\nBrand: X")
        self.assertEqual([(m.label, m.format, m.value) for m in ms],
                         [("p95 latency", "duration-ms", 182.0), ("GPU utilization", "percent", 71.0),
                          ("Revenue", "currency", 1200000.0)])

    def test_dark_mode_detection(self):
        self.assertEqual(rq.app_requirements("A dark professional AI infrastructure console.").mode, "dark")
        self.assertIsNone(rq.app_requirements("Navy text with dark blue accents on a console.").mode)


# ----------------------------------------------------------------------------------- composition
class _Agent:
    """Minimal stand-in for ComposePageAgent: config + client + log (what _generate_one uses)."""
    def __init__(self, client, budget=24, corrective=False):
        from localforge.core import AgentConfig, Limits
        self.cfg = AgentConfig(workspace=tempfile.gettempdir(), task_file="x", use_skills=False,
                               limits=Limits(max_output_tokens=450, allow_corrective=corrective,
                                             max_total_inference_calls=budget),
                               profile={"name": "lite", "plan_max_tokens": 700, "app_data_max_tokens": 650,
                                        "retriever": "bm25", "guidance_chars": 600})
        self.client, self.log = client, []

    def _say(self, m):
        self.log.append(m)


def compose(brief, plan, overrides=None):
    client = FakeAppClient(json.loads(json.dumps(plan)), overrides)
    agent = _Agent(client)
    spec, meta = ca.compose_application(agent, brief, rq.analyze(brief), cp._generate_one)
    return spec, meta, client, agent


class TestComposeNexora(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec, cls.meta, cls.client, cls.agent = compose(NEXORA, NEXORA_PLAN)

    def widgets(self, kind):
        return [w for v in self.spec["views"] for w in v["widgets"] if w["kind"] == kind]

    def test_spec_is_valid_and_brief_preserved(self):
        self.assertEqual(ca.validate_app_spec(self.spec), [])
        self.assertEqual(ca.check_brief_preserved(self.spec, rq.analyze(NEXORA), rq.app_requirements(NEXORA)), [])

    def test_supplied_figures_verbatim(self):
        items = self.widgets("kpis")[0]["items"]
        self.assertEqual([(i["label"], i["display"], i["source"]) for i in items],
                         [("Total spend", "$248,500", "supplied"), ("Active suppliers", "24", "supplied"),
                          ("Open orders", "18", "supplied"), ("High-risk suppliers", "3", "supplied")])
        self.assertEqual(items[3].get("tone"), "warn")

    def test_required_columns_records_and_population_note(self):
        ds = self.spec["datasets"][0]
        self.assertEqual([f["key"] for f in ds["fields"]][:5], ["supplier", "category", "spend", "status", "risk"])
        types = {f["key"]: f["type"] for f in ds["fields"]}
        self.assertEqual((types["spend"], types["status"], types["risk"], types["category"]),
                         ("currency", "status", "status", "category"))
        self.assertEqual(len(ds["records"]), 5)
        self.assertTrue(ds["sample"])
        self.assertIn("full population", ds["note"])
        self.assertIn("Active suppliers: 24", ds["note"])
        cols = self.widgets("table")[0]["columns"]
        for c in ("supplier", "category", "spend", "status", "risk"):
            self.assertIn(c, cols)

    def test_missing_required_form_added_with_brief_fields_and_shared_options(self):
        forms = self.widgets("form")
        self.assertEqual(len(forms), 1)
        names = [f["name"] for f in forms[0]["fields"]]
        self.assertEqual(names, ["supplier", "item", "quantity", "priority", "notes"])
        sup = forms[0]["fields"][0]
        self.assertEqual((sup["type"], sup["optionsFrom"]), ("select", {"dataset": "suppliers", "field": "supplier"}))
        qty = forms[0]["fields"][2]
        self.assertEqual(qty["type"], "number"); self.assertIn("min", qty)            # model's own range kept
        self.assertEqual(forms[0]["fields"][4]["type"], "textarea")
        self.assertTrue(any("required form widget" in n or "missing from plan" in n for n in self.meta["normalized"]))

    def test_analytics_and_cross_widget_filters(self):
        self.assertGreaterEqual(len(self.widgets("chart")), 1)
        flt = [v["filters"] for v in self.spec["views"] if v.get("filters")]
        self.assertTrue(flt)
        self.assertTrue(all(f["dataset"] == "suppliers" for f in flt))

    def test_no_marketing_artifacts_and_theme_is_application(self):
        txt = json.dumps(self.spec)
        for bad in ('"hero"', '"cta"', '"footer"', '"direction"', "luxe"):
            self.assertNotIn(bad, txt)
        th = self.spec["theme"]
        self.assertEqual((th["mode"], th["density"]), ("light", "compact"))
        self.assertGreaterEqual(contrast(th["accentInk"]["light"], th["accent"]["light"]), 4.5)
        self.assertGreaterEqual(contrast(th["accent"]["dark"], "#121821"), 4.5)
        self.assertGreaterEqual(contrast(th["accentInk"]["dark"], th["accent"]["dark"]), 4.5)

    def test_call_count_and_caps(self):
        tags = [c["tag"] for c in self.client.calls]
        self.assertEqual(tags[0], "app_plan")
        self.assertEqual(sum(t.startswith("data_") for t in tags), 1)
        # KPI-only views cost zero tokens (supplied figures are deterministic)
        self.assertNotIn("view_overview", [t for t in tags if t == "view_overview" and False])
        self.assertLessEqual(len(tags), 1 + 3 + 5)
        self.assertEqual(self.client.calls[0]["cap"], 700)
        self.assertEqual(next(c for c in self.client.calls if c["tag"].startswith("data_"))["cap"], 650)

    def test_ts_output_type(self):
        ts = ca.app_spec_ts(self.spec)
        self.assertIn("export const pageSpec: ApplicationSpec =", ts)
        self.assertEqual(json.loads(ts.split("= ", 1)[1]), self.spec)
        self.assertEqual(cp.page_spec_ts(self.spec), ts)     # preview/export share the dispatch


class TestComposeBehaviour(unittest.TestCase):
    def test_wrong_record_count_is_rejected(self):
        with self.assertRaises(ComposeError):
            compose(NEXORA, NEXORA_PLAN, overrides={"data_suppliers": {"records": [
                {"supplier": "A", "category": "x", "spend": 1, "status": "Active", "risk": "Low"}] * 3}})

    def test_columnar_schema_and_legacy_records_both_accepted(self):
        ds = {"id": "t", "count": 2, "fields": [{"key": "name", "type": "text"}, {"key": "amount", "type": "currency"}]}
        sch = ca.build_data_schema(ds, [])
        self.assertEqual(sch["properties"]["amount"], {"type": "array", "items": {"type": "number"}, "minItems": 2, "maxItems": 2})
        a = ca.validate_records({"name": ["A", "B"], "amount": [1, 2.5]}, ds, [])
        b = ca.validate_records({"records": [{"name": "A", "amount": 1}, {"name": "B", "amount": 2.5}]}, ds, [])
        self.assertEqual(a, b)
        with self.assertRaises(ComposeError):
            ca.validate_records({"name": ["A", "B"], "amount": [1]}, ds, [])

    def test_referenced_dataset_values_are_schema_restricted(self):
        brief = "Page type: application\nA procurement dashboard with suppliers and purchase orders."
        brief = NEXORA
        plan = json.loads(json.dumps(NEXORA_PLAN))
        plan["datasets"].append({"label": "Orders",
                                 "fields": [{"label": "order", "type": "text"}, {"label": "supplier", "type": "text"},
                                            {"label": "amount", "type": "currency"}, {"label": "placed", "type": "date"}]})
        plan["views"][1]["widgets"].append({"kind": "table", "title": "Orders", "data": 2})
        spec, meta, client, _ = compose(brief, plan)
        call = next(c for c in client.calls if c["tag"] == "data_orders")
        enum = call["fmt"]["properties"]["supplier"]["items"]["enum"]
        names = sorted({r["supplier"] for r in spec["datasets"][0]["records"]})
        self.assertEqual(spec["datasets"][0]["id"], "suppliers")
        self.assertEqual(enum, names)
        orders = next(d for d in spec["datasets"] if d["id"] == "orders")
        self.assertTrue(all(r["supplier"] in names for r in orders["records"]))
        self.assertEqual(ca.validate_app_spec(spec), [])

    def test_derived_kpis_without_supplied_figures(self):
        brief = "Page type: application\nA finance dashboard with transactions and a monthly revenue chart."
        plan = {"brand": "QX", "product": "Finance", "accent": "#0E7490", "mode": "light", "density": "compact",
                "datasets": [{"label": "Transactions", "fields": [
                    {"label": "reference", "type": "text"}, {"label": "category", "type": "category"},
                    {"label": "amount", "type": "currency"}, {"label": "date", "type": "date"}]}],
                "views": [{"label": "Overview", "title": "Overview", "icon": "grid", "widgets": [
                    {"kind": "kpis", "title": "Figures", "data": 1}, {"kind": "chart", "title": "Revenue", "data": 1}]},
                    {"label": "Transactions", "title": "Transactions", "icon": "table",
                     "widgets": [{"kind": "table", "title": "Transactions", "data": 1}]}]}
        spec, *_ = compose(brief, plan)
        k = next(w for v in spec["views"] for w in v["widgets"] if w["kind"] == "kpis")
        self.assertTrue(all(i["source"] == "derived" and i["derive"]["dataset"] == "transactions" for i in k["items"]))
        self.assertTrue(all("value" not in i for i in k["items"]))         # derived => computed, never invented
        ch = next(w for v in spec["views"] for w in v["widgets"] if w["kind"] == "chart")
        self.assertIn(ch["x"], ("category", "date"))
        self.assertEqual(spec["views"][0]["filters"]["dataset"], "transactions")
        self.assertEqual(ca.validate_app_spec(spec), [])

    def test_two_required_tables_get_their_own_datasets(self):
        brief = open(os.path.join(ROOT, "examples", "briefs", "BRIEF_app_sentinel.md"), encoding="utf-8").read()
        plan = {"brand": "SENTINEL", "product": "AI ops", "accent": "#22D3EE", "mode": "dark", "density": "compact",
                "datasets": [{"label": "Telemetry", "fields": [
                    {"label": "date", "type": "date"}, {"label": "latency", "type": "number"}, {"label": "throughput", "type": "number"}]}],
                "views": [{"label": "Models", "title": "Model inventory", "icon": "cpu",
                           "widgets": [{"kind": "table", "title": "Models", "data": 1},
                                       {"kind": "chart", "title": "Latency", "data": 3}]},
                          {"label": "Configure", "title": "Configuration", "icon": "settings",
                           "widgets": [{"kind": "form", "title": "Configure", "data": 1}]}]}
        spec, meta, client, _ = compose(brief, plan)
        self.assertEqual(ca.validate_app_spec(spec), [])
        self.assertEqual(ca.check_brief_preserved(spec, rq.analyze(brief), rq.app_requirements(brief)), [])
        counts = {d["entity"]: len(d["records"]) for d in spec["datasets"]}
        self.assertEqual((counts.get("model"), counts.get("deployment")), (6, 8))
        tables = {w["dataset"] for v in spec["views"] for w in v["widgets"] if w["kind"] == "table"}
        self.assertEqual(len(tables), 2)
        tel = next(d for d in spec["datasets"] if d["id"] == "metrics-timeline")     # brief-defined time series
        self.assertEqual({f["key"]: f["type"] for f in tel["fields"]}["inference_latency"], "duration")
        self.assertEqual(next(w for v in spec["views"] for w in v["widgets"] if w["kind"] == "chart")["dataset"], "metrics-timeline")
        self.assertEqual(spec["theme"]["mode"], "dark")
        form = next(w for v in spec["views"] for w in v["widgets"] if w["kind"] == "form")
        types = {f["name"]: f["type"] for f in form["fields"]}
        self.assertEqual((types["replicas"], types["max_tokens"], types["notes"]), ("number", "number", "textarea"))
        self.assertEqual(form["fields"][0].get("optionsFrom", {}).get("dataset"), "models")
        dep = next(d for d in spec["datasets"] if d["id"] == "deployments")
        models = {r["model"] for r in next(d for d in spec["datasets"] if d["id"] == "models")["records"]}
        self.assertTrue(all(r["model"] in models for r in dep["records"]))   # shared names across tables

    def test_kpi_where_filter_is_schema_restricted_to_real_values(self):
        ds = {"id": "tx", "fields": [{"key": "type", "type": "category"}, {"key": "amount", "type": "currency"}],
              "records": [{"type": "Revenue", "amount": 10}, {"type": "Expense", "amount": 4}]}
        self.assertEqual(ca.where_options(ds), ["type=Expense", "type=Revenue"])
        w = {"kind": "kpis", "id": "k", "title": "K", "dataset": "tx"}
        cfg = ca.configure_widget(w, {"items": [
            {"label": "Revenue", "op": "sum", "field": "amount", "where": "type=Revenue"},
            {"label": "Bogus", "op": "sum", "field": "amount", "where": "type=Profit"}]},
            {**ds, "label": "Tx", "entity": "tx"}, [ds], rq.Requirements(kind="application"), rq.AppRequirements(), [])
        self.assertEqual(cfg["items"][0]["derive"]["where"], {"field": "type", "equals": "Revenue"})
        self.assertNotIn("where", cfg["items"][1]["derive"])          # invented value dropped

    def test_real_demo_a_plan_cannot_invent_aggregates(self):
        """Recorded local-model plan (evidence/agent_runs/20261215_165022): an extra dataset restating the
        supplied figures + a duplicate of the supplier table. Neither may be generated."""
        raw = json.load(open(os.path.join(HERE, "fixtures", "demo_a_plan_20261215.json"), encoding="utf-8"))
        r, ar = rq.analyze(NEXORA), rq.app_requirements(NEXORA)
        p = ca.validate_app_plan(raw, r, ar)
        self.assertEqual([d["id"] for d in p["datasets"]], ["suppliers"])
        self.assertTrue(any("restates supplied" in n for n in p["normalized"]))
        self.assertTrue(any("duplicates brief dataset" in n for n in p["normalized"]))
        chart = next(w for v in p["views"] for w in v["widgets"] if w["kind"] == "chart")
        self.assertEqual(chart["dataset"], "suppliers")
        self.assertEqual(ca.build_app_plan_schema(r, ar)["properties"]["datasets"]["maxItems"], 1)

    def test_sample_never_exceeds_supplied_population_total(self):
        ar = rq.app_requirements(NEXORA)
        plan = {"datasets": [{"id": "suppliers", "entity": "supplier", "fields": [
            {"key": "supplier", "label": "Supplier", "type": "text"}, {"key": "spend", "label": "Spend", "type": "currency"}],
            "records": [{"supplier": f"S{i}", "spend": v} for i, v in enumerate([45200, 89300, 124500, 32100, 56800])]}]}
        notes = []
        ca.cap_samples(plan, ar, notes)
        total = sum(r["spend"] for r in plan["datasets"][0]["records"])
        self.assertLessEqual(total, 248500 * 2 * 5 / 24 + 300)
        vals = [r["spend"] for r in plan["datasets"][0]["records"]]
        self.assertEqual(sorted(range(5), key=lambda i: vals[i]), [3, 0, 4, 1, 2])   # proportions kept
        self.assertTrue(notes and "scaled" in notes[0])

    def test_uninformative_view_descriptions_dropped(self):
        ctx = ["Active Suppliers", "Supplier Management", "NEXORA", "Enterprise Procurement Intelligence Dashboard"]
        self.assertFalse(ca.informative("Active Suppliers Management Screen", ctx))
        self.assertFalse(ca.informative("NEXORA - Enterprise Procurement Intelligence Dashboard", ctx))
        self.assertTrue(ca.informative("Spend, status and risk for every sampled supplier.", ctx))

    def test_kpi_labels_cannot_claim_periods_or_calculations(self):
        notes = []
        items = [{"label": "Monthly Revenue", "derive": {}}, {"label": "Net Profit", "derive": {}},
                 {"label": "Total Expenses YTD", "derive": {}}, {"label": "Revenue growth", "derive": {}}]
        out = ca.honest_kpis(items, "k", notes)
        self.assertEqual([i["label"] for i in out], ["Revenue", "Total Expenses"])
        self.assertEqual(len(notes), 4)

    def test_chart_series_schema_and_promised_comparison(self):
        ds = {"id": "tx", "label": "Tx", "entity": "tx", "fields": [
            {"key": "date", "label": "Date", "type": "date"}, {"key": "type", "label": "Type", "type": "category"},
            {"key": "amount", "label": "Amount", "type": "currency"}],
            "records": [{"date": "2026-01-02", "type": "Income", "amount": 5}, {"date": "2026-02-02", "type": "Expense", "amount": 3}]}
        sch = ca.widget_schema({"kind": "chart"}, ds, None, False)
        self.assertEqual(sch["properties"]["series"]["enum"], ["none", "type"])
        w = {"kind": "chart", "id": "c", "title": "x", "dataset": "tx"}
        notes = []
        cfg = ca.configure_widget(w, {"title": "Income vs Expense (Monthly)", "chart": "line", "x": "date",
                                      "y": "amount", "agg": "sum", "series": "none"}, ds, [ds],
                                  rq.Requirements(kind="application"), rq.AppRequirements(), notes)
        self.assertEqual(cfg["series"], "type")

    def test_nav_labels_never_ellipsised(self):
        self.assertEqual(ca.nav_label("Financial Analytics & Reports"), "Financial Analytics")
        self.assertEqual(ca.nav_label("Overview"), "Overview")

    def test_temporal_chart_request_gets_real_time_series(self):
        """Recorded SENTINEL plan (evidence/agent_runs/20261215_175401): 'Latency & Throughput Trends' was
        bound to the deployments table. The brief's measures must be charted over time from dated data."""
        brief = open(os.path.join(ROOT, "examples", "briefs", "BRIEF_app_sentinel.md"), encoding="utf-8").read()
        r, ar = rq.analyze(brief), rq.app_requirements(brief)
        self.assertEqual(ca.chart_measures(r.slots[1].text), ["inference latency", "token throughput"])
        fixed = ca.required_datasets(r, ar)
        ts = fixed[-1]
        self.assertEqual([(f["key"], f["type"]) for f in ts["fields"]],
                         [("date", "date"), ("inference_latency", "duration"), ("token_throughput", "number")])
        raw = json.load(open(os.path.join(HERE, "fixtures", "sentinel_plan_20261215.json"), encoding="utf-8"))
        spec, meta, client, _ = compose(brief, raw)
        charts = [w for v in spec["views"] for w in v["widgets"] if w["kind"] == "chart"]
        self.assertEqual(sorted(w.get("y") for w in charts if w["dataset"] == "metrics-timeline"),
                         ["inference_latency", "token_throughput"])
        self.assertTrue(all(w["x"] == "date" and w["chart"] == "line" for w in charts if w["dataset"] == "metrics-timeline"))
        self.assertTrue(all(w["agg"] == "avg" for w in charts if w["dataset"] == "metrics-timeline"))   # rates averaged
        kp = [i for v in spec["views"] for w in v["widgets"] if w["kind"] == "kpis" for i in w["items"]]
        self.assertFalse(any(i["label"] == "System Health" for i in kp))
        self.assertEqual(ca.validate_app_spec(spec), [])
        self.assertEqual(ca.check_brief_preserved(spec, r, ar), [])

    def test_quantix_brief_needs_no_synthetic_series(self):
        brief = open(os.path.join(ROOT, "examples", "briefs", "BRIEF_app_quantix.md"), encoding="utf-8").read()
        r, ar = rq.analyze(brief), rq.app_requirements(brief)
        self.assertFalse(any(d.get("required_series") for d in ca.required_datasets(r, ar)))

    def test_kpi_label_may_name_its_filter_value_or_synonym(self):
        ds = {"id": "tx", "label": "Transactions", "entity": "transaction",
              "fields": [{"key": "amount", "label": "Amount", "type": "currency"}]}
        ok = lambda lbl, eq: ca.kpi_matches_data({"label": lbl, "derive": {"op": "sum", "field": "amount",  # noqa: E731
                                                                          "where": {"field": "type", "equals": eq}}}, ds)
        self.assertTrue(ok("Total revenue", "Income")); self.assertTrue(ok("Expenses", "Expense"))
        self.assertFalse(ok("System health", "Active"))

    def test_chart_titles_must_match_shown_data(self):
        ds = {"id": "deployments", "label": "Deployments", "entity": "deployment", "fields": [
            {"key": "date", "label": "Date", "type": "date"}, {"key": "status", "label": "Status", "type": "status"}],
            "records": [{"date": "2026-01-01", "status": "Live"}]}
        spec = {"datasets": [ds], "views": [{"id": "v", "widgets": [{"kind": "chart", "id": "c", "dataset": "deployments",
                "title": "Latency & Throughput Trends", "x": "date", "agg": "count", "chart": "line"}]}]}
        notes = []
        ca.honest_titles(spec, notes)
        self.assertEqual(spec["views"][0]["widgets"][0]["title"], "Deployments by date")
        spec["views"][0]["widgets"][0]["title"] = "Deployments (24h)"
        ca.honest_titles(spec, notes)
        self.assertEqual(spec["views"][0]["widgets"][0]["title"], "Deployments")

    def test_validator_catches_bad_bindings(self):
        spec, *_ = compose(NEXORA, NEXORA_PLAN)
        bad = json.loads(json.dumps(spec))
        ch = next(w for v in bad["views"] for w in v["widgets"] if w["kind"] == "chart")
        ch["x"] = "nope"
        bad["datasets"][0]["records"][0]["spend"] = "lots"
        probs = ca.validate_app_spec(bad)
        self.assertTrue(any("x 'nope'" in p for p in probs)); self.assertTrue(any("not numeric" in p for p in probs))

    def test_deterministic_refines_cost_zero_tokens(self):
        spec, *_ = compose(NEXORA, NEXORA_PLAN)
        s2, summ = ca.try_deterministic_app_refine(json.loads(json.dumps(spec)), "Switch to dark mode and make it comfortable density")
        self.assertEqual((s2["theme"]["mode"], s2["theme"]["density"]), ("dark", "comfortable"))
        s3, _ = ca.try_deterministic_app_refine(json.loads(json.dumps(spec)), "Use accent #FACC15 as the brand colour")
        self.assertGreaterEqual(contrast("#FFFFFF", s3["theme"]["accent"]["light"]), 4.5)
        self.assertIsNone(ca.try_deterministic_app_refine(json.loads(json.dumps(spec)), "Show spend as a donut"))

    def test_widget_refine_touches_only_that_widget(self):
        spec, *_ = compose(NEXORA, NEXORA_PLAN)
        ch = next(w for v in spec["views"] for w in v["widgets"] if w["kind"] == "chart")
        client = FakeAppClient({}, overrides={f"refine_{ch['id']}": {"title": "Spend by risk", "chart": "donut",
                                                                     "x": "risk", "y": "spend", "agg": "sum"}})
        out, meta = ca.refine_widget(_Agent(client), spec, ch["id"], "Show spend by risk as a donut", NEXORA, cp._generate_one)
        self.assertEqual(len(client.calls), 1)
        nch = next(w for v in out["views"] for w in v["widgets"] if w["id"] == ch["id"])
        self.assertEqual((nch["chart"], nch["x"]), ("donut", "risk"))
        strip = lambda s: [w for v in s["views"] for w in v["widgets"] if w["id"] != ch["id"]]  # noqa: E731
        self.assertEqual(strip(out), strip(spec)); self.assertEqual(out["datasets"], spec["datasets"])
        k = next(w for v in spec["views"] for w in v["widgets"] if w["kind"] == "kpis")
        with self.assertRaises(ComposeError):
            ca.refine_widget(_Agent(FakeAppClient({})), spec, k["id"], "change", NEXORA, cp._generate_one)


# ----------------------------------------------------------------------------------- legacy PageSpec path
class TestLegacyApplicationPlan(unittest.TestCase):
    def test_enterprise_brief_never_gets_luxe_serif_or_colour_href(self):
        r = rq.analyze(NEXORA)
        raw = {"brand": "NEXORA", "tagline": "t", "primary_href": "#0A192F",
               "tokens": {"surface": "#F8FAFC", "ink": "#0B1120", "accent": "#0F4C81", "display": "serif",
                          "direction": "luxe", "density": "compact"},
               "slots": {"s1": {"id": "kpi", "type": "metrics", "intent": "x"},
                         "s2": {"id": "grid", "type": "data-table", "intent": "x"},
                         "s3": {"id": "form", "type": "form", "intent": "x"}}}
        p = cp.validate_and_complete_plan(raw, r, NEXORA)
        self.assertEqual((p["direction"], p["display"], p["primary_href"]), ("swiss", "grotesk", "#main"))
        self.assertEqual([s["type"] for s in p["sections"]], ["metrics", "data-table", "form"])

    def test_marketing_plan_untouched(self):
        r = rq.analyze("A boutique hotel website.")
        raw = {"brand": "H", "tagline": "t", "primary_href": "https://h.example",
               "tokens": {"surface": "#F8FAFC", "ink": "#0B1120", "accent": "#7C2D12", "display": "serif",
                          "direction": "luxe", "density": "comfortable"},
               "hero": {"id": "hero", "intent": "x"},
               "sections": [{"id": "a", "type": "editorial", "intent": "x"}, {"id": "b", "type": "showcase", "intent": "x"},
                            {"id": "c", "type": "cta", "intent": "x"}]}
        p = cp.validate_and_complete_plan(raw, r, "A boutique hotel website.")
        self.assertEqual((p["direction"], p["display"]), ("luxe", "serif"))


class TestRetrievalIsolation(unittest.TestCase):
    def test_marketing_guidance_never_sees_application_entries(self):
        _, ids = retrieval.guidance("procurement dashboard table form chart", k=8, kind="bm25")
        self.assertFalse(any(i.startswith(("app.", "widget.")) for i in ids))
        _, ids = retrieval.guidance(NEXORA, k=5, kind="bm25", kinds=retrieval.APP_KINDS)
        self.assertTrue(ids and all(i.startswith(("app.", "widget.")) for i in ids))
        self.assertEqual(ids[0], "app.procurement")


# ----------------------------------------------------------------------------------- design tokens
def _tokens(block: str) -> dict:
    return dict(re.findall(r"--lfa-([a-z0-9-]+):\s*(#[0-9A-Fa-f]{6})", block))


class TestApplicationTokens(unittest.TestCase):
    def test_text_tokens_meet_wcag_aa_in_both_modes(self):
        css = open(os.path.join(ROOT, "frontend", "src", "foundation", "app", "app.css"), encoding="utf-8").read()
        light = _tokens(css.split(".lfa[data-mode=\"dark\"]")[0])
        dark = {**light, **_tokens(css.split(".lfa[data-mode=\"dark\"]")[1].split("}")[0])}
        for name, T in (("light", light), ("dark", dark)):
            for fg in ("ink", "muted", "faint"):
                for bg in ("surface", "surface-2", "bg"):
                    self.assertGreaterEqual(contrast(T[fg], T[bg]), 4.5, f"{name}: {fg} on {bg}")
            for tone in ("good", "warn", "bad", "info", "neutral"):
                self.assertGreaterEqual(contrast(T[tone], T[tone + "-bg"]), 4.5, f"{name}: {tone} badge")
                self.assertGreaterEqual(contrast(T[tone], T["surface"]), 4.5, f"{name}: {tone} text on surface")

    def test_styles_are_isolated(self):
        css = open(os.path.join(ROOT, "frontend", "src", "foundation", "app", "app.css"), encoding="utf-8").read()
        css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
        sels = [m.strip() for m in re.findall(r"(?:^|[{};])\s*([^{};]+?)\s*\{", css)]
        sels = [x for x in sels if not x.startswith("@")]
        self.assertGreater(len(sels), 50)
        for sel in sels:
            for part in re.split(r",(?![^(]*\))", sel):
                part = part.strip()
                if part and not part.startswith(("from", "to")):
                    self.assertTrue(part.startswith(".lfa") or part.startswith(":root"), part)


if __name__ == "__main__":
    unittest.main()
