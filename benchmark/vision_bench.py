#!/usr/bin/env python3
"""Phase B4: does the existing local vision model (qwen3.5 4B) find the ACTUAL defect in a screenshot?

Each web-UI fixture (benchmark/fixtures/vision_web, see frontend/tests/make_vision_fixtures.mjs) has exactly one
known defect category (or 'none'). The model returns schema-constrained JSON: a list of issues, each a
category from a fixed enum + a description + a suggested fix. Scoring:
  hit             the known category is among the reported categories
  top1            the FIRST reported issue is the known category
  false claims    reported categories that are not the known one (on control: any non-'none')
  useful fix      a hit whose fix text is non-trivial (>= 4 words) — a weak proxy, judged by rule
Advisory only. Bounded: one call per image, num_predict 220, temperature 0.

Run:  python benchmark/vision_bench.py     (runtime must be up)
"""
from __future__ import annotations
import base64, json, os, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.environ.get("LF_BASEURL", "http://127.0.0.1:11435")
MODEL = os.environ.get("LF_MODEL", "qwen3.5:4b-q4_K_M")
FIX = os.path.join(ROOT, "benchmark", "fixtures", "vision_web")
CATS = ["none", "contrast", "clipped_text", "overlap", "whitespace", "misalignment", "hierarchy",
        "typography", "generic_visual", "spacing"]
SCHEMA = {"type": "object", "properties": {"issues": {"type": "array", "maxItems": 3, "items": {
    "type": "object", "properties": {"category": {"type": "string", "enum": CATS},
                                     "description": {"type": "string"}, "fix": {"type": "string"}},
    "required": ["category", "description", "fix"]}}}, "required": ["issues"]}
PROMPT = ("You are a senior UI reviewer. Inspect this screenshot of a web page section. Report the most "
          "important VISUAL defects (at most 3), most severe first, each with one category: contrast (text "
          "hard to read), clipped_text (text cut off), overlap (elements on top of each other), whitespace "
          "(excessive empty space), misalignment, hierarchy (headline not distinguished), typography "
          "(inconsistent fonts), generic_visual (decorative placeholder instead of product content), "
          "spacing (inconsistent gaps/padding). If the design has no real defect, return one issue with "
          "category none. Give a concrete fix for each.")


def critique(path: str) -> tuple[dict, dict]:
    b64 = base64.b64encode(open(path, "rb").read()).decode()
    body = {"model": MODEL, "prompt": PROMPT, "images": [b64], "stream": False, "think": False, "format": SCHEMA,
            "options": {"num_ctx": 4096, "temperature": 0, "num_predict": 220}, "keep_alive": "5m"}
    req = urllib.request.Request(BASE + "/api/generate", json.dumps(body).encode(), {"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=900) as r:
        resp = json.loads(r.read().decode())
    timing = {"s": round(time.time() - t0, 1), "prompt_tokens": resp.get("prompt_eval_count"),
              "gen_tokens": resp.get("eval_count"), "done_reason": resp.get("done_reason")}
    try:
        return json.loads(resp.get("response", "{}")), timing
    except json.JSONDecodeError:
        return {"issues": [], "_raw": resp.get("response", "")}, timing


def main() -> int:
    manifest = json.load(open(os.path.join(FIX, "manifest.json"), encoding="utf-8"))
    rows = []
    for name, info in manifest.items():
        out, timing = critique(os.path.join(FIX, name))
        issues = out.get("issues", [])
        cats = [i.get("category") for i in issues]
        known = info["category"]
        if known == "none":
            hit = cats in ([], ["none"]) or all(c == "none" for c in cats)
            false = [c for c in cats if c != "none"]
            top1 = hit
            fix_ok = None
        else:
            hit = known in cats
            false = [c for c in cats if c not in (known, "none")]
            top1 = bool(cats) and cats[0] == known
            fix_ok = hit and len(next(i for i in issues if i.get("category") == known).get("fix", "").split()) >= 4
        rows.append({"image": name, "known": known, "reported": cats, "hit": hit, "top1": top1,
                     "false_claims": false, "useful_fix": fix_ok, "timing": timing, "issues": issues})
        print(f"- {name:28s} known={known:15s} reported={cats} hit={hit} ({timing['s']}s)")
    defect = [r for r in rows if r["known"] != "none"]
    ctrl = [r for r in rows if r["known"] == "none"]
    summary = {"model": MODEL, "images": len(rows), "defect_images": len(defect),
               "hits": sum(r["hit"] for r in defect), "top1": sum(r["top1"] for r in defect),
               "useful_fixes": sum(1 for r in defect if r["useful_fix"]),
               "false_claims_on_defect_images": sum(len(r["false_claims"]) for r in defect),
               "control_correct": sum(r["hit"] for r in ctrl), "controls": len(ctrl),
               "mean_seconds": round(sum(r["timing"]["s"] for r in rows) / len(rows), 1),
               "note": "advisory only; one controlled fixture per category; small sample"}
    os.makedirs(os.path.join(ROOT, "evidence", "benchmarks"), exist_ok=True)
    with open(os.path.join(ROOT, "evidence", "benchmarks", "vision_bench.json"), "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "rows": rows}, f, indent=2)
    print("SUMMARY", json.dumps(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
