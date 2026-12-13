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
APP_TYPES = ["metrics", "data-table", "form", "feature-grid", "editorial", "process", "cta"]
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
    "list": "data-table",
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
]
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


@dataclass
class Requirements:
    kind: str = "marketing"
    slots: list[SlotReq] = field(default_factory=list)   # explicit ordered list (may be empty)
    count: int | None = None                               # explicit section count, if stated
    wants_3d: bool = False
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


def classify_line(text: str) -> str | None:
    t = text.lower()
    for typ, rx in _LINE_RULES:
        if re.search(rx, t):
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
        if not strict and (not seq or any(classify_line(l) is None for l in seq)):
            seq = []
        for i, line in enumerate(seq):
            typ = classify_line(line)
            if typ is None:
                raise RequirementConflict(
                    f"requested section {i+1} ({line!r}) does not map to any registered section type "
                    f"{req.allowed_types()}; rephrase it (e.g. 'capabilities', 'process', 'showcase').")
            wants = bool(re.search(_3D, line.lower()))
            req.slots.append(SlotReq(slot=i + 1, type=typ, text=line[:160],
                                     scene=(_family(line) or _family(text) or "orbital") if wants else None))

    no3d = re.search(_NO_3D, low)
    req.wants_3d = bool(re.search(_3D, low)) and not no3d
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
