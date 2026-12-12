"""Progressive skill loading: select a few relevant skills by metadata + task keywords.

Skills are Markdown files in skills/ with a simple frontmatter block:

    ---
    name: threejs-engineering
    activation: three.js, webgl, 3d, r3f, shader, canvas
    priority: 2
    ---
    <operational instructions...>

Only the top-N matching skill bodies are injected into a request (never all of them).
"""
from __future__ import annotations
import os, re
from dataclasses import dataclass

@dataclass
class Skill:
    name: str
    activation: list[str]
    priority: int
    body: str
    path: str

_FM = re.compile(r"^---\s*\n(.*?)\n---\s*\n(.*)$", re.DOTALL)

def _parse(path: str) -> Skill | None:
    try:
        raw = open(path, encoding="utf-8").read()
    except Exception:
        return None
    m = _FM.match(raw)
    if not m:
        return Skill(os.path.splitext(os.path.basename(path))[0], [], 5, raw.strip(), path)
    meta_block, body = m.group(1), m.group(2)
    meta = {}
    for line in meta_block.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip().lower()] = v.strip()
    activation = [t.strip().lower() for t in re.split(r"[,;]", meta.get("activation", "")) if t.strip()]
    try: pr = int(meta.get("priority", "5"))
    except ValueError: pr = 5
    return Skill(meta.get("name", os.path.splitext(os.path.basename(path))[0]),
                 activation, pr, body.strip(), path)

def load_all(skills_dir: str) -> list[Skill]:
    out = []
    if not os.path.isdir(skills_dir):
        return out
    for fn in sorted(os.listdir(skills_dir)):
        if not fn.lower().endswith(".md"):
            continue
        path = os.path.join(skills_dir, fn)
        # Only files with a frontmatter block are skills (SOURCES.md / README.md are not).
        try:
            head = open(path, encoding="utf-8").read(3)
        except Exception:
            continue
        if head != "---":
            continue
        s = _parse(path)
        if s: out.append(s)
    return out

def select(skills: list[Skill], task_text: str, max_skills: int = 3) -> list[Skill]:
    text = task_text.lower()
    scored = []
    for s in skills:
        score = sum(1 for kw in s.activation if kw and kw in text)
        # light bonus if skill name words appear
        score += sum(0.5 for w in s.name.replace("-", " ").split() if w in text)
        if score > 0:
            scored.append((score, -s.priority, s))
    scored.sort(key=lambda t: (t[0], t[1]), reverse=True)
    chosen = [s for _, _, s in scored[:max_skills]]
    # Always include a baseline design skill if present and nothing else matched well.
    if not chosen:
        base = [s for s in skills if s.name in ("premium-frontend-design", "component-reuse")]
        chosen = base[:max_skills]
    return chosen

def render(selected: list[Skill], budget_chars: int = 6000) -> str:
    parts, used = [], 0
    for s in selected:
        block = f"## SKILL: {s.name}\n{s.body}\n"
        if used + len(block) > budget_chars:
            block = block[: max(0, budget_chars - used)]
        parts.append(block); used += len(block)
        if used >= budget_chars: break
    return "\n".join(parts)
