#!/usr/bin/env python3
"""
LocalForge M3 benchmark harness (stdlib only).

Talks to the isolated LocalForge Ollama runtime on 127.0.0.1:11435.
Records REAL measurements from Ollama's own timing fields; never fabricates numbers.

Outputs:
  evidence/benchmarks/results.json   (raw, machine-readable)
  evidence/benchmarks/summary.md     (human-readable)

Usage:
  py -3.10 benchmark\\bench.py [--reps N] [--quick]
"""
import argparse, base64, json, os, statistics, subprocess, sys, threading, time, urllib.request, ctypes
from datetime import datetime, timezone

BASE = os.environ.get("LF_BASEURL", "http://127.0.0.1:11435")
MODEL = os.environ.get("LF_MODEL", "qwen3.5:4b-q4_K_M")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "evidence", "benchmarks")
FIXT = os.path.join(ROOT, "benchmark", "fixtures", "vision_test.png")
os.makedirs(OUT, exist_ok=True)

# ---------- system memory via ctypes (cheap, no deps) ----------
class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

def avail_phys_mb():
    m = MEMORYSTATUSEX(); m.dwLength = ctypes.sizeof(m)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ullAvailPhys / (1024*1024)

def ollama_ws_mb():
    """Sum WorkingSet64 of all ollama* processes (MB), via a short PowerShell call."""
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-Process ollama* -ErrorAction SilentlyContinue | Measure-Object WorkingSet64 -Sum).Sum"],
            capture_output=True, text=True, timeout=10).stdout.strip()
        return (int(out) / (1024*1024)) if out else 0.0
    except Exception:
        return 0.0

class MemSampler(threading.Thread):
    def __init__(self, interval=0.5):
        super().__init__(daemon=True)
        self.interval = interval; self.stop_flag = False
        self.min_avail_mb = avail_phys_mb(); self.peak_ollama_mb = 0.0
        self._t = 0
    def run(self):
        while not self.stop_flag:
            self.min_avail_mb = min(self.min_avail_mb, avail_phys_mb())
            if self._t % 2 == 0:  # process RSS less often (subprocess cost)
                self.peak_ollama_mb = max(self.peak_ollama_mb, ollama_ws_mb())
            self._t += 1
            time.sleep(self.interval)
    def stop(self):
        self.stop_flag = True; self.join(timeout=3)

# ---------- HTTP ----------
def post(path, payload, timeout=600):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(BASE + path, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())

def get(path, timeout=15):
    with urllib.request.urlopen(BASE + path, timeout=timeout) as r:
        return json.loads(r.read().decode())

def generate(prompt, *, num_ctx=4096, num_predict=None, num_thread=None, think=False,
             fmt=None, images=None, system=None, keep_alive="5m"):
    opts = {"num_ctx": num_ctx, "temperature": 0}
    if num_predict is not None: opts["num_predict"] = num_predict
    if num_thread is not None: opts["num_thread"] = num_thread
    body = {"model": MODEL, "prompt": prompt, "stream": False, "think": think,
            "options": opts, "keep_alive": keep_alive}
    if fmt: body["format"] = fmt
    if images: body["images"] = images
    if system: body["system"] = system
    t0 = time.time()
    r = post("/api/generate", body)
    wall = time.time() - t0
    def ms(x): return (r.get(x, 0) or 0) / 1e6
    pe_tok = r.get("prompt_eval_count", 0) or 0
    ge_tok = r.get("eval_count", 0) or 0
    pe_ms = ms("prompt_eval_duration"); ge_ms = ms("eval_duration")
    return {
        "text": r.get("response", ""),
        "wall_s": round(wall, 3),
        "load_ms": round(ms("load_duration")),
        "prompt_tokens": pe_tok, "prompt_eval_ms": round(pe_ms),
        "prompt_tok_per_s": round(pe_tok / (pe_ms/1000), 2) if pe_ms else None,
        "gen_tokens": ge_tok, "gen_eval_ms": round(ge_ms),
        "gen_tok_per_s": round(ge_tok / (ge_ms/1000), 2) if ge_ms else None,
        "total_ms": round(ms("total_duration")),
    }

def placement():
    try:
        ps = get("/api/ps")
        if ps.get("models"):
            m = ps["models"][0]
            vram = m.get("size_vram", 0)
            return {"size_mb": round(m.get("size", 0)/(1024*1024)),
                    "size_vram_mb": round(vram/(1024*1024)),
                    "placement": "100% CPU" if vram == 0 else "GPU/partial"}
    except Exception as e:
        return {"error": str(e)}
    return {}

def timed(label, fn):
    """Run fn() with a memory sampler; attach mem + errors."""
    s = MemSampler(); s.start()
    rec = {"label": label, "ok": False, "error": None}
    try:
        rec.update(fn()); rec["ok"] = True
    except Exception as e:
        rec["error"] = f"{type(e).__name__}: {e}"
    finally:
        s.stop()
    rec["min_avail_ram_mb"] = round(s.min_avail_mb)
    rec["peak_ollama_ws_mb"] = round(s.peak_ollama_mb)
    return rec

# ---------- capability checks ----------
def check(cond): return "PASS" if cond else "FAIL"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()

    results = {"model": MODEL, "base_url": BASE, "host_cpu_threads": os.cpu_count(),
               "started_at": datetime.now(timezone.utc).isoformat(), "runs": {}}

    ver = get("/api/version"); results["ollama_version"] = ver.get("version")

    # 0) cold load: unload then first call
    try: post("/api/generate", {"model": MODEL, "keep_alive": 0, "prompt": ""})
    except Exception: pass
    time.sleep(2)
    results["runs"]["cold_load"] = timed("cold_load",
        lambda: generate("Say OK.", num_predict=5))
    results["placement_after_load"] = placement()

    # 1) throughput reps (fixed ~128-token generation, warm)
    thr = []
    for i in range(args.reps):
        r = generate("Write a concise 150-word explanation of what CSS flexbox is. Plain prose.",
                     num_predict=128)
        thr.append(r)
    results["runs"]["throughput_reps"] = {
        "label": "throughput_reps", "reps": thr,
        "gen_tok_per_s_median": round(statistics.median([x["gen_tok_per_s"] for x in thr if x["gen_tok_per_s"]]), 2),
        "gen_tok_per_s_mean": round(statistics.mean([x["gen_tok_per_s"] for x in thr if x["gen_tok_per_s"]]), 2),
        "prompt_tok_per_s_median": round(statistics.median([x["prompt_tok_per_s"] for x in thr if x["prompt_tok_per_s"]]), 2),
    }

    # 2) thread counts 4 vs 8
    results["runs"]["threads"] = {}
    for nt in ([4] if args.quick else [4, 8]):
        results["runs"]["threads"][f"num_thread_{nt}"] = timed(f"threads_{nt}",
            lambda nt=nt: generate("List 10 common HTML semantic tags, comma separated.",
                                   num_predict=96, num_thread=nt))

    # 3) context 4096 vs 8192 (8192 gated on memory)
    results["runs"]["context"] = {}
    results["runs"]["context"]["ctx_4096"] = timed("ctx_4096",
        lambda: generate("Summarize: React is a UI library.", num_ctx=4096, num_predict=48))
    if not args.quick and avail_phys_mb() > 4000:
        results["runs"]["context"]["ctx_8192"] = timed("ctx_8192",
            lambda: generate("Summarize: React is a UI library.", num_ctx=8192, num_predict=48))
    else:
        results["runs"]["context"]["ctx_8192"] = {"skipped": "insufficient available RAM (<4GB) or --quick"}

    # 4) thinking vs non-thinking
    results["runs"]["thinking"] = {
        "non_think": timed("non_think", lambda: generate(
            "A box has width 200 and padding 20 each side. What is total width with box-sizing content-box?",
            num_predict=64, think=False)),
        "think": timed("think", lambda: generate(
            "A box has width 200 and padding 20 each side. What is total width with box-sizing content-box?",
            num_predict=256, think=True)),
    }

    # ---- Capability tests (genuine model output) ----
    caps = {}

    def cap_react():
        r = generate("Return ONLY a TypeScript React function component named PrimaryButton in a ```tsx code block. "
                     "It takes props { label: string; onClick: () => void } and renders a <button>. No explanation.",
                     num_predict=300)
        t = r["text"]
        r["checks"] = {"has_tsx_or_code": check("```" in t or "tsx" in t.lower()),
                       "exports_component": check("PrimaryButton" in t and ("export" in t)),
                       "has_button": check("<button" in t.lower()),
                       "typed_props": check("label" in t and "onClick" in t)}
        return r
    caps["1_react_component"] = timed("1_react_component", cap_react)

    def cap_css():
        r = generate("Return ONLY CSS for a responsive 3-column grid that collapses to 1 column on screens "
                     "under 768px. Use a media query. No explanation.", num_predict=220)
        t = r["text"]
        r["checks"] = {"has_media_query": check("@media" in t),
                       "has_grid_or_flex": check("grid" in t.lower() or "flex" in t.lower()),
                       "mentions_768": check("768" in t)}
        return r
    caps["2_responsive_css"] = timed("2_responsive_css", cap_css)

    def cap_repair():
        broken = ("function Card(props) {\n"
                  "  return (\n    <div className=card>\n"
                  "      <h2>{props.title}</h2>\n"
                  "      <p>{props.body}\n"   # missing </p> and </div>, className not quoted
                  "  );\n}")
        r = generate("The following React component is broken. Return ONLY the corrected full component in a code block:\n\n"
                     + broken, num_predict=260)
        t = r["text"]
        r["checks"] = {"closes_p": check("</p>" in t),
                       "quotes_classname": check('className="card"' in t or "className='card'" in t),
                       "returns_jsx": check("<div" in t and "</div>" in t)}
        return r
    caps["3_repair_component"] = timed("3_repair_component", cap_repair)

    def cap_spec():
        r = generate("Follow this spec exactly and return ONLY CSS for a class .cta-btn:\n"
                     "- background color #1E40AF\n- border-radius 8px\n- font-family Inter\n- padding 12px 24px\n"
                     "No explanation.", num_predict=160)
        t = r["text"].lower()
        r["checks"] = {"color": check("#1e40af" in t),
                       "radius": check("8px" in t),
                       "font": check("inter" in t),
                       "padding": check("12px" in t and "24px" in t)}
        return r
    caps["4_follow_spec"] = timed("4_follow_spec", cap_spec)

    def cap_schema():
        schema = {"type": "object",
                  "properties": {"component": {"type": "string"},
                                 "props": {"type": "array", "items": {"type": "string"}},
                                 "hasState": {"type": "boolean"}},
                  "required": ["component", "props", "hasState"]}
        r = generate("Describe a React Counter component as JSON with keys: component (string), "
                     "props (array of strings), hasState (boolean).", num_predict=160, fmt="json")
        ok = False; err = None; parsed = None
        try:
            parsed = json.loads(r["text"])
            ok = (isinstance(parsed.get("component"), str)
                  and isinstance(parsed.get("props"), list)
                  and isinstance(parsed.get("hasState"), bool))
        except Exception as e:
            err = str(e)
        r["checks"] = {"valid_json": check(parsed is not None),
                       "schema_valid": check(ok), "parse_error": err}
        r["schema"] = schema
        return r
    caps["5_schema_structured"] = timed("5_schema_structured", cap_schema)

    def cap_vision():
        with open(FIXT, "rb") as f:
            b64 = base64.b64encode(f.read()).decode()
        r = generate("What text is shown in this image, and what is the background color (describe it)?",
                     num_predict=120, images=[b64])
        t = r["text"].lower()
        r["checks"] = {"reads_hello": check("hello" in t),
                       "sees_blue": check("blue" in t)}
        return r
    caps["6_vision"] = timed("6_vision", cap_vision)

    results["runs"]["capabilities"] = caps
    results["finished_at"] = datetime.now(timezone.utc).isoformat()

    with open(os.path.join(OUT, "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    # ---- summary.md ----
    L = []
    L.append(f"# M3 Benchmark Summary\n")
    L.append(f"- Model: `{MODEL}`  Ollama {results.get('ollama_version')}  Host threads: {results['host_cpu_threads']}")
    L.append(f"- Placement: **{results['placement_after_load'].get('placement')}** "
             f"(model {results['placement_after_load'].get('size_mb')} MB, vram {results['placement_after_load'].get('size_vram_mb')} MB)")
    cl = results["runs"]["cold_load"]
    L.append(f"- Cold load: {cl['load_ms']} ms; min avail RAM {cl['min_avail_ram_mb']} MB; peak ollama WS {cl['peak_ollama_ws_mb']} MB")
    tr = results["runs"]["throughput_reps"]
    L.append(f"- Throughput ({args.reps} reps): **gen {tr['gen_tok_per_s_median']} tok/s** (median), "
             f"prompt {tr['prompt_tok_per_s_median']} tok/s")
    L.append("\n## Threads")
    for k, v in results["runs"]["threads"].items():
        L.append(f"- {k}: gen {v.get('gen_tok_per_s')} tok/s  (min avail RAM {v.get('min_avail_ram_mb')} MB)")
    L.append("\n## Context")
    for k, v in results["runs"]["context"].items():
        if "skipped" in v: L.append(f"- {k}: skipped ({v['skipped']})")
        else: L.append(f"- {k}: gen {v.get('gen_tok_per_s')} tok/s  (peak ollama WS {v.get('peak_ollama_ws_mb')} MB)")
    L.append("\n## Thinking")
    for k, v in results["runs"]["thinking"].items():
        L.append(f"- {k}: gen {v.get('gen_tok_per_s')} tok/s, gen_tokens {v.get('gen_tokens')}")
    L.append("\n## Capability tests")
    for k, v in caps.items():
        chk = v.get("checks", {})
        passn = sum(1 for x in chk.values() if x == "PASS")
        tot = sum(1 for x in chk.values() if x in ("PASS", "FAIL"))
        L.append(f"- **{k}**: {'OK' if v.get('ok') else 'ERROR'} — checks {passn}/{tot} pass; "
                 f"gen {v.get('gen_tok_per_s')} tok/s; {chk}")
        if v.get("error"): L.append(f"    - error: {v['error']}")
    with open(os.path.join(OUT, "summary.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")

    print("\n".join(L))
    print(f"\nWrote {os.path.join(OUT,'results.json')} and summary.md")

if __name__ == "__main__":
    main()
