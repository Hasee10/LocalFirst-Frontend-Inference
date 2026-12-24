"""V5 APPLICATION COMPOSE: the local model configures an ApplicationSpec; deterministic code enforces the
brief and the Claude-authored foundation (frontend/src/foundation/app) implements all behaviour.

Calls (each schema-constrained, bounded, logged; at most one explicit corrective retry when enabled):
  1. app_plan            brand, product line, theme (accent / mode / density), shared datasets (ids, entity,
                         fields + types), views (navigation) and the widgets on each view.
  2. data_<dataset>      the dataset's FICTIONAL sample records (count fixed by the brief when stated;
                         fields referencing an earlier dataset are schema-restricted to its names).
  3. view_<view>         per-view widget configuration: chart type + bindings, table columns + features,
                         form fields + validation, derived KPIs. Enums are built from the REAL field keys,
                         so a binding to a non-existent field cannot be emitted.
Zero-token, deterministic, logged ('normalized'): supplied aggregate figures (verbatim), required columns /
form fields / record counts, requested interactions (filter / search / pagination / CSV / date range),
form options bound to shared data, sample-vs-population notes, an analytics chart when the data supports
one, contrast-safe light + dark accents. Application specs never get a marketing hero, CTA or footer.
"""
from __future__ import annotations
import json, re
from . import requirements as rq
from .modes import ComposeError, contrast, _mix, _s, _clamp_words

FIELD_TYPES = ["text", "number", "currency", "percent", "date", "status", "category", "duration"]
NUMERIC = {"number", "currency", "percent", "duration"}
GROUPABLE = {"category", "status", "date"}
ICONS = ["grid", "table", "chart", "form", "list", "cpu", "users", "wallet", "settings", "box", "activity", "file"]
WIDGET_KINDS = ["kpis", "chart", "table", "form"]
CHARTS = ["line", "bar", "donut"]
AGGS = ["sum", "count", "avg"]
FORM_TYPES = ["text", "email", "number", "date", "select", "textarea"]
PAGE_SIZES = [0, 5, 10, 20]
APP_SLOT_TYPES = {"metrics": "kpis", "data-table": "table", "chart": "chart", "form": "form"}
DEFAULT_RECORDS = 8
SURFACE = {"light": ("#FFFFFF", "#F5F6F8"), "dark": ("#121821", "#0B0F14")}

_STR = {"type": "string"}
_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def supported(req: "rq.Requirements") -> bool:
    """An application brief is composed as an ApplicationSpec when every requested section maps to an
    application widget; otherwise the legacy PageSpec application path is used (backwards compatible)."""
    return req.kind == "application" and all(s.type in APP_SLOT_TYPES for s in req.slots)


def slug(s: str, fallback: str = "x") -> str:
    v = re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")
    return v[:24] or fallback


def key_of(label: str, fallback: str = "f") -> str:
    v = re.sub(r"[^a-z0-9]+", "_", (label or "").lower()).strip("_")
    return v[:24] or fallback


_TYPE_RULES = [
    ("currency", r"\b(?:spend|spent|amount|cost|costs|revenue|price|budget|value|expense|expenses|income|"
                 r"balance|salary|payment|invoice total|fee|fees|profit|sales)\b"),
    ("date", r"\b(?:date|dated|day|deadline|due|created|updated|deployed|placed|posted|when|timestamp)\b|_at\b"),
    ("duration", r"\b(?:latency|duration|response time|p95|p99|uptime hours|runtime)\b"),
    ("percent", r"\b(?:percent|percentage|rate|utili[sz]ation|usage|share|margin|accuracy|ratio)\b|%"),
    ("status", r"\b(?:status|state|risk|priority|stage|health|severity|condition)\b"),
    ("number", r"\b(?:quantity|qty|count|units|number of|tokens|throughput|requests|orders|replicas|gpus?|"
               r"cpu|memory|ram|score|items|seats|users|headcount)\b"),
    ("category", r"\b(?:category|type|region|department|team|segment|class|group|vendor|channel|owner|"
                 r"environment|provider|tier|kind|method|account|model family|location)\b"),
]


def infer_type(label: str) -> str:
    t = (label or "").lower()
    for typ, rx in _TYPE_RULES:
        if re.search(rx, t):
            return typ
    return "text"


# ------------------------------------------------------------------------------------------- theme
def _push(color: str, target: str, against: str, need: float, ink: str | None = None) -> str:
    """Blend `color` toward `target` until it reaches `need` contrast against `against` (and, when `ink`
    is given, until `ink` text on it also reaches `need`)."""
    for i in range(0, 41):
        c = _mix(target, color, i / 40) if i else color.upper()
        ok = contrast(c, against) >= need and (ink is None or contrast(ink, c) >= need)
        if ok:
            return c
    return target


def _lighten_hue(color: str, against: str, need: float, ink: str) -> str:
    """Dark-theme accent: raise HSL lightness (keeping hue, with saturation >= 0.55 for chromatic inputs)
    until both the accent on the dark surface and the dark ink on the accent reach `need`."""
    import colorsys
    r, g, b = (int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h, l, sat = colorsys.rgb_to_hls(r, g, b)
    if sat > 0.15:
        sat = max(sat, 0.55)
    for step in range(0, 61):
        ll = min(0.92, l + step * 0.01) if step else l
        c = "#%02X%02X%02X" % tuple(round(v * 255) for v in colorsys.hls_to_rgb(h, ll, sat))
        if contrast(c, against) >= need and contrast(ink, c) >= need:
            return c
    return _push(color, "#FFFFFF", against, need, ink=ink)


def app_theme(accent: str | None, mode: str, density: str, notes: list) -> dict:
    a = accent.strip() if isinstance(accent, str) else ""
    if not _HEX.match(a):
        notes.append(f"theme accent {accent!r} is not #RRGGBB -> #2563EB")
        a = "#2563EB"
    light = _push(a, "#000000", SURFACE["light"][1], 4.6, ink="#FFFFFF")
    dark = _lighten_hue(a, SURFACE["dark"][0], 4.6, ink="#0B0F14")
    if light.upper() != a.upper() or dark.upper() != a.upper():
        notes.append(f"theme accent {a} adjusted for AA contrast -> light {light}, dark {dark}")
    return {"mode": mode if mode in ("light", "dark") else "light",
            "density": density if density in ("compact", "comfortable") else "compact",
            "accent": {"light": light, "dark": dark}, "accentInk": {"light": "#FFFFFF", "dark": "#0B0F14"}}


# ------------------------------------------------------------------------------------------- plan
# Token discipline (Demo A attempt 1, 2026-12-15: the plan hit its 700-token cap): datasets the brief
# already defines are built deterministically at 0 tokens; the model adds only EXTRA datasets it needs
# (e.g. a time series for charts) and references datasets by a 1-token integer, never by free text.
APP_PLAN_SYSTEM = (
    "You are a senior product designer configuring an internal business APPLICATION (dashboard / console / "
    "admin portal). You do NOT write code. Return ONE compact JSON plan: brand, a short product line, an "
    "accent colour (#RRGGBB) suited to the brief, theme mode, density, any EXTRA datasets needed for charts "
    "(the listed datasets already exist; supplied headline figures and forms need NO dataset), and 2-5 VIEWS "
    "for the sidebar, each with its widgets (kpis, chart, table, form). A widget's 'data' is the NUMBER of "
    "the dataset it shows. Never create a dataset of headline figures or totals (the engine shows supplied "
    "figures itself). Every view must be useful: no placeholder, settings-only, profile or notification "
    "views. Include every REQUIRED widget. Prefer an overview that pairs headline figures with charts.")


def _head(text: str) -> str:
    return re.split(r"\s(?:with|showing|including|containing|listing)\s|[.,:;]", text)[0].strip()


_TOK_STOP = {"total", "name", "level", "the", "of", "id", "number", "count", "amount", "value", "ytd"}


def _tok(label: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", (label or "").lower())
    return {rq._singular(w) for w in words if w not in _TOK_STOP} or set(words)


def _similar(a: set, b: set) -> bool:
    return bool(a and b) and (a <= b or b <= a)


def nav_label(text: str, limit: int = 22) -> str:
    """Sidebar label: whole words that fit `limit`, never an ellipsis, no dangling '&' / 'and'."""
    out = ""
    for wd in re.split(r"\s+", text.strip()):
        if len((out + " " + wd).strip()) > limit:
            break
        out = (out + " " + wd).strip()
    out = re.sub(r"\s*(?:&|and|of|for|-|/)$", "", out or text.strip()[:limit]).strip()
    return out or text.strip()[:limit]


def required_datasets(req: "rq.Requirements", ar: "rq.AppRequirements") -> list[dict]:
    """One dataset per required table, built from the brief's own column list (0 tokens). Field types
    are inferred from the names (spend -> currency, status/risk -> status, date -> date, ...)."""
    out, ids = [], set()
    for s in req.slots:
        if s.type != "data-table" or not s.fields:
            continue
        head = _head(s.text)
        words = re.sub(r"\b(?:records?|table|list|log|data|the|a|an)\b", " ", head.lower()).split()
        noun = rq._singular(words[-1]) if words else "record"
        noun = next((k for k in ar.record_counts if k == noun or k in head.lower()), noun)
        label = _clamp_words(re.sub(r"\s+(?:table|list)$", "", head, flags=re.I), 32)
        did = slug(noun + "s" if not noun.endswith("s") else noun, f"data{len(out)+1}")
        while did in ids:
            did += "-x"
        ids.add(did)
        fields = []
        for j, lbl in enumerate(s.fields):
            t = infer_type(lbl)
            if j == 0 and t == "category":
                t = "text"                                     # the first column identifies a record
            fields.append({"key": key_of(lbl), "label": lbl[:1].upper() + lbl[1:], "type": t,
                           **({"unit": "USD"} if t == "currency" else {"unit": "ms"} if t == "duration" else {})})
        out.append({"id": did, "label": label[:1].upper() + label[1:], "entity": noun, "fields": fields,
                    "required_columns": [f["key"] for f in fields], "slot": s.slot})
    ts = timeseries_requirement(req, out)
    if ts:
        out.append(ts)
    return out


_TEMPORAL = re.compile(r"\bover time\b|\btrends?\b|\bhistor(?:y|ical)\b|\btime[- ]series\b|\b(?:daily|weekly|monthly|hourly)\b", re.I)


def chart_measures(text: str) -> list[str]:
    """Measures a requested chart line names: 'Inference latency and token throughput charts over time'
    -> ['inference latency', 'token throughput']."""
    m = re.search(r"^(.*?)\b(?:charts?|graphs?|trends?|visuali[sz]ations?|plots?)\b", text.strip(), re.I)
    body = (m.group(1) if m else "").strip(" :,-")
    body = re.sub(r"^.*?:\s*", "", body)
    parts = [x.strip(" .,") for x in re.split(r",\s*(?:and\s+)?|\s+and\s+|\s*&\s*", body) if x.strip(" .,")]
    return [x.lower() for x in parts if 1 <= len(x.split()) <= 3 and infer_type(x) in NUMERIC][:3]


def timeseries_requirement(req, fixed: list[dict]) -> dict | None:
    """A requested chart 'over time' needs dated numeric data. When no brief dataset has a date AND a
    numeric field, define one from the measures the brief names (records are still written by the model,
    fictional and labelled). SENTINEL 2026-12-15: the model bound 'Latency & Throughput Trends' to a
    count of deployments because no dataset held latency or throughput over time."""
    for s in req.slots:
        if s.type != "chart" or not _TEMPORAL.search(s.text):
            continue
        if any(any(f["type"] == "date" for f in d["fields"]) and any(f["type"] in NUMERIC for f in d["fields"])
               for d in fixed):
            return None
        measures = chart_measures(s.text)
        if not measures:
            return None
        fields = [{"key": "date", "label": "Date", "type": "date"}]
        for mlabel in measures:
            t = infer_type(mlabel)
            fields.append({"key": key_of(mlabel), "label": mlabel[:1].upper() + mlabel[1:], "type": t,
                           **({"unit": "USD"} if t == "currency" else {"unit": "ms"} if t == "duration" else {})})
        label = _clamp_words(" & ".join(x.title() for x in measures), 32)
        return {"id": "metrics-timeline", "label": label, "entity": "measurement", "fields": fields,
                "required_series": [key_of(x) for x in measures], "slot": s.slot}
    return None


def build_app_plan_schema(req: "rq.Requirements", ar: "rq.AppRequirements") -> dict:
    fixed = required_datasets(req, ar)
    mode = {"type": "string", "enum": [ar.mode] if ar.mode else ["light", "dark"]}
    dens = {"type": "string", "enum": [ar.density] if ar.density else ["compact", "comfortable"]}
    field = {"type": "object", "properties": {"label": _STR, "type": {"type": "string", "enum": FIELD_TYPES}},
             "required": ["label", "type"]}
    ds = {"type": "object", "properties": {"label": _STR, "fields": {"type": "array", "items": field,
                                                                     "minItems": 3, "maxItems": 6}},
          "required": ["label", "fields"]}
    n_extra_max = 1 if fixed and len(fixed) < 3 else max(0, 3 - len(fixed))
    widget = {"type": "object", "properties": {"kind": {"type": "string", "enum": WIDGET_KINDS}, "title": _STR,
                                               "data": {"type": "integer", "enum": list(range(1, len(fixed) + n_extra_max + 1))}},
              "required": ["kind", "title", "data"]}
    view = {"type": "object", "properties": {"label": _STR, "title": _STR, "icon": {"type": "string", "enum": ICONS},
                                             "widgets": {"type": "array", "items": widget, "minItems": 1, "maxItems": 4}},
            "required": ["label", "title", "icon", "widgets"]}
    props = {"brand": _STR, "product": _STR, "accent": _STR, "mode": mode, "density": dens,
             "views": {"type": "array", "items": view, "minItems": 2, "maxItems": 5}}
    req_keys = ["brand", "product", "accent", "mode", "density", "views"]
    if n_extra_max:
        props["datasets"] = {"type": "array", "items": ds, "minItems": 0 if fixed else 1, "maxItems": n_extra_max}
        req_keys.insert(5, "datasets")
    return {"type": "object", "properties": props, "required": req_keys}


def requirements_block(req: "rq.Requirements", ar: "rq.AppRequirements") -> str:
    lines = ["REQUIRED BY THE BRIEF (the engine enforces these; plan for them):"]
    for s in req.slots:
        kind = APP_SLOT_TYPES.get(s.type, s.type)
        f = f" | fields: {', '.join(s.fields)}" if s.fields else ""
        lines.append(f"- {kind} widget: {s.text}{f}")
    if ar.metrics:
        lines.append("- supplied headline figures (shown verbatim by the engine; do not invent others): " +
                     "; ".join(f"{m.label} = {m.display}" for m in ar.metrics))
    for noun, n in ar.record_counts.items():
        lines.append(f"- {noun} records: exactly {n} fictional sample records")
    if ar.interactions:
        lines.append(f"- interactions: {', '.join(ar.interactions)}")
    if ar.mode:
        lines.append(f"- theme mode: {ar.mode}")
    lines.append("- no marketing hero, promotional call-to-action or marketing footer")
    fixed = required_datasets(req, ar)
    if fixed:
        lines.append("DATASETS THAT ALREADY EXIST (refer to them by number in 'data'):")
        for i, d in enumerate(fixed):
            lines.append(f"  {i+1}: {d['label']} ({', '.join(f['key'] + ':' + f['type'] for f in d['fields'])})")
        lines.append(f"Extra datasets you add are numbered from {len(fixed) + 1}.")
    return "\n".join(lines)


def validate_app_plan(raw: dict, req: "rq.Requirements", ar: "rq.AppRequirements") -> dict:
    if not isinstance(raw, dict):
        raise ComposeError("plan is not an object.")
    notes: list[str] = []
    brand = _s(raw, "brand", 32, "brand", clamp=True)
    product = _s(raw, "product", 70, "product", clamp=True) if raw.get("product") else ""
    mode = ar.mode or (raw.get("mode") if raw.get("mode") in ("light", "dark") else "light")
    density = ar.density or (raw.get("density") if raw.get("density") in ("compact", "comfortable") else "compact")
    theme = app_theme(raw.get("accent"), mode, density, notes)

    # ---- datasets: the brief's (deterministic) first, then the model's extras
    dss = required_datasets(req, ar)
    seen = {d["id"] for d in dss}
    for i, d in enumerate(raw.get("datasets") or []):
        if not isinstance(d, dict):
            continue
        label = _clamp_words(str(d.get("label") or f"Data {i+1}").strip(), 32)
        did = slug(label, f"data{len(dss)+1}")
        while did in seen:
            did += "-x"
        fields, keys = [], set()
        for j, f in enumerate(d.get("fields") or []):
            if not isinstance(f, dict) or not str(f.get("label", "")).strip():
                continue
            flabel = _clamp_words(str(f["label"]).strip(), 28)
            k = key_of(flabel, f"f{j+1}")
            if k in keys:
                continue
            keys.add(k)
            mt = f.get("type") if f.get("type") in FIELD_TYPES else "text"
            it = infer_type(flabel)
            typ = it if it != "text" and mt in ("text", "number", "category") and it != mt else mt
            if typ != mt:
                notes.append(f"dataset {did}.{k}: type {mt!r} -> {typ!r} (from the field name)")
            fields.append({"key": k, "label": flabel[:1].upper() + flabel[1:], "type": typ,
                           **({"unit": "USD"} if typ == "currency" else {"unit": "ms"} if typ == "duration" else {})})
        if len(fields) < 2:
            notes.append(f"extra dataset {label!r} has < 2 usable fields -> dropped")
            dss.append(None)                                   # keep numbering stable for widget refs
            continue
        # Data honesty: an extra dataset that restates the brief's SUPPLIED figures would make the model
        # invent aggregate records (Demo A attempt 2) -> rejected. A near-duplicate of a brief-defined
        # dataset is merged into it (its widgets are rebound), not generated twice.
        supplied = [_tok(m.label) for m in ar.metrics]
        restated = sum(f["type"] in NUMERIC and any(_similar(_tok(f["label"]), sk) for sk in supplied) for f in fields)
        if supplied and restated * 2 >= len(fields):
            notes.append(f"extra dataset {label!r} restates supplied headline figures -> rejected (would invent aggregates)")
            dss.append(None)
            continue
        dup = next((r for r in dss if r and (r.get("required_columns") or r.get("required_series")) and
                    sum(any(_similar(_tok(f["label"]), _tok(g["label"])) for g in r["fields"]) for f in fields) * 2 >= len(fields)), None)
        if dup:
            notes.append(f"extra dataset {label!r} duplicates brief dataset {dup['id']!r} -> merged")
            dss.append(dup)
            continue
        seen.add(did)
        words = re.sub(r"\b(?:data|records?|metrics|history|log)\b", " ", label.lower()).split()
        dss.append({"id": did, "label": label[:1].upper() + label[1:],
                    "entity": rq._singular(words[-1]) if words else "record", "fields": fields})
    numbered = list(dss)
    dss = list({id(d): d for d in dss if d}.values())
    if not dss:
        raise ComposeError("the plan must define at least one dataset with 2+ fields.")
    for d in dss:
        n = ar.record_counts.get(d["entity"]) or next((v for k, v in ar.record_counts.items()
                                                      if k in d["label"].lower() or k in d["id"]), None)
        d["count"] = n or DEFAULT_RECORDS

    # ---- views + widgets (dataset by number)
    def ds_ref(n, kind):
        d = numbered[n - 1] if isinstance(n, int) and 1 <= n <= len(numbered) else None
        if d is not None and kind == "chart" and not any(f["type"] in GROUPABLE for f in d["fields"]):
            notes.append(f"chart on {d['id']!r} (nothing to group by) -> rebound to a dataset with categories/dates")
            d = None
        if d is None:
            pref = [x for x in dss if any(f["type"] in ("date", "category", "status") for f in x["fields"])]
            d = (pref or dss)[0] if kind == "chart" else dss[0]
        return d["id"]
    views, vseen = [], set()
    for i, v in enumerate(raw.get("views") or []):
        if not isinstance(v, dict):
            continue
        raw_label = str(v.get("label") or v.get("title") or f"View {i+1}").strip()
        label = nav_label(raw_label)
        # id derivation is part of the recorded-run contract (replay, refine <widget-id>): keep it stable
        vid = slug(_clamp_words(raw_label, 20), f"view{i+1}")
        while vid in vseen:
            vid += "-x"
        vseen.add(vid)
        widgets = []
        for j, w in enumerate(v.get("widgets") or []):
            if not isinstance(w, dict) or w.get("kind") not in WIDGET_KINDS:
                continue
            widgets.append({"kind": w["kind"], "id": f"{vid}-{w['kind']}-{j+1}",
                            "title": _clamp_words(str(w.get("title") or w["kind"].title()).strip(), 48),
                            "dataset": ds_ref(w.get("data"), w["kind"])})
        if not widgets:
            notes.append(f"view {vid!r} had no valid widgets -> dropped")
            continue
        views.append({"id": vid, "label": label, "title": _clamp_words(str(v.get("title") or label).strip(), 48),
                      "description": "", "icon": v.get("icon") if v.get("icon") in ICONS else "grid",
                      "widgets": widgets})
    if not views:
        raise ComposeError("the plan must define at least one view with widgets.")

    # ---- every required widget must exist (synthesized from the brief's words when missing, 0 tokens)
    for s in req.slots:
        kind = APP_SLOT_TYPES[s.type]
        if any(w["kind"] == kind for v in views for w in v["widgets"]):
            continue
        title = _clamp_words(_head(s.text), 48)
        if kind in ("kpis", "chart"):
            views[0]["widgets"].insert(0 if kind == "kpis" else len(views[0]["widgets"]),
                                       {"kind": kind, "id": f"{views[0]['id']}-{kind}-req{s.slot}", "title": title,
                                        "dataset": ds_ref(None, kind)})
        else:
            vid = slug(title, f"req{s.slot}")
            while vid in {v["id"] for v in views}:
                vid += "-x"
            views.append({"id": vid, "label": _clamp_words(title, 20), "title": title, "description": "",
                          "icon": "table" if kind == "table" else "form",
                          "widgets": [{"kind": kind, "id": f"{vid}-{kind}-1", "title": title, "dataset": dss[0]["id"]}]})
        notes.append(f"required {kind} widget (brief slot {s.slot}: {s.text!r}) missing from plan -> added")
    ts = next((d for d in dss if d.get("required_series")), None)
    if ts:
        for v in views:
            for w in v["widgets"]:
                d = next(x for x in dss if x["id"] == w["dataset"])
                has_ts = any(f["type"] == "date" for f in d["fields"]) and any(f["type"] in NUMERIC for f in d["fields"])
                if w["kind"] == "chart" and not has_ts and d["id"] != ts["id"]:
                    notes.append(f"chart {w['id']} ({w['title']!r}) needs measures over time -> bound to {ts['id']!r}")
                    w["dataset"] = ts["id"]
    # each brief-defined dataset is shown by a table bound to it
    req_ids = {d["id"] for d in dss if d.get("required_columns")}
    for d in dss:
        if d.get("required_columns") and not any(w["kind"] == "table" and w["dataset"] == d["id"]
                                                 for v in views for w in v["widgets"]):
            host = next((w for v in views for w in v["widgets"] if w["kind"] == "table" and w["dataset"] not in req_ids), None)
            if host is None:
                # two tables on the same required dataset: rebind the later one
                seen_t = set()
                for v in views:
                    for w in v["widgets"]:
                        if w["kind"] == "table":
                            if w["dataset"] in seen_t and host is None:
                                host = w
                            seen_t.add(w["dataset"])
            if host is not None:
                notes.append(f"table {host['id']} rebound to required dataset {d['id']!r}")
                host["dataset"] = d["id"]
            else:
                vid = slug(d["label"], d["id"])
                while vid in {v["id"] for v in views}:
                    vid += "-x"
                views.append({"id": vid, "label": _clamp_words(d["label"], 20), "title": d["label"], "description": "",
                              "icon": "table", "widgets": [{"kind": "table", "id": f"{vid}-table-1", "title": d["label"],
                                                            "dataset": d["id"]}]})
                notes.append(f"required dataset {d['id']!r} had no table -> added view {vid!r}")
    # supplied figures need a KPI widget even if the brief had no numbered metrics section
    if ar.metrics and not any(w["kind"] == "kpis" for v in views for w in v["widgets"]):
        views[0]["widgets"].insert(0, {"kind": "kpis", "id": f"{views[0]['id']}-kpis-0", "title": "Key figures",
                                       "dataset": dss[0]["id"]})
        notes.append("brief supplies headline figures -> added a KPI widget to the first view")
    # at most one KPI strip per view, and KPI strips first
    for v in views:
        k = [w for w in v["widgets"] if w["kind"] == "kpis"]
        if len(k) > 1:
            notes.append(f"view {v['id']}: merged {len(k)} KPI widgets into one")
        v["widgets"] = (k[:1] + [w for w in v["widgets"] if w["kind"] != "kpis"])[:5]
    # datasets nothing shows are not generated (saves a records call)
    used = {w["dataset"] for v in views for w in v["widgets"] if w["kind"] in ("chart", "table")} | req_ids
    used |= {w["dataset"] for v in views for w in v["widgets"] if w["kind"] == "kpis" and not ar.metrics}
    for d in [d for d in dss if d["id"] not in used]:
        notes.append(f"dataset {d['id']!r} is not shown by any widget -> not generated")
    dss = [d for d in dss if d["id"] in used] or dss[:1]
    for v in views:
        for w in v["widgets"]:
            if w["dataset"] not in {d["id"] for d in dss}:
                w["dataset"] = dss[0]["id"]            # forms / supplied KPIs: dataset only gives context
    if len(views) < 2:
        raise ComposeError("an application needs at least two navigable views.")
    return {"brand": brand, "product": product, "theme": theme, "datasets": dss, "views": views[:5],
            "normalized": notes}


# ------------------------------------------------------------------------------------------- data
DATA_SYSTEM = (
    "You write realistic, clearly FICTIONAL example records for a business application's sample data. "
    "Return ONLY JSON. Use plausible, varied values that fit the domain; short text; numbers as plain numbers "
    "without symbols or thousands separators; dates as YYYY-MM-DD within 2026; status values as short words "
    "(for example Active, Pending, On hold, Delayed). When a category or status field separates kinds of "
    "record (income vs expense, production vs staging), include several records of each kind. Never use "
    "real company or person names.")


def _ref_enum(f: dict, done: list[dict]) -> list[str] | None:
    """Field values that must come from an EARLIER dataset (e.g. orders.supplier -> suppliers' names)."""
    k = rq._singular(f["key"].split("_")[0])
    for d in done:
        if k == d["entity"] or k == rq._singular(d["id"]):
            name = d["fields"][0]["key"]
            vals = [str(r.get(name)) for r in d["records"] if r.get(name) not in (None, "")]
            return sorted(set(vals)) or None
    return None


def build_data_schema(ds: dict, done: list[dict]) -> dict:
    """COLUMNAR records: one fixed-length typed array per field. Keys are written once instead of once per
    record (Demo B attempt 1: object records cost ~130 tokens each and 10 did not fit the cap)."""
    n = ds["count"]
    props = {}
    for f in ds["fields"]:
        if f["type"] in NUMERIC:
            item = {"type": "number"}
        else:
            ref = _ref_enum(f, done)
            item = {"type": "string", "enum": ref} if ref else {"type": "string"}
        props[f["key"]] = {"type": "array", "items": item, "minItems": n, "maxItems": n}
    return {"type": "object", "properties": props, "required": list(props)}


def _rows(raw, ds: dict):
    """Accept columnar output (current) or a list of record objects (runs recorded before the change)."""
    if isinstance(raw, dict) and isinstance(raw.get("records"), list):
        return raw["records"]
    if isinstance(raw, dict) and all(isinstance(raw.get(f["key"]), list) for f in ds["fields"]):
        cols = [raw[f["key"]] for f in ds["fields"]]
        if len({len(c) for c in cols}) != 1:
            raise ComposeError(f"dataset {ds['id']}: columns have different lengths {[len(c) for c in cols]}.")
        return [{f["key"]: col[i] for f, col in zip(ds["fields"], cols)} for i in range(len(cols[0]))]
    return None


def validate_records(raw: dict, ds: dict, notes: list) -> list[dict]:
    recs = _rows(raw, ds)
    if not isinstance(recs, list) or len(recs) < min(3, ds["count"]):
        raise ComposeError(f"dataset {ds['id']}: expected {ds['count']} records.")
    if len(recs) != ds["count"]:
        raise ComposeError(f"dataset {ds['id']}: the brief requires exactly {ds['count']} records (got {len(recs)}).")
    out = []
    for i, r in enumerate(recs):
        if not isinstance(r, dict):
            raise ComposeError(f"dataset {ds['id']}: record {i} is not an object.")
        row = {}
        for f in ds["fields"]:
            v = r.get(f["key"])
            if f["type"] in NUMERIC:
                if isinstance(v, str):
                    try:
                        v = float(re.sub(r"[^0-9.-]", "", v))
                    except ValueError:
                        v = None
                if not isinstance(v, (int, float)):
                    raise ComposeError(f"dataset {ds['id']}: record {i} field {f['key']} must be a number.")
                v = int(v) if float(v).is_integer() else round(float(v), 2)
            elif f["type"] == "date":
                m = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", str(v or ""))
                if not m:
                    raise ComposeError(f"dataset {ds['id']}: record {i} field {f['key']} must be YYYY-MM-DD.")
                y, mo, d = int(m.group(1)), min(12, max(1, int(m.group(2)))), min(28, max(1, int(m.group(3))))
                v = f"{y:04d}-{mo:02d}-{d:02d}"
            else:
                v = _clamp_words(str(v or "").strip(), 40) or "—"
            row[f["key"]] = v
        out.append(row)
    # the first text column identifies a record: keep it unique (deterministic suffix, logged)
    key = ds["fields"][0]["key"]
    if ds["fields"][0]["type"] == "text":
        seen = {}
        for row in out:
            v = str(row[key]); seen[v] = seen.get(v, 0) + 1
            if seen[v] > 1:
                row[key] = f"{v} {seen[v]}"
                notes.append(f"dataset {ds['id']}: duplicate {key} {v!r} -> {row[key]!r}")
    return out


# ------------------------------------------------------------------------------------------- views
VIEW_SYSTEM = (
    "You configure the widgets of ONE screen of a business application. You do NOT write code. Return ONLY "
    "JSON. Choose chart types that suit the data (line for values over dates, bar for comparing categories, "
    "donut for a part-to-whole with few categories), useful table columns and table features, and practical "
    "form fields with sensible validation. Keep titles short and specific.")


def _keys(ds: dict, types: set[str] | None = None) -> list[str]:
    return [f["key"] for f in ds["fields"] if types is None or f["type"] in types]


def series_options(ds: dict) -> list[str]:
    """Fields a chart may be split by: category/status with 2-4 distinct values in the actual data."""
    out = []
    for f in ds["fields"]:
        if f["type"] in ("category", "status"):
            vals = {str(r.get(f["key"])) for r in ds.get("records", []) if r.get(f["key"]) not in (None, "")}
            if 2 <= len(vals) <= 4:
                out.append(f["key"])
    return out


def where_options(ds: dict) -> list[str]:
    """'field=value' choices for a derived KPI's record filter — only values present in the data."""
    out = []
    for f in ds["fields"]:
        if f["type"] in ("category", "status"):
            vals = sorted({str(r.get(f["key"])) for r in ds.get("records", []) if r.get(f["key"]) not in (None, "")})
            if 2 <= len(vals) <= 8:
                out += [f"{f['key']}={v}" for v in vals]
    return out[:16]


def widget_schema(w: dict, ds: dict, form_fields: list[str] | None, supplied_kpis: bool) -> dict | None:
    S = lambda **p: {"type": "object", "properties": p, "required": list(p)}  # noqa: E731
    if w["kind"] == "kpis":
        if supplied_kpis:
            return None                                  # supplied figures: deterministic, no tokens
        nums = _keys(ds, NUMERIC) or ["none"]
        return {"type": "object", "properties": {"items": {"type": "array", "minItems": 2, "maxItems": 4, "items": S(
            label=_STR, op={"type": "string", "enum": ["count", "sum", "avg", "max"]},
            field={"type": "string", "enum": nums + ["none"]},
            where={"type": "string", "enum": ["none"] + where_options(ds)})}}, "required": ["items"]}
    if w["kind"] == "chart":
        xs = _keys(ds, GROUPABLE) or _keys(ds)[:1]
        ys = _keys(ds, NUMERIC) + ["count"]
        return S(title=_STR, chart={"type": "string", "enum": CHARTS}, x={"type": "string", "enum": xs},
                 y={"type": "string", "enum": ys}, agg={"type": "string", "enum": AGGS},
                 series={"type": "string", "enum": ["none"] + series_options(ds)})
    if w["kind"] == "table":
        keys = _keys(ds)
        return S(title=_STR, columns={"type": "array", "items": {"type": "string", "enum": keys}, "minItems": 2,
                                      "maxItems": len(keys)},
                 filters={"type": "array", "items": {"type": "string", "enum": (_keys(ds, {"category", "status"}) or ["none"])},
                          "maxItems": 3},
                 search={"type": "boolean"}, pageSize={"type": "integer", "enum": PAGE_SIZES},
                 selectable={"type": "boolean"}, exportCsv={"type": "boolean"}, detail={"type": "boolean"})
    if w["kind"] == "form":
        fdef = {"type": "object", "properties": {"type": {"type": "string", "enum": FORM_TYPES},
                                                 "required": {"type": "boolean"}, "min": {"type": "number"},
                                                 "max": {"type": "number"},
                                                 "options": {"type": "array", "items": _STR, "maxItems": 6}},
                "required": ["type", "required"]}
        if form_fields:
            fields = {"type": "object", "properties": {key_of(f): fdef for f in form_fields},
                      "required": [key_of(f) for f in form_fields]}
        else:
            fields = {"type": "array", "minItems": 2, "maxItems": 7,
                      "items": {**fdef, "properties": {"label": _STR, **fdef["properties"]},
                                "required": ["label", "type", "required"]}}
        return S(title=_STR, submitLabel=_STR, presentation={"type": "string", "enum": ["dialog", "inline"]},
                 fields=fields)
    return None


def build_view_schema(view: dict, dsmap: dict, req: "rq.Requirements", ar: "rq.AppRequirements") -> dict:
    form_req = next((s.fields for s in req.slots if s.type == "form" and s.fields), None)
    props = {"description": _STR}
    for w in view["widgets"]:
        sch = widget_schema(w, dsmap[w["dataset"]], form_req if w["kind"] == "form" else None, bool(ar.metrics))
        if sch:
            props[w["id"]] = sch
    return {"type": "object", "properties": props, "required": list(props)}


def _opt_binding(label: str, dss: list[dict]) -> dict | None:
    """A form field named like a shared dataset's entity or field takes its options from that data, so a
    supplier picked in a form is always one of the suppliers shown in the table."""
    k = key_of(label)
    for d in dss:
        if rq._singular(k) in (d["entity"], rq._singular(d["id"])):
            first = d["fields"][0]
            return {"dataset": d["id"], "field": first["key"]}
    for d in dss:
        for f in d["fields"]:
            if f["key"] == k and f["type"] in ("category", "status"):
                return {"dataset": d["id"], "field": f["key"]}
    return None


_PERIOD = re.compile(r"\b(?:monthly|quarterly|annual(?:i[sz]ed)?|yearly|weekly|daily|ytd|mtd|year[- ]to[- ]date|"
                     r"month[- ]to[- ]date|this (?:month|quarter|year)|q[1-4])\b", re.I)
_CLAIM = re.compile(r"\b(?:net|profit|margin|growth|change|delta|variance|forecast|projected|roi|yoy|mom|trend|"
                    r"rate|ratio|percent(?:age)?|burn)\b", re.I)


def kpi_matches_data(it: dict, ds: dict) -> bool:
    toks = {rq._singular(t) for t in re.findall(r"[a-z0-9]+", it["label"].lower())}
    dv = it.get("derive") or {}
    if dv.get("op") == "count":
        names = {ds.get("entity", ""), rq._singular(ds["id"])} | {rq._singular(t) for t in re.findall(r"[a-z]+", ds.get("label", "").lower())}
        return bool(toks & (names | {"count", "number", "total"}))
    f = next((f for f in ds["fields"] if f["key"] == dv.get("field")), None)
    ok = {rq._singular(t) for t in re.findall(r"[a-z0-9]+", f.get("label", f["key"]).lower())} if f else set()
    if dv.get("where"):                       # "Total revenue" filtered to type = Income names what it measures
        ok |= {rq._singular(t) for t in re.findall(r"[a-z0-9]+", str(dv["where"].get("equals", "")).lower())}
    ok |= {x for t in list(ok) for x in _SYN.get(t, set())}
    return bool(f) and bool(toks & ok)


def honest_kpis(items: list[dict], wid: str, notes: list, ds: dict | None = None) -> list[dict]:
    """A derived KPI is a plain count / sum / average / max over sample records. Its label may not claim a
    period ("Monthly revenue" for an all-time total) or a calculation that was not done ("Net profit" for
    a sum of income; growth, margin, rate...). Period words are removed; unsupported claims are dropped."""
    out = []
    for it in items:
        lbl = it["label"]
        if _CLAIM.search(lbl):
            notes.append(f"{wid}: KPI {lbl!r} claims a calculation the data does not perform -> dropped")
            continue
        clean = re.sub(r"\s{2,}", " ", _PERIOD.sub("", lbl)).strip(" -:")
        if clean != lbl:
            notes.append(f"{wid}: KPI {lbl!r} implied a period it does not measure -> {clean!r}")
            it = {**it, "label": clean[:1].upper() + clean[1:] if clean else lbl}
        if ds is not None and not kpi_matches_data(it, ds):
            dv = it.get("derive") or {}
            f = next((f for f in ds["fields"] if f["key"] == dv.get("field")), None)
            op = {"sum": "Total", "avg": "Average", "max": "Highest", "min": "Lowest"}.get(dv.get("op"), "")
            new = (f"{op} {f.get('label', f['key']).lower()}" if f else f"{ds.get('entity', 'record').capitalize()}s").strip()
            if dv.get("where"):
                new += f" ({dv['where']['equals']})"
            notes.append(f"{wid}: KPI {it['label']!r} does not name what it measures -> {new!r}")
            it = {**it, "label": new[:1].upper() + new[1:]}
        if any(o["label"].lower() == it["label"].lower() for o in out):
            continue
        out.append(it)
    return out


def configure_widget(w: dict, raw: dict | None, ds: dict, dss: list[dict], req, ar, notes: list) -> dict:
    """Validate one widget's model configuration and apply the brief's deterministic requirements."""
    raw = raw if isinstance(raw, dict) else {}
    title = _clamp_words(str(raw.get("title") or w["title"]).strip(), 48) or w["title"]
    if w["kind"] == "kpis":
        if ar.metrics:
            items = []
            for i, m in enumerate(ar.metrics):
                tone = "warn" if re.search(r"\b(risk|overdue|late|fail|error|incident|alert|breach)", m.label.lower()) else None
                items.append({"id": f"k{i+1}", "label": m.label, "source": "supplied", "display": m.display,
                              "value": m.value, "format": m.format, **({"unit": m.unit} if m.unit else {}),
                              **({"tone": tone} if tone else {})})
            return {"kind": "kpis", "id": w["id"], "title": w["title"], "items": items}
        items = []
        for i, it in enumerate(raw.get("items") or []):
            if not isinstance(it, dict):
                continue
            op = it.get("op") if it.get("op") in ("count", "sum", "avg", "max") else "count"
            fld = it.get("field") if it.get("field") in _keys(ds, NUMERIC) else None
            if op != "count" and not fld:
                op = "count"
            f = next((x for x in ds["fields"] if x["key"] == fld), None)
            fmt = {"currency": "currency", "percent": "percent", "duration": "duration-ms"}.get(f["type"] if f else "", "number")
            if f and f["type"] == "duration" and f.get("unit") == "s":
                fmt = "duration-s"
            where = it.get("where") if it.get("where") in where_options(ds) else None
            wh = {"where": {"field": where.split("=", 1)[0], "equals": where.split("=", 1)[1]}} if where else {}
            items.append({"id": f"k{i+1}", "label": _clamp_words(str(it.get("label") or ds["label"]).strip(), 32),
                          "source": "derived", "format": fmt, **({"unit": f["unit"]} if f and f.get("unit") and fmt == "currency" else {}),
                          "derive": {"dataset": ds["id"], "op": op, **({"field": fld} if fld and op != "count" else {}), **wh}})
        items = honest_kpis(items, w["id"], notes, ds)
        if len(items) < 2:
            items = [{"id": "k1", "label": f"{ds['label']}", "source": "derived", "format": "number",
                      "derive": {"dataset": ds["id"], "op": "count"}}]
            nums = [f for f in ds["fields"] if f["type"] in NUMERIC]
            if nums:
                f = nums[0]
                items.append({"id": "k2", "label": f"Total {f['label'].lower()}", "source": "derived",
                              "format": "currency" if f["type"] == "currency" else "number",
                              **({"unit": f["unit"]} if f["type"] == "currency" else {}),
                              "derive": {"dataset": ds["id"], "op": "sum", "field": f["key"]}})
            notes.append(f"{w['id']}: KPI items incomplete -> derived count/total from {ds['id']}")
        return {"kind": "kpis", "id": w["id"], "title": w["title"], "items": items[:4]}
    if w["kind"] == "chart":
        xs, ys = _keys(ds, GROUPABLE), _keys(ds, NUMERIC)
        x = raw.get("x") if raw.get("x") in xs else (xs[0] if xs else ds["fields"][0]["key"])
        y = raw.get("y") if raw.get("y") in ys else None
        agg = raw.get("agg") if raw.get("agg") in AGGS else ("sum" if y else "count")
        if not y:
            agg = "count"
        if agg == "count":
            y = None
        yf = next((f for f in ds["fields"] if f["key"] == y), None)
        if yf and agg == "sum" and is_rate(yf):
            agg = "avg"; notes.append(f"{w['id']}: {yf['label']} is a rate/level -> averaged, not summed")
        xf = next(f for f in ds["fields"] if f["key"] == x)
        chart = raw.get("chart") if raw.get("chart") in CHARTS else "bar"
        if xf["type"] == "date" and chart == "donut":
            chart = "line"; notes.append(f"{w['id']}: donut over dates -> line")
        if xf["type"] != "date" and chart == "line":
            chart = "bar"; notes.append(f"{w['id']}: line over categories -> bar")
        if chart == "donut" and agg == "avg":
            chart = "bar"; notes.append(f"{w['id']}: donut of averages -> bar (parts of a whole must add up)")
        series = raw.get("series") if raw.get("series") in series_options(ds) and raw.get("series") != x else None
        if series and chart == "donut":
            series = None
        if not series and re.search(r"\bvs\.?\b|\bversus\b|\band\b", title.lower()):
            # a title promising two measures ("Revenue vs Expenses") must show them: split by the field whose
            # values are named in the title, else drop the promise from the title
            for k in series_options(ds):
                vals = {str(r.get(k)).lower() for r in ds.get("records", [])}
                if chart != "donut" and k != x and sum(1 for v in vals if v and v in title.lower()) >= 1:
                    series = k; notes.append(f"{w['id']}: title {title!r} compares groups -> split by {k!r}"); break
        return {"kind": "chart", "id": w["id"], "title": title, "chart": chart, "dataset": ds["id"], "x": x,
                **({"y": y} if y else {}), "agg": agg, **({"series": series} if series else {})}
    if w["kind"] == "table":
        keys = _keys(ds)
        cols = [c for c in (raw.get("columns") or []) if c in keys]
        cols = list(dict.fromkeys(cols))
        for k in ds.get("required_columns", []):
            if k not in cols:
                cols.append(k); notes.append(f"{w['id']}: required column {k!r} restored")
        if keys[0] not in cols:
            cols.insert(0, keys[0])
        if len(cols) < 2:
            cols = keys[:6]
        else:
            cols = [k for k in keys if k in cols]                      # dataset order (identifier first)
        n = len(ds["records"]) if ds.get("records") else ds["count"]
        ps = raw.get("pageSize") if raw.get("pageSize") in PAGE_SIZES else 10
        if "pagination" in ar.interactions and (ps == 0 or ps >= n) and n > 5:
            ps = 5; notes.append(f"{w['id']}: brief asks for pagination -> 5 rows per page")
        if ps >= n:
            ps = 0                                                   # nothing to paginate
        cfg = {"kind": "table", "id": w["id"], "title": title, "dataset": ds["id"], "columns": cols,
               "search": bool(raw.get("search", True)) or "search" in ar.interactions or "filter" in ar.interactions,
               "pageSize": ps, "selectable": bool(raw.get("selectable")) or "selection" in ar.interactions,
               "exportCsv": bool(raw.get("exportCsv")) or "csv" in ar.interactions, "detail": bool(raw.get("detail", True))}
        cfg["_filters"] = [f for f in (raw.get("filters") or []) if f in _keys(ds, {"category", "status"})]
        return cfg
    if w["kind"] == "form":
        fin = raw.get("fields")
        fields, names = [], set()
        if isinstance(fin, dict):
            req_fields = next((s.fields for s in req.slots if s.type == "form" and s.fields), [])
            items = [(lbl, fin.get(key_of(lbl)) or {}) for lbl in req_fields]
        else:
            items = [(str(f.get("label") or ""), f) for f in (fin or []) if isinstance(f, dict)]
        for i, (label, f) in enumerate(items):
            label = _clamp_words(label.strip(), 36)
            if not label:
                continue
            name = key_of(label, f"f{i+1}")
            if name in names:
                continue
            names.add(name)
            t = f.get("type") if f.get("type") in FORM_TYPES else "text"
            fd = {"name": name, "label": label[:1].upper() + label[1:], "type": t, "required": bool(f.get("required"))}
            bind = _opt_binding(label, dss)
            if bind and t in ("text", "select"):
                fd["type"] = "select"; fd["optionsFrom"] = bind
                if t != "select" or f.get("options"):
                    notes.append(f"{w['id']}.{name}: options bound to shared data {bind['dataset']}.{bind['field']}")
            elif t == "select":
                opts = list(dict.fromkeys(_clamp_words(str(o).strip(), 32) for o in (f.get("options") or []) if str(o).strip()))[:6]
                if len(opts) < 2 and re.search(r"\bpriority\b", name):
                    opts = ["Low", "Medium", "High", "Urgent"]; notes.append(f"{w['id']}.{name}: priority options -> Low/Medium/High/Urgent")
                if len(opts) < 2:
                    fd["type"] = "text"
                else:
                    fd["options"] = opts
            elif t == "text" and re.search(r"\bpriority\b", name):
                fd["type"] = "select"; fd["options"] = ["Low", "Medium", "High", "Urgent"]
                notes.append(f"{w['id']}.{name}: priority as a select (Low/Medium/High/Urgent)")
            low = label.lower()
            if re.search(r"\b(?:quantity|qty|amount|count|units|budget|cost|price|replicas|tokens)\b", low) and fd["type"] == "text":
                fd["type"] = "number"; notes.append(f"{w['id']}.{name}: text -> number (numeric field)")
            if re.search(r"\bnotes?\b|\bcomments?\b|\breason\b|\bjustification\b", low) and fd["type"] == "text":
                fd["type"] = "textarea"
            if fd["type"] == "number":
                mn, mx = f.get("min"), f.get("max")
                if isinstance(mn, (int, float)):
                    fd["min"] = mn
                elif re.search(r"quantity|qty|units|count|replicas|tokens", low):
                    fd["min"] = 1
                if isinstance(mx, (int, float)) and (not isinstance(fd.get("min"), (int, float)) or mx > fd["min"]):
                    fd["max"] = mx
            fields.append(fd)
        req_names = [key_of(l) for l in next((s.fields for s in req.slots if s.type == "form" and s.fields), [])]
        for rn in req_names:                                         # required form fields always present
            if rn not in names:
                fields.append({"name": rn, "label": rn.replace("_", " ").capitalize(), "type": "text", "required": True})
                notes.append(f"{w['id']}: required form field {rn!r} restored")
        if "validation" in ar.interactions and not any(f["required"] for f in fields):
            for f in fields:
                if f["type"] != "textarea":
                    f["required"] = True
            notes.append(f"{w['id']}: brief asks to validate required fields -> non-notes fields required")
        if len(fields) < 2:
            raise ComposeError(f"{w['id']}: a form needs at least two fields.")
        return {"kind": "form", "id": w["id"], "title": title,
                "submitLabel": _clamp_words(str(raw.get("submitLabel") or "Submit").strip(), 28) or "Submit",
                "presentation": raw.get("presentation") if raw.get("presentation") in ("dialog", "inline") else "inline",
                "fields": fields[:8]}
    raise ComposeError(f"unknown widget kind {w['kind']!r}")


def finalize_view(view: dict, widgets: list[dict], dsmap: dict, ar, notes: list) -> dict:
    """View-level, cross-widget filters: requested table filters + the brief's filter/date-range asks,
    always over ONE dataset (the view's table dataset, else its first charted dataset)."""
    out = {k: view[k] for k in ("id", "label", "title", "icon")}
    if view.get("description"):
        out["description"] = view["description"]
    target = next((w for w in widgets if w["kind"] == "table"), None) or next((w for w in widgets if w["kind"] == "chart"), None)
    fields: list[str] = []
    for w in widgets:
        fields += w.pop("_filters", []) if w["kind"] == "table" else []
    if target:
        ds = dsmap[target["dataset"]]
        cats = _keys(ds, {"category", "status"})
        fields = [f for f in dict.fromkeys(fields) if f in cats]
        if not fields and ("filter" in ar.interactions or any(w["kind"] == "chart" for w in widgets)) and cats:
            fields = cats[:2]
            notes.append(f"view {view['id']}: filters -> {fields} (brief asks for filtering / charts share data)")
        dates = _keys(ds, {"date"})
        date_field = dates[0] if dates and ("date-filter" in ar.interactions or any(
            w["kind"] == "chart" and w.get("x") in dates for w in widgets) or "filter" in ar.interactions) else None
        if fields or date_field:
            out["filters"] = {"dataset": ds["id"], "fields": fields[:3], **({"dateField": date_field} if date_field else {})}
    out["widgets"] = widgets
    return out


def ensure_analytics(spec: dict, notes: list) -> None:
    """Design rule: an application with chartable shared data shows at least one chart on its first view
    (dashboards pair headline figures with analytics). Deterministic, logged; never invents data."""
    if any(w["kind"] == "chart" for v in spec["views"] for w in v["widgets"]):
        return
    for ds in spec["datasets"]:
        cats, nums = _keys(ds, {"category", "status"}), _keys(ds, NUMERIC)
        dates = _keys(ds, {"date"})
        if cats or dates:
            x = dates[0] if dates else cats[0]
            w = {"kind": "chart", "id": f"{spec['views'][0]['id']}-chart-auto", "dataset": ds["id"], "x": x,
                 "chart": "line" if dates else "bar", "agg": "sum" if nums else "count",
                 "title": f"{ds['label']} by {next(f['label'] for f in ds['fields'] if f['key'] == x).lower()}"}
            if nums:
                w["y"] = nums[0]
                w["title"] = f"{next(f['label'] for f in ds['fields'] if f['key'] == nums[0])} by " \
                             f"{next(f['label'] for f in ds['fields'] if f['key'] == x).lower()}"
            v0 = spec["views"][0]
            k = 1 if v0["widgets"] and v0["widgets"][0]["kind"] == "kpis" else 0
            v0["widgets"].insert(k, w)
            notes.append(f"design rule: no chart planned -> added {w['chart']} chart '{w['title']}' to {v0['id']}")
            return


_FILLER = {"screen", "view", "page", "dashboard", "configuration", "management", "overview", "entry", "panel",
           "section", "module", "interface", "application", "app", "for", "and", "the", "of", "a", "an", "to", "with",
           "enterprise", "intelligence", "main", "this", "your"}


def informative(desc: str, context: list[str]) -> bool:
    """A view description must add something beyond its title / label / brand (no 'X Management Screen')."""
    words = {rq._singular(w) for w in re.findall(r"[a-z0-9]+", (desc or "").lower())}
    known = {rq._singular(w) for c in context for w in re.findall(r"[a-z0-9]+", (c or "").lower())} | _FILLER
    return len(words - known) >= 2


def cap_samples(plan: dict, ar, notes: list) -> None:
    """A SAMPLE cannot exceed its population: when a supplied total (e.g. Total spend: $248,500 for all
    24 suppliers) measures the same quantity as a sample field (spend), the fictional sample is scaled
    proportionally to at most its share of the population (2 x n/N of the total when N is supplied, else
    the total). Deterministic, logged; relative proportions and record order are kept."""
    for d in plan["datasets"]:
        n = len(d.get("records") or [])
        for f in d["fields"]:
            if f["type"] not in ("currency", "number"):
                continue
            m = next((m for m in ar.metrics if m.format in ("currency", "number") and
                      _similar(_tok(m.label), _tok(f["label"])) and m.value > 0 and
                      not _similar(_tok(m.label), {d["entity"]})), None)
            if not m:
                continue
            pop = next((x.value for x in ar.metrics if x.format == "number" and d["entity"] in _tok(x.label)
                        and x.value >= n), None)
            cap = m.value * min(1.0, 2.0 * n / pop) if pop else m.value
            total = sum(r[f["key"]] for r in d["records"] if isinstance(r.get(f["key"]), (int, float)))
            if total > cap > 0:
                k = cap / total
                for r in d["records"]:
                    v = r[f["key"]] * k
                    r[f["key"]] = int(round(v, -2)) if v >= 1000 else int(round(v)) if f["type"] == "number" else round(v, 2)
                notes.append(f"dataset {d['id']}.{f['key']}: sample total {total:,.0f} exceeds what {n} of "
                             f"{int(pop) if pop else 'all'} can hold given supplied {m.label} {m.display} -> scaled x{k:.2f}")


_RATE = re.compile(r"\b(?:throughput|latency|rate|utili[sz]ation|usage|per (?:second|minute|hour)|tps|rps|qps|"
                   r"speed|temperature|uptime|score|accuracy|load)\b|/s\b|%", re.I)


def is_rate(f: dict) -> bool:
    """Rates, latencies and levels are averaged over a bucket; summing them is meaningless."""
    return f["type"] in ("duration", "percent") or bool(_RATE.search(f.get("label", "")))


def ensure_measures_charted(spec: dict, notes: list, required: dict) -> None:
    """Every measure a temporal chart request named gets its own line chart (one measure per axis)."""
    for ds in spec["datasets"]:
        want = list(required.get(ds["id"], []))
        if not want:
            continue
        charts = [(v, w) for v in spec["views"] for w in v["widgets"] if w["kind"] == "chart" and w["dataset"] == ds["id"]]
        host = charts[0][0] if charts else spec["views"][0]
        for k in want:
            if any(w.get("y") == k for _, w in charts):
                continue
            f = next(f for f in ds["fields"] if f["key"] == k)
            reuse = next((w for _, w in charts if not w.get("y") or w.get("agg") == "count"), None)
            w = reuse or {"kind": "chart", "id": f"{host['id']}-chart-{k}"[:48], "dataset": ds["id"]}
            w.update({"title": f"{f['label']} over time", "chart": "line", "x": "date", "y": k,
                      "agg": "avg" if is_rate(f) else "sum"})
            w.pop("series", None)
            if not reuse:
                host["widgets"].append(w)
                charts.append((host, w))
            notes.append(f"measure {k!r} requested over time -> line chart {w['id']!r}")


_MEASURE_WORDS = ["latency", "throughput", "revenue", "expense", "spend", "cost", "utilization", "utilisation",
                  "token", "request", "error", "uptime", "income", "profit", "budget", "sales", "memory", "cpu", "gpu"]
_SYN = {"revenue": {"income", "sales"}, "income": {"revenue"}, "expense": {"cost", "spend"}, "cost": {"expense", "spend"},
        "spend": {"cost", "expense", "amount"}}


def honest_titles(spec: dict, notes: list) -> None:
    """Chart titles may only name measures the chart actually shows (its fields or series values)."""
    for v in spec["views"]:
        for w in v["widgets"]:
            if w["kind"] != "chart":
                continue
            ds = next(d for d in spec["datasets"] if d["id"] == w["dataset"])
            shown = set()
            for k in (w.get("x"), w.get("y"), w.get("series")):
                f = next((f for f in ds["fields"] if f["key"] == k), None)
                if f:
                    shown |= {rq._singular(t) for t in re.findall(r"[a-z]+", f["label"].lower())}
            if w.get("series"):
                shown |= {rq._singular(t) for r in ds["records"] for t in re.findall(r"[a-z]+", str(r.get(w["series"])).lower())}
            shown |= {x for t in list(shown) for x in _SYN.get(t, set())}
            if w.get("agg") == "count" or not w.get("y"):
                shown |= {ds["entity"], rq._singular(ds["id"])}
            t0 = w["title"]
            t1 = re.sub(r"\s*\((?:last\s+)?\d+\s*(?:h|hrs?|hours?|d|days?|w|weeks?|m|months?)\)|\b(?:last|past)\s+\d+\s+"
                        r"(?:hours?|days?|weeks?|months?)\b|\(\s*(?:24h|7d|30d|ytd|mtd|monthly|daily|weekly)\s*\)", "", t0, flags=re.I)
            t1 = re.sub(r"\s{2,}", " ", t1).strip(" -:")
            if t1 != t0 and t1:
                notes.append(f"{w['id']}: title {t0!r} claims a time window the fictional data does not cover -> {t1!r}")
                w["title"] = t1
            named = {m for m in _MEASURE_WORDS if re.search(rf"\b{m}s?\b", w["title"].lower())}
            if named - shown:
                xf = next(f for f in ds["fields"] if f["key"] == w["x"])
                yf = next((f for f in ds["fields"] if f["key"] == w.get("y")), None)
                new = (f"{yf['label']} by {xf['label'].lower()}" if yf and w.get("agg") != "count"
                       else f"{ds['label']} by {xf['label'].lower()}")
                notes.append(f"{w['id']}: title {w['title']!r} names {sorted(named - shown)} the chart does not show -> {new!r}")
                w["title"] = new


def population_notes(spec: dict, ar) -> None:
    """Distinguish a SAMPLE of records from the population the supplied aggregates describe."""
    for ds in spec["datasets"]:
        n = len(ds["records"])
        rel = [m for m in ar.metrics if ds["entity"] in m.label.lower() or rq._singular(ds["id"]) in m.label.lower()]
        base = f"{n} fictional sample {ds['entity']} record{'s' if n != 1 else ''}"
        if rel:
            base += f"; the supplied figures ({', '.join(f'{m.label}: {m.display}' for m in rel)}) describe the full population"
        ds["note"] = base + "."


def validate_app_spec(spec: dict) -> list[str]:
    """Independent final validation of an ApplicationSpec (also used for hand-edited / adopted specs).
    Returns a list of problems (empty = valid)."""
    p = []
    if spec.get("kind") != "application":
        return ["kind must be 'application'"]
    dsmap = {d.get("id"): d for d in spec.get("datasets", [])}
    for d in dsmap.values():
        keys = [f.get("key") for f in d.get("fields", [])]
        if len(set(keys)) != len(keys):
            p.append(f"dataset {d.get('id')}: duplicate field keys")
        for f in d.get("fields", []):
            if f.get("type") not in FIELD_TYPES:
                p.append(f"dataset {d.get('id')}.{f.get('key')}: bad type {f.get('type')!r}")
        for i, r in enumerate(d.get("records", [])):
            for f in d.get("fields", []):
                v = r.get(f["key"])
                if f["type"] in NUMERIC and not isinstance(v, (int, float)):
                    p.append(f"dataset {d['id']} record {i}: {f['key']} not numeric")
                if f["type"] == "date" and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(v)):
                    p.append(f"dataset {d['id']} record {i}: {f['key']} not YYYY-MM-DD")
    ids = [v.get("id") for v in spec.get("views", [])]
    if len(ids) < 1 or len(set(ids)) != len(ids):
        p.append("views must exist and have unique ids")
    for v in spec.get("views", []):
        if v.get("icon") not in ICONS:
            p.append(f"view {v.get('id')}: bad icon")
        flt = v.get("filters")
        if flt:
            d = dsmap.get(flt.get("dataset"))
            if not d:
                p.append(f"view {v['id']}: filter dataset missing")
            else:
                fk = {f["key"]: f["type"] for f in d["fields"]}
                for k in flt.get("fields", []):
                    if fk.get(k) not in ("category", "status"):
                        p.append(f"view {v['id']}: filter field {k!r} not category/status")
                if flt.get("dateField") and fk.get(flt["dateField"]) != "date":
                    p.append(f"view {v['id']}: dateField not a date")
        for w in v.get("widgets", []):
            k = w.get("kind")
            if k in ("chart", "table"):
                d = dsmap.get(w.get("dataset"))
                if not d:
                    p.append(f"{w.get('id')}: dataset {w.get('dataset')!r} missing"); continue
                fk = {f["key"]: f["type"] for f in d["fields"]}
                if k == "chart":
                    if w.get("x") not in fk:
                        p.append(f"{w['id']}: x {w.get('x')!r} not a field")
                    if w.get("agg") != "count" and fk.get(w.get("y")) not in NUMERIC:
                        p.append(f"{w['id']}: y must be numeric unless agg=count")
                    if w.get("chart") not in CHARTS or w.get("agg") not in AGGS:
                        p.append(f"{w['id']}: bad chart/agg")
                    if w.get("series") and fk.get(w["series"]) not in ("category", "status"):
                        p.append(f"{w['id']}: series must be a category/status field")
                else:
                    bad = [c for c in w.get("columns", []) if c not in fk]
                    if bad or len(w.get("columns", [])) < 1:
                        p.append(f"{w['id']}: bad columns {bad}")
            elif k == "kpis":
                for it in w.get("items", []):
                    if it.get("source") == "supplied" and not it.get("display"):
                        p.append(f"{w['id']}.{it.get('id')}: supplied KPI without display")
                    if it.get("source") == "derived":
                        dv = it.get("derive") or {}
                        d = dsmap.get(dv.get("dataset"))
                        if not d or (dv.get("op") != "count" and dv.get("field") not in {f["key"] for f in d["fields"]}):
                            p.append(f"{w['id']}.{it.get('id')}: bad derive")
                        elif dv.get("where") and dv["where"].get("field") not in {f["key"] for f in d["fields"]}:
                            p.append(f"{w['id']}.{it.get('id')}: bad derive.where")
            elif k == "form":
                for f in w.get("fields", []):
                    if f.get("type") not in FORM_TYPES:
                        p.append(f"{w['id']}.{f.get('name')}: bad type")
                    ob = f.get("optionsFrom")
                    if ob and (ob.get("dataset") not in dsmap or ob.get("field") not in {x["key"] for x in dsmap[ob["dataset"]]["fields"]}):
                        p.append(f"{w['id']}.{f.get('name')}: bad optionsFrom")
                    if f.get("type") == "select" and not (ob or len(f.get("options") or []) >= 2):
                        p.append(f"{w['id']}.{f.get('name')}: select without options")
            else:
                p.append(f"{w.get('id')}: unknown kind {k!r}")
    return p


def check_brief_preserved(spec: dict, req, ar) -> list[str]:
    """Requirement preservation proof: every explicit brief requirement is present in the final spec."""
    p = []
    kpis = [it for v in spec["views"] for w in v["widgets"] if w["kind"] == "kpis" for it in w["items"]]
    for m in ar.metrics:
        if not any(it["source"] == "supplied" and it["label"] == m.label and it["display"] == m.display for it in kpis):
            p.append(f"supplied figure {m.label}={m.display} missing")
    kinds = {w["kind"] for v in spec["views"] for w in v["widgets"]}
    for s in req.slots:
        if APP_SLOT_TYPES[s.type] not in kinds:
            p.append(f"required {s.type} widget (slot {s.slot}) missing")
        if s.type == "data-table" and s.fields:
            cols = {c for v in spec["views"] for w in v["widgets"] if w["kind"] == "table" for c in w["columns"]}
            miss = [f for f in s.fields if key_of(f) not in cols]
            if miss:
                p.append(f"required table columns missing: {miss}")
        if s.type == "form" and s.fields:
            names = {f["name"] for v in spec["views"] for w in v["widgets"] if w["kind"] == "form" for f in w["fields"]}
            miss = [f for f in s.fields if key_of(f) not in names]
            if miss:
                p.append(f"required form fields missing: {miss}")
    for noun, n in ar.record_counts.items():
        d = next((d for d in spec["datasets"] if d["entity"] == noun), None)
        if d and len(d["records"]) != n:
            p.append(f"{noun}: {len(d['records'])} records, brief requires {n}")
    if ar.mode and spec["theme"]["mode"] != ar.mode:
        p.append(f"theme mode {spec['theme']['mode']} != brief {ar.mode}")
    return p


def assemble(plan: dict, views: list[dict]) -> dict:
    return {"kind": "application", "brand": plan["brand"], **({"product": plan["product"]} if plan["product"] else {}),
            "theme": plan["theme"], "dataMode": "fixture",
            "datasets": [{"id": d["id"], "label": d["label"], "entity": d["entity"], "sample": True,
                          **({"note": d["note"]} if d.get("note") else {}), "fields": d["fields"], "records": d["records"]}
                         for d in plan["datasets"]],
            "views": views}


def app_spec_ts(spec: dict) -> str:
    body = json.dumps(spec, indent=2, ensure_ascii=False)
    return ("// GENERATED by LocalForge APPLICATION COMPOSE from schema-constrained local-model output.\n"
            "// DO NOT EDIT BY HAND (edit projects/<name>/page.spec.json, or `forge adopt`). Configuration, copy and\n"
            "// the FICTIONAL sample records are the LOCAL MODEL's output; supplied figures are the brief's own;\n"
            "// all behaviour is the Claude-authored foundation (src/foundation/app). Raw: evidence/agent_runs/<ts>.\n"
            "import type { ApplicationSpec } from '../foundation/app/spec'\n\n"
            f"export const pageSpec: ApplicationSpec = {body}\n")


# ------------------------------------------------------------------------------------------- refine (0 tokens)
def try_deterministic_app_refine(spec: dict, request: str):
    req = request.lower()
    changed, notes = [], []
    th = spec["theme"]
    if re.search(r"\bdark (?:mode|theme)\b|\bmake it dark\b|\bswitch to dark\b", req):
        th["mode"] = "dark"; changed.append("mode=dark")
    elif re.search(r"\blight (?:mode|theme)\b|\bmake it light\b|\bswitch to light\b", req):
        th["mode"] = "light"; changed.append("mode=light")
    for d in ("compact", "comfortable"):
        if re.search(rf"\b{d}\b", req) and re.search(r"\bdensity\b|\bspacing\b|\bmake it\b", req):
            th["density"] = d; changed.append(f"density={d}")
    m = re.search(r"#[0-9a-fA-F]{6}", request)
    if m and re.search(r"\baccent\b|\bbrand colou?r\b|\bprimary colou?r\b", req):
        nt = app_theme(m.group(0), th["mode"], th["density"], notes)
        th["accent"], th["accentInk"] = nt["accent"], nt["accentInk"]
        changed.append(f"accent={m.group(0)}")
    if not changed:
        return None
    spec["theme"] = th
    return spec, ", ".join(changed) + (f" ({'; '.join(notes)})" if notes else "")


# ------------------------------------------------------------------------------------------- agent
def compose_application(agent, brief: str, req: "rq.Requirements", generate_one) -> tuple[dict, dict]:
    """Run the application calls through `generate_one` (compose_page._generate_one: budget, caps, one
    optional logged corrective retry). Returns (spec, meta)."""
    ar = rq.app_requirements(brief)
    agent._say(f"[app-requirements] metrics={[m.label + '=' + m.display for m in ar.metrics]} "
               f"records={ar.record_counts} mode={ar.mode} density={ar.density} interactions={ar.interactions}  (0 tokens)")
    guide_txt, guide_ids, retriever = "", [], "none"
    try:
        from . import retrieval
        r = retrieval.get(agent.cfg.profile.get("retriever", "auto"))
        retriever = r.name
        guide_txt, guide_ids = retrieval.guidance(brief, k=5, kind=r.name, kinds=retrieval.APP_KINDS,
                                                  max_chars=int(agent.cfg.profile.get("guidance_chars", 600)))
    except Exception as e:  # retrieval must never block generation
        agent._say(f"[retrieval] skipped ({type(e).__name__}: {e})")
    if guide_ids:
        agent._say(f"[retrieval] {retriever}: {guide_ids}")
    guide = f"RELEVANT APPLICATION PATTERNS:\n{guide_txt}\n" if guide_txt else ""
    rblock = requirements_block(req, ar)
    plan, _ = generate_one(agent, APP_PLAN_SYSTEM,
                           f"APPLICATION BRIEF:\n{brief}\n\n{rblock}\n{guide}Return the plan now.",
                           build_app_plan_schema(req, ar), "app_plan", lambda raw: validate_app_plan(raw, req, ar))
    notes = list(plan["normalized"])
    agent._say(f"[app] plan: {plan['brand']} | {plan['theme']['mode']}/{plan['theme']['density']} | datasets="
               f"{[(d['id'], d['count']) for d in plan['datasets']]} | views={[v['id'] for v in plan['views']]}")
    calls = [{"tag": "app_plan"}]
    done = []
    for d in plan["datasets"]:
        fl = "; ".join(f"{f['key']} ({f['type']}{', ' + f['unit'] if f.get('unit') else ''})" for f in d["fields"])
        ref = [f["key"] for f in d["fields"] if _ref_enum(f, done)]
        data_opening = f"APPLICATION: {plan['brand']} - {plan['product']}\nBRIEF (context):\n{brief[:900]}\n\n"
        prompt = (data_opening +
                  f"DATASET: {d['label']} (one record = one {d['entity']})\nFIELDS: {fl}\n"
                  f"Write exactly {d['count']} varied, fictional example records, as one list per field "
                  f"(item i of every list belongs to record i)."
                  + (f" Fields {ref} must use the listed existing names." if ref else "")
                  + (" These are a SAMPLE only: do not try to make them add up to any supplied totals." if ar.metrics else ""))
        sch = build_data_schema(d, done)
        recs, meta = generate_one(agent, DATA_SYSTEM, prompt, sch, f"data_{d['id']}",
                                  lambda raw, d=d: validate_records(raw, d, notes), cache_prefix=data_opening)
        d["records"] = recs
        done.append(d)
        calls.append({"tag": f"data_{d['id']}", "gen_tokens": meta.get("gen_tokens")})
    dsmap = {d["id"]: d for d in plan["datasets"]}
    views = []
    for v in plan["views"]:
        wl = "\n".join(f"- {w['id']}: {w['kind']} '{w['title']}' on dataset {w['dataset']} "
                       f"(fields: {', '.join(f['key'] + ':' + f['type'] for f in dsmap[w['dataset']]['fields'])})"
                       for w in v["widgets"])
        sch = build_view_schema(v, dsmap, req, ar)
        if len(sch["properties"]) > 1:
            view_opening = f"APPLICATION: {plan['brand']} - {plan['product']}\n{rblock}\n\n"
            prompt = (view_opening + f"SCREEN: {v['title']} "
                      f"({v['label']})\nWIDGETS TO CONFIGURE:\n{wl}\nReturn the configuration now.")
            raw, meta = generate_one(agent, VIEW_SYSTEM, prompt, sch, f"view_{v['id']}", lambda raw: raw,
                                     cache_prefix=view_opening)
            calls.append({"tag": f"view_{v['id']}", "gen_tokens": meta.get("gen_tokens")})
        else:
            raw = {}
            agent._say(f"[app] view {v['id']}: fully deterministic (supplied figures only), 0 tokens")
        if not v.get("description") and isinstance(raw.get("description"), str):
            d = _clamp_words(raw["description"].strip(), 140)
            if informative(d, [v["title"], v["label"], plan["brand"], plan["product"]]):
                v["description"] = d
            elif d:
                notes.append(f"view {v['id']}: description {d!r} only restates its title/brand -> omitted")
        widgets = [configure_widget(w, raw.get(w["id"]), dsmap[w["dataset"]], plan["datasets"], req, ar, notes)
                   for w in v["widgets"]]
        views.append(finalize_view(v, widgets, dsmap, ar, notes))
    cap_samples(plan, ar, notes)
    population_notes(plan, ar)
    seen_k = set()
    for v in views:
        for w in [w for w in v["widgets"] if w["kind"] == "kpis" and not any(i["source"] == "supplied" for i in w["items"])]:
            sig = tuple(sorted(json.dumps(i.get("derive"), sort_keys=True) for i in w["items"]))
            if sig in seen_k and len(v["widgets"]) > 1:
                v["widgets"].remove(w)
                notes.append(f"view {v['id']}: KPI strip repeats an earlier view's figures -> removed")
            seen_k.add(sig)
    spec = assemble(plan, views)
    ensure_analytics(spec, notes)
    ensure_measures_charted(spec, notes, {d["id"]: d["required_series"] for d in plan["datasets"] if d.get("required_series")})
    honest_titles(spec, notes)
    if spec["views"][0].get("filters") is None:
        v0 = spec["views"][0]
        fin = finalize_view({k: v0[k] for k in v0 if k != "widgets"}, v0["widgets"], dsmap, ar, notes)
        spec["views"][0] = fin
    problems = validate_app_spec(spec) + check_brief_preserved(spec, req, ar)
    if problems:
        raise ComposeError("application spec failed independent validation: " + "; ".join(problems[:8]))
    for n in notes:
        agent._say(f"[app-normalize] {n}  (0 tokens)")
    meta = {"mode": "compose-app", "requirements": req.to_dict(), "app_requirements": ar.to_dict(),
            "retrieval": {"retriever": retriever, "ids": guide_ids, "chars": len(guide_txt)},
            "calls": calls, "normalized": notes, "app_spec": spec}
    return spec, meta


REFINE_WIDGET_SYSTEM = (
    "You are refining ONE widget of an existing business application. You do NOT write code. Return ONLY the "
    "full updated JSON configuration for this widget. Apply the request; keep everything else coherent.")


def refine_widget(agent, spec: dict, widget_id: str, request: str, brief: str, generate_one) -> tuple[dict, dict]:
    """Regenerate ONE widget's configuration (one bounded call); every other widget, view, dataset and the
    theme are preserved untouched."""
    req = rq.analyze(brief) if brief else rq.Requirements(kind="application")
    ar = rq.app_requirements(brief or "")
    loc = next(((vi, wi) for vi, v in enumerate(spec["views"]) for wi, w in enumerate(v["widgets"]) if w["id"] == widget_id), None)
    if loc is None:
        raise ComposeError(f"no widget {widget_id!r}; widgets: {[w['id'] for v in spec['views'] for w in v['widgets']]}")
    vi, wi = loc
    w = spec["views"][vi]["widgets"][wi]
    dss = [dict(d) for d in spec["datasets"]]
    dsmap = {d["id"]: d for d in dss}
    ds = dsmap.get(w.get("dataset")) or dss[0]
    if w["kind"] == "kpis" and any(it.get("source") == "supplied" for it in w["items"]):
        raise ComposeError("this KPI widget shows SUPPLIED figures from the brief; edit the brief instead.")
    form_req = next((s.fields for s in req.slots if s.type == "form" and s.fields), None)
    sch = widget_schema({**w, "dataset": ds["id"]}, ds, form_req if w["kind"] == "form" else None, False)
    current = json.dumps({k: v for k, v in w.items() if k not in ("id", "kind")}, ensure_ascii=False)[:1400]
    prompt = (f"APPLICATION: {spec['brand']}\nWIDGET: {w['kind']} on dataset {ds['id']} (fields: "
              f"{', '.join(f['key'] + ':' + f['type'] for f in ds['fields'])})\nCURRENT CONFIGURATION:\n{current}\n\n"
              f"REFINEMENT REQUEST:\n{request.strip()}\n\nReturn the full updated widget configuration now.")
    notes: list[str] = []
    raw, meta = generate_one(agent, REFINE_WIDGET_SYSTEM, prompt, sch, f"refine_{widget_id}", lambda raw: raw)
    for d in dss:
        if any(f["key"] in (s.fields if s.type == "data-table" else []) for s in req.slots for f in d["fields"]):
            d["required_columns"] = [key_of(x) for s in req.slots if s.type == "data-table" for x in s.fields]
    nw = configure_widget({**w, "dataset": ds["id"]}, raw, ds, dss, req, ar, notes)
    nw.pop("_filters", None)
    out = json.loads(json.dumps(spec))
    out["views"][vi]["widgets"][wi] = nw
    problems = validate_app_spec(out)
    if problems:
        raise ComposeError("refined widget failed validation: " + "; ".join(problems[:6]))
    return out, {"widget": widget_id, "gen_tokens": meta.get("gen_tokens"), "normalized": notes}
