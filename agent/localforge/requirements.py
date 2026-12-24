"""Deterministic brief requirements (MONOLITH fix, V4) — runs BEFORE any inference, costs zero tokens.

Separates MANDATORY page structure (what the engineer explicitly asked for) from CREATIVE decisions
(what the model chooses). Extracted from the brief text:
  - page kind: 'marketing' (hero-led site) vs 'application' (dashboard / console / tool) — an
    application is never forced to have a marketing hero;
  - an explicit numbered section list -> ordered required slots with inferred section types;
  - an explicit section count ("six sections") and conflicts with the list;
  - per-section 3D requests (and the requested scene family);
  - a requested primary CTA (label + URL).
Conflicts that cannot be safely resolved raise RequirementConflict with a precise diagnostic BEFORE
the first inference call (no tokens are spent on a plan that would have to be rejected).
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field, asdict

MARKETING_TYPES = ["hero", "feature-grid", "editorial", "showcase", "process", "metrics", "cta", "scene"]
APP_TYPES = ["metrics", "data-table", "form", "chart", "feature-grid", "editorial", "process", "cta"]
ALL_TYPES = sorted(set(MARKETING_TYPES) | set(APP_TYPES))

# Synonyms the model (or an engineer) may use for registered types. Unknown types are rejected.
TYPE_ALIASES = {
    "features": "feature-grid", "feature": "feature-grid", "capabilities": "feature-grid",
    "services": "feature-grid", "grid": "feature-grid", "bento": "feature-grid",
    "about": "editorial", "intro": "editorial", "introduction": "editorial", "story": "editorial",
    "manifesto": "editorial", "text": "editorial",
    "gallery": "showcase", "projects": "showcase", "portfolio": "showcase", "work": "showcase",
    "case-studies": "showcase", "products": "showcase",
    "steps": "process", "timeline": "process", "workflow": "process", "how-it-works": "process",
    "stats": "metrics", "numbers": "metrics", "kpis": "metrics",
    "contact": "cta", "call-to-action": "cta", "conversion": "cta", "signup": "cta",
    "3d": "scene", "visual": "scene", "table": "data-table", "datatable": "data-table",
    "list": "data-table", "charts": "chart", "graph": "chart", "analytics": "chart", "kpi": "metrics",
}

# Ordered: first matching rule wins for a requested-section line (word-boundary regexes).
_LINE_RULES = [
    ("hero", r"\bhero\b|\babove the fold\b"),
    ("cta", r"\bconversion\b|\bcall[- ]to[- ]action\b|\bcta\b|\bcontact\b|\bget in touch\b|\bsign[- ]?up\b|\bclosing\b"),
    ("data-table", r"\btable\b|\brecords?\b|\binventory\b|\bqueue\b|\bdata grid\b|\borders\b"),
    ("form", r"\bform\b|\bintake\b|\bsubmission\b|\bsettings\b|\brequest\b"),
    ("process", r"\bprocess\b|\bstages?\b|\bsteps?\b|\bworkflow\b|\bhow it works\b|\bmethodology\b|\btimeline\b"),
    ("metrics", r"\bmetrics?\b|\bkpis?\b|\bstatistics\b|\bfigures\b|\bat a glance\b|\bsummary cards?\b"),
    ("showcase", r"\bshowcases?\b|\bcase stud(?:y|ies)\b|\bportfolio\b|\bselected work\b|\bgallery\b"),
    ("feature-grid", r"\bcapabilit(?:y|ies)\b|\bfeatures?\b|\bservices\b|\bofferings?\b|\bbenefits?\b|\bexpertise\b|\bmodules\b"),
    ("editorial", r"\bintroduc\w*|\bintro\b|\bstory\b|\babout\b|\bmanifesto\b|\bphilosophy\b|\beditorial\b|\bmission\b"),
    # weaker showcase cues come AFTER editorial so "Product story" is a story, not a showcase
    ("showcase", r"\bprojects?\b|\bproducts?\b|\buse cases?\b|\bselected\b"),
    ("scene", r"\b3d\b|\bwebgl\b|\bsculpture\b|\binteractive model\b"),
    ("chart", r"\bcharts?\b|\bgraphs?\b|\banalytics\b|\btrends?\b|\bvisuali[sz]ations?\b|\bbreakdown\b|"
              r"\bplots?\b|\bhistogram\b"),
]
# The HEAD of a requested-section line is the phrase before its first complement ("Procurement metrics"
# in "Procurement metrics showing total spend, ... open orders"). The head's own type noun decides the
# section type (NEXORA 2026-12-14: a metrics line mentioning "open orders" became a data-table because
# rules were tried in a fixed order over the whole line). Within the head the RIGHTMOST type noun wins
# (English head nouns come last: "Supplier records table", "Purchase request form").
_HEAD_SPLIT = re.compile(r"\s(?:showing|with|that|which|for|including|containing|covering|listing|"
                         r"displaying|where|so|to)\s|[:;,(—]\s|\s-\s|\.\s|\.$")
_3D = r"\b3d\b|\bwebgl\b|\bthree\.?js\b|\bsculpture\b|\bexploded\b"
_NO_3D = r"\b(?:no|without|avoid)\s+(?:any\s+)?(?:3d|webgl)\b"
_APP = (r"\b(?:dashboard|admin(?:istration)?|console|back[- ]office|internal tool|crm|portal|"
        r"application interface|operations (?:screen|interface|view)|control panel)\b")
_WORDNUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8}
_FAMILY = [("orbital", r"\borbit(?:al)?\b"),
           ("assembly", r"\bexploded\b|\bassembl(?:y|ies)\b|\blayered (?:product|device)\b|\bindustrial\b|\bhardware\b"),
           ("monolith", r"\bmonolith\b|\bcolumns?\b|\barchitectural (?:field|sculpture|visuali[sz]ation)\b|\bprocedural\b")]


class RequirementConflict(Exception):
    """The brief's explicit requirements contradict each other; no safe automatic resolution."""


@dataclass
class SlotReq:
    slot: int
    type: str
    text: str                    # the engineer's own words for this section (carried into generation)
    scene: str | None = None     # required scene family when the section must include interactive 3D
    fields: list[str] = field(default_factory=list)   # brief-listed columns / form fields / KPI labels


@dataclass
class Requirements:
    kind: str = "marketing"
    slots: list[SlotReq] = field(default_factory=list)   # explicit ordered list (may be empty)
    count: int | None = None                               # explicit section count, if stated
    wants_3d: bool = False
    forbid_3d: bool = False      # the brief says "no 3D" / "without WebGL": no scene may be rendered
    scene_family: str | None = None
    wants_cta: bool = False
    cta_label: str | None = None
    cta_href: str | None = None
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

    def allowed_types(self) -> list[str]:
        return APP_TYPES if self.kind == "application" else MARKETING_TYPES


def _family(text: str) -> str | None:
    t = text.lower()
    for fam, rx in _FAMILY:
        if re.search(rx, t):
            return fam
    return None


def _matches(t: str, allowed: list[str] | None) -> list[tuple[int, int, str]]:
    """(end position, -rule order, type) for every rule match in t, restricted to allowed types."""
    out = []
    for order, (typ, rx) in enumerate(_LINE_RULES):
        if allowed is not None and typ not in allowed:
            continue
        for m in re.finditer(rx, t):
            out.append((m.end(), -order, typ))
    return out


def classify_line(text: str, kind: str | None = None) -> str | None:
    """Section type for one requested-section line. Precedence: (1) the head phrase's rightmost type
    noun, (2) otherwise the first matching rule over the whole line (legacy order). Types not valid for
    `kind` are skipped, so "Contact form" on a marketing page is a cta, on an application a form."""
    t = text.lower().strip()
    allowed = None if kind is None else (APP_TYPES + ["hero"] if kind == "application" else MARKETING_TYPES)
    if kind is None:
        allowed = [x for x in ALL_TYPES if x != "chart"] + ["chart"]
    head = _HEAD_SPLIT.split(t, maxsplit=1)[0]
    hm = _matches(head, allowed)
    if hm:
        return max(hm)[2]
    for typ, rx in _LINE_RULES:
        if (allowed is None or typ in allowed) and re.search(rx, t):
            return typ
    return None


def normalize_type(t: str | None) -> str | None:
    if not isinstance(t, str):
        return None
    k = t.strip().lower().replace("_", "-").replace(" ", "-")
    if k in ALL_TYPES:
        return k
    return TYPE_ALIASES.get(k)


def analyze(brief: str) -> Requirements:
    text = (brief or "").replace("﻿", "")
    low = text.lower()
    req = Requirements()
    explicit_kind = re.search(r"(?im)^\s*(?:page|site|interface)\s*(?:type|kind)\s*:\s*(marketing|application|app)\b", text)
    if explicit_kind:
        req.kind = "application" if explicit_kind.group(1).lower() in ("application", "app") else "marketing"
    elif re.search(_APP, low):
        req.kind = "application"

    m = re.search(r"\b(\d+|" + "|".join(_WORDNUM) + r")\s+(?:\w+\s+){0,2}sections?\b", low)
    if m:
        v = m.group(1)
        req.count = int(v) if v.isdigit() else _WORDNUM[v]

    # The first numbered list is the requested structure. When the brief explicitly talks about sections
    # every item must map to a section type (strict); otherwise (e.g. an application brief listing its
    # screens) the list is used only if every item maps, so unrelated numbered lists are ignored.
    strict = "section" in low
    if True:
        items = re.findall(r"(?m)^\s*(\d{1,2})[.)]\s+(.+?)\s*$", text)
        seq, last = [], 0
        for n, line in items:
            if int(n) != last + 1:
                if seq:
                    break
                continue
            seq.append(line); last = int(n)
        if not strict and (not seq or any(classify_line(l, req.kind) is None for l in seq)):
            seq = []
        for i, line in enumerate(seq):
            typ = classify_line(line, req.kind)
            if typ is None:
                raise RequirementConflict(
                    f"requested section {i+1} ({line!r}) does not map to any registered section type "
                    f"{req.allowed_types()}; rephrase it (e.g. 'capabilities', 'process', 'showcase').")
            wants = bool(re.search(_3D, line.lower()))
            req.slots.append(SlotReq(slot=i + 1, type=typ, text=line[:160],
                                     scene=(_family(line) or _family(text) or "orbital") if wants else None,
                                     fields=listed_fields(line)))

    no3d = re.search(_NO_3D, low)
    req.wants_3d = bool(re.search(_3D, low)) and not no3d
    req.forbid_3d = bool(no3d)
    req.scene_family = _family(low) if req.wants_3d else None
    cta = re.search(r"(?im)^\s*(?:primary\s+)?cta\s*:\s*(.+)$", text)
    url = re.search(r"(?im)^\s*(?:url|link|href)\s*:\s*(\S+)", text)
    req.wants_cta = bool(cta) or any(s.type == "cta" for s in req.slots)
    req.cta_label = cta.group(1).strip()[:40] if cta else None
    req.cta_href = url.group(1).strip()[:200] if url else None

    # ---------------------------------------------------------------- conflicts (fail fast, 0 tokens)
    problems = []
    if req.count is not None and req.slots and req.count != len(req.slots):
        problems.append(f"the brief asks for {req.count} sections but lists {len(req.slots)} numbered sections")
    if no3d and (any(s.scene for s in req.slots) or re.search(r"\binteractive\s+(?:3d|webgl)\b", low)):
        problems.append("the brief both forbids 3D and requests an interactive 3D section")
    hero_slots = [s.slot for s in req.slots if s.type == "hero"]
    if len(hero_slots) > 1:
        problems.append(f"the brief requests {len(hero_slots)} hero sections (slots {hero_slots}); a page has one hero")
    if req.kind == "marketing" and req.slots and hero_slots and hero_slots[0] != 1:
        problems.append(f"the brief places the hero at position {hero_slots[0]}; a marketing page's hero must be first")
    if req.slots and req.kind == "application":
        bad = [s.type for s in req.slots if s.type not in APP_TYPES and s.type != "hero"]
        if bad:
            problems.append(f"application interfaces do not support section types {bad}")
    if req.count is not None and not (2 <= req.count <= 8):
        problems.append(f"{req.count} sections is outside the supported range 2-8")
    if problems:
        raise RequirementConflict("; ".join(problems) + ". Edit the brief to resolve this.")
    return req


def summary(req: Requirements) -> str:
    """Compact human/model-readable statement of the fixed structure (injected into the plan prompt)."""
    lines = [f"PAGE KIND: {req.kind}"]
    if req.slots:
        lines.append("REQUIRED SECTIONS (fixed by the brief - keep this exact order and these types):")
        for s in req.slots:
            extra = f" [must include interactive 3D: {s.scene}]" if s.scene else ""
            lines.append(f"  s{s.slot}: {s.type} - {s.text}{extra}")
    elif req.kind == "marketing":
        lines.append("STRUCTURE: one hero first, then 3-6 content sections" + (", ending with a cta" if req.wants_cta else ""))
    else:
        lines.append("STRUCTURE: 2-6 application sections (no marketing hero required)")
    if req.cta_label:
        lines.append(f"PRIMARY CTA: {req.cta_label}")
    return "\n".join(lines)


# =============================================================================================== V5
# Application requirements (zero tokens). Everything an engineer states EXPLICITLY in an application
# brief is extracted here and enforced by schema/validators, never left to the model:
#   supplied aggregate metrics ("Total spend: $248,500") -> exact values, labelled 'supplied';
#   record counts ("Use 5 fictional supplier records") -> fixed sample sizes;
#   listed columns / form fields / KPI labels per requested section ("table with supplier, category...");
#   theme mode, typography preference and requested interactions (filter/sort/search/pagination/CSV...).
_LIST_LEAD = re.compile(r"\b(?:with|showing|including|containing|covering|listing|displaying|of)\s+(.+)$", re.I)
_NOT_FIELDS = re.compile(r"\b(?:enable|validate|allow|support|use|keep|make)\b", re.I)


def listed_fields(line: str) -> list[str]:
    """'Supplier records table with supplier, category, spend, status and risk. Enable ...' ->
    ['supplier', 'category', 'spend', 'status', 'risk']. Only comma/and lists of short noun phrases."""
    first = re.split(r"\.\s|\.$", line.strip(), maxsplit=1)[0]
    m = _LIST_LEAD.search(first)
    if not m:
        return []
    body = m.group(1)
    parts = [p.strip(" .") for p in re.split(r",\s*(?:and\s+|or\s+)?|\s+and\s+|\s+or\s+", body)]
    parts = [p for p in parts if p]
    if len(parts) < 2 or any(len(p.split()) > 4 or _NOT_FIELDS.search(p) for p in parts):
        return []
    return [p[:40] for p in parts][:10]


_SKIP_KEYS = {"page type", "site type", "interface type", "brand", "product", "users", "user", "url", "link",
              "href", "primary cta", "cta", "audience", "tone", "theme", "name", "client", "domain"}
_METRIC_LINE = re.compile(
    r"(?m)^\s*[-*•]?\s*([A-Za-z][A-Za-z0-9 %/&()'.-]{1,48}?)\s*:\s*"
    r"([$€£]?\s?-?\d[\d,]*(?:\.\d+)?\s?(?:%|ms|s|k|K|M|B|bn|GB|TB|tok/s|tokens/s|req/s|x)?)\s*$")


@dataclass
class SuppliedMetric:
    label: str
    display: str            # exactly as written in the brief (rendered verbatim)
    value: float
    format: str             # currency | percent | number | duration-ms | duration-s | raw
    unit: str = ""


def supplied_metrics(brief: str) -> list[SuppliedMetric]:
    out = []
    for key, val in _METRIC_LINE.findall((brief or "").replace("﻿", "")):
        k = key.strip()
        if k.lower() in _SKIP_KEYS:
            continue
        v = val.strip()
        num = float(re.sub(r"[^\d.-]", "", v) or 0)
        mult = {"k": 1e3, "K": 1e3, "M": 1e6, "B": 1e9, "bn": 1e9}
        suf = re.search(r"(k|K|M|B|bn)$", v)
        if suf and not re.search(r"(ms|s)$", v):
            num *= mult[suf.group(1)]
        if v[:1] in "$€£":
            fmt, unit = "currency", {"$": "USD", "€": "EUR", "£": "GBP"}[v[0]]
        elif v.endswith("%"):
            fmt, unit = "percent", ""
        elif v.endswith("ms"):
            fmt, unit = "duration-ms", "ms"
        elif re.search(r"\d\s?s$", v):
            fmt, unit = "duration-s", "s"
        elif re.search(r"[A-Za-z/]$", v):
            fmt, unit = "raw", re.sub(r"^[\d,.\s-]+", "", v)
        else:
            fmt, unit = "number", ""
        out.append(SuppliedMetric(label=k[:40], display=v[:24], value=num, format=fmt, unit=unit))
    return out[:8]


_INTERACTIONS = [("filter", r"\bfilter(?:s|ing|able)?\b"), ("sort", r"\bsort(?:s|ing|able)?\b"),
                 ("search", r"\bsearch(?:able|ing)?\b"), ("pagination", r"\bpaginat\w+|\bpages? of\b"),
                 ("csv", r"\bcsv\b|\bexport\b"), ("date-filter", r"\bdate (?:range|filter\w*)\b|\bfilter\w* by date\b"),
                 ("selection", r"\brow selection\b|\bselect(?:able)? rows\b|\bbulk\b"),
                 ("validation", r"\bvalidat\w+")]


@dataclass
class AppRequirements:
    metrics: list[SuppliedMetric] = field(default_factory=list)
    record_counts: dict = field(default_factory=dict)     # noun (singular, lower) -> n
    mode: str | None = None                                # 'dark' | 'light' | None (model decides)
    typeface: str | None = None                            # 'sans' | 'serif' | 'mono' | None
    density: str | None = None                             # 'compact' | 'comfortable' | None
    interactions: list[str] = field(default_factory=list)
    local_only_submit: bool = True                         # no backend exists in this iteration
    domain_hints: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def _singular(w: str) -> str:
    w = w.lower()
    return w[:-3] + "y" if w.endswith("ies") else w[:-1] if w.endswith("s") and not w.endswith("ss") else w


def app_requirements(brief: str) -> AppRequirements:
    text = (brief or "").replace("﻿", "")
    low = text.lower()
    ar = AppRequirements(metrics=supplied_metrics(text))
    for n, noun in re.findall(r"\b(\d{1,2}|" + "|".join(_WORDNUM) + r")\s+(?:fictional\s+|example\s+|sample\s+|"
                              r"illustrative\s+|demo\s+)*([a-z-]+?)\s+(?:records|rows|entries|items)\b", low):
        ar.record_counts[_singular(noun)] = int(n) if n.isdigit() else _WORDNUM[n]
    for n, noun in re.findall(r"\b(\d{1,2}|" + "|".join(_WORDNUM) + r")\s+(?:fictional\s+|example\s+|sample\s+)+"
                              r"([a-z-]+)\b", low):
        ar.record_counts.setdefault(_singular(noun), int(n) if n.isdigit() else _WORDNUM[n])
    if re.search(r"\bdark\b(?!\s+(?:text|ink|type|navy|blue|green|gr[ae]y))", low):
        ar.mode = "dark"
    elif re.search(r"\b(?:white|light)\b(?:\s+[\w-]+){0,3}\s+(?:surfaces?|backgrounds?|theme|mode|ui)\b", low):
        ar.mode = "light"
    if re.search(r"\bsans[- ]?serif\b|\bgrotesk\b|\bsans\b", low):
        ar.typeface = "sans"
    elif re.search(r"\bmonospace\b|\bmono\b", low):
        ar.typeface = "mono"
    elif re.search(r"\bserif\b", low):
        ar.typeface = "serif"
    if re.search(r"\bcompact\b|\bdense\b|\bhigh[- ]density\b", low):
        ar.density = "compact"
    elif re.search(r"\bcomfortable\b|\bspacious\b|\bairy\b", low):
        ar.density = "comfortable"
    ar.interactions = [k for k, rx in _INTERACTIONS if re.search(rx, low)]
    for d, rx in (("procurement", r"\bprocure\w*|\bsuppliers?\b|\bpurchas\w+"),
                  ("finance", r"\bfinanc\w*|\brevenue\b|\bexpenses?\b|\btransactions?\b|\bbudget\w*"),
                  ("ai-ops", r"\binference\b|\bmodels?\b.*\b(?:latency|throughput|deploy\w*)|\bgpu\b|\bmlops\b"),
                  ("crm", r"\bcrm\b|\bleads?\b|\bpipeline\b|\bcustomers?\b|\bdeals?\b"),
                  ("admin", r"\badmin\w*\b|\busers?\b.*\broles?\b|\bpermissions?\b|\bsettings\b")):
        if re.search(rx, low):
            ar.domain_hints.append(d)
    return ar
