"""Hardware diagnostic + model capability probes (Phase A).

hardware()  — CPU, RAM, GPU/VRAM (when detectable), disk, without third-party packages.
inventory() — models actually present in the isolated runtime (/api/tags), never downloads anything.
probe()     — REAL capability checks against one installed model: availability, structured (JSON-schema)
              output, explicit stop reasons, streaming, context capacity, image input. Each probe is a
              small bounded inference call; results are recorded verbatim, nothing is assumed from a tag.
recommend() — a profile recommendation from measured hardware + what is installed.
"""
from __future__ import annotations
import base64, json, os, platform, shutil, struct, subprocess, sys, time, urllib.request, zlib
from .core import LF_ROOT


# ------------------------------------------------------------------------------------------ hardware
def _ps(cmd: str) -> str:
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True,
                           timeout=30)
        return r.stdout.strip()
    except Exception:
        return ""


def _ram_gb() -> tuple[float | None, float | None]:
    if sys.platform == "win32":
        import ctypes

        class MEMSTAT(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
        m = MEMSTAT(); m.dwLength = ctypes.sizeof(MEMSTAT)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return round(m.ullTotalPhys / 2**30, 1), round(m.ullAvailPhys / 2**30, 1)
    try:  # Linux
        info = dict(l.split(":", 1) for l in open("/proc/meminfo"))
        kb = lambda k: int(info[k].split()[0])  # noqa: E731
        return round(kb("MemTotal") / 2**20, 1), round(kb("MemAvailable") / 2**20, 1)
    except Exception:
        pass
    try:  # macOS (total only)
        total = int(subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True).stdout)
        return round(total / 2**30, 1), None
    except Exception:
        return None, None


def _cpu() -> dict:
    name = platform.processor() or platform.machine()
    if sys.platform == "win32":
        n = _ps("(Get-CimInstance Win32_Processor | Select-Object -First 1).Name")
        name = n or name
    elif os.path.isfile("/proc/cpuinfo"):
        for line in open("/proc/cpuinfo"):
            if line.startswith("model name"):
                name = line.split(":", 1)[1].strip(); break
    flags = ""
    if os.path.isfile("/proc/cpuinfo"):
        flags = open("/proc/cpuinfo").read()
    return {"name": name.strip(), "logical_cores": os.cpu_count(),
            "avx2": ("avx2" in flags) if flags else None}


def _gpus() -> list[dict]:
    gpus: list[dict] = []
    if shutil.which("nvidia-smi"):
        r = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True)
        for line in r.stdout.strip().splitlines():
            parts = [p.strip() for p in line.split(",")]
            if len(parts) == 2:
                gpus.append({"name": parts[0], "vram_gb": round(float(parts[1]) / 1024, 1),
                             "source": "nvidia-smi", "dedicated": True})
    if sys.platform == "win32" and not gpus:
        raw = _ps("Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM | ConvertTo-Json")
        try:
            items = json.loads(raw) if raw else []
            items = items if isinstance(items, list) else [items]
            for it in items:
                ram = it.get("AdapterRAM") or 0
                nm = it.get("Name") or "?"
                # iGPUs and virtual/remote display adapters are not inference accelerators.
                integrated = any(k in nm.lower() for k in ("intel", "uhd", "iris", "microsoft basic",
                                                           "virtual", "parsec", "remote", "displaylink"))
                # AdapterRAM is a 32-bit field (caps at 4 GB) and reports shared memory for iGPUs.
                gpus.append({"name": nm, "vram_gb": round(ram / 2**30, 1) if ram else None,
                             "source": "Win32_VideoController (AdapterRAM unreliable >4 GB)",
                             "dedicated": not integrated})
        except Exception:
            pass
    return gpus


def hardware() -> dict:
    total, avail = _ram_gb()
    du = shutil.disk_usage(LF_ROOT)
    osname = f"{platform.system()} {platform.release()}"
    if sys.platform == "win32":
        try:
            build = int(platform.version().split(".")[-1])
            osname = f"Windows {'11' if build >= 22000 else platform.release()} (build {build})"
        except ValueError:
            pass
    return {"os": osname, "cpu": _cpu(),
            "ram_total_gb": total, "ram_available_gb": avail, "gpus": _gpus(),
            "disk_free_gb": round(du.free / 2**30, 1), "disk_path": LF_ROOT,
            "python": platform.python_version()}


# ------------------------------------------------------------------------------------------ runtime
def _http(base: str, path: str, payload: dict | None = None, timeout: int = 600):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(base.rstrip("/") + path, data=data,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def inventory(base: str) -> list[dict]:
    try:
        tags = _http(base, "/api/tags", timeout=8)
    except Exception:
        return []
    out = []
    for m in tags.get("models", []):
        d = m.get("details", {}) or {}
        out.append({"name": m.get("name"), "size_gb": round((m.get("size") or 0) / 2**30, 2),
                    "params": d.get("parameter_size"), "quant": d.get("quantization_level"),
                    "family": d.get("family"), "capabilities": m.get("capabilities"),
                    "declared_context": d.get("context_length")})
    return out


def _png_red(size: int = 32) -> str:
    """A tiny solid-red PNG generated in-process (no external asset)."""
    raw = b"".join(b"\x00" + b"\xd0\x20\x20" * size for _ in range(size))
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
    return base64.b64encode(png).decode()


def probe(base: str, model: str, num_ctx: int = 4096, context_fill: float = 0.7) -> dict:
    """Run real, bounded capability probes. Returns a dict of {probe: {ok, detail, ...}}."""
    res: dict = {"model": model, "num_ctx": num_ctx, "at": time.strftime("%Y-%m-%dT%H:%M:%S"), "probes": {}}
    P = res["probes"]
    inv = {m["name"]: m for m in inventory(base)}
    if model not in inv:
        P["availability"] = {"ok": False, "detail": f"{model!r} not installed in the isolated store"}
        return res
    P["availability"] = {"ok": True, "detail": inv[model]}
    gen = lambda body, t=600: _http(base, "/api/generate", {"model": model, "stream": False,  # noqa: E731
                                                           "think": False, "keep_alive": "5m", **body}, t)

    # 1) structured output (JSON-schema constrained decoding)
    schema = {"type": "object", "properties": {"color": {"type": "string", "enum": ["red", "blue"]},
              "count": {"type": "integer"}}, "required": ["color", "count"]}
    t0 = time.time()
    try:
        r = gen({"prompt": "Return color red and count 3.", "format": schema,
                 "options": {"num_ctx": num_ctx, "temperature": 0, "num_predict": 60}})
        obj = json.loads(r.get("response", ""))
        ok = obj.get("color") in ("red", "blue") and isinstance(obj.get("count"), int)
        P["structured_output"] = {"ok": ok, "detail": obj, "s": round(time.time() - t0, 1),
                                  "load_ms": round((r.get("load_duration") or 0) / 1e6)}
    except Exception as e:
        P["structured_output"] = {"ok": False, "detail": str(e)}

    # 2) explicit stop reasons: a capped generation must report 'length'; a short one 'stop'
    try:
        a = gen({"prompt": "Count from 1 to 200 separated by commas.", "format": None,
                 "options": {"num_ctx": num_ctx, "temperature": 0, "num_predict": 12}})
        b = gen({"prompt": "Reply with the single word: yes", "format": None,
                 "options": {"num_ctx": num_ctx, "temperature": 0, "num_predict": 40}})
        P["stop_reasons"] = {"ok": a.get("done_reason") == "length" and b.get("done_reason") == "stop",
                             "detail": {"capped": a.get("done_reason"), "natural": b.get("done_reason"),
                                        "capped_eval": a.get("eval_count")}}
    except Exception as e:
        P["stop_reasons"] = {"ok": False, "detail": str(e)}

    # 3) streaming (NDJSON chunks + a final done record with counts)
    try:
        req = urllib.request.Request(base.rstrip("/") + "/api/generate", headers={"Content-Type": "application/json"},
                                     data=json.dumps({"model": model, "prompt": "Name three colors.",
                                                      "stream": True, "think": False,
                                                      "options": {"num_ctx": num_ctx, "num_predict": 24}}).encode())
        chunks, final = 0, {}
        with urllib.request.urlopen(req, timeout=300) as r:
            for line in r:
                if not line.strip():
                    continue
                c = json.loads(line.decode())
                chunks += 1
                if c.get("done"):
                    final = c; break
        P["streaming"] = {"ok": chunks > 2 and bool(final.get("eval_count")),
                          "detail": {"chunks": chunks, "done_reason": final.get("done_reason"),
                                     "eval_count": final.get("eval_count")}}
    except Exception as e:
        P["streaming"] = {"ok": False, "detail": str(e)}

    # 4) context capacity: fill ~context_fill of num_ctx; a code word at the START must be recalled
    try:
        # Calibrated on qwen3.5 (2026-12-13): this repeated filler tokenizes at ~1.0 token/word.
        filler_words = int(num_ctx * context_fill)
        filler = " ".join(["the quiet river passes the stone bridge near the old mill"] * (filler_words // 11))
        prompt = (f"The secret code word is HELIOTROPE. Remember it.\n\n{filler}\n\n"
                  "What was the secret code word? Answer with the word only.")
        t0 = time.time()
        r = gen({"prompt": prompt, "format": None,
                 "options": {"num_ctx": num_ctx, "temperature": 0, "num_predict": 16}}, 900)
        pe = r.get("prompt_eval_count") or 0
        recalled = "HELIOTROPE" in (r.get("response") or "").upper()
        P["context_capacity"] = {"ok": recalled and pe >= int(num_ctx * context_fill * 0.8),
                                 "detail": {"prompt_tokens": pe, "target_ctx": num_ctx, "recalled": recalled,
                                            "s": round(time.time() - t0, 1),
                                            "prompt_tok_per_s": round(pe / max(1e-6, (r.get("prompt_eval_duration") or 1) / 1e9), 1)}}
    except Exception as e:
        P["context_capacity"] = {"ok": False, "detail": str(e)}

    # 5) image input (only when the runtime declares vision; otherwise reported as not applicable)
    caps = inv[model].get("capabilities") or []
    if "vision" in caps:
        try:
            r = gen({"prompt": "What single color fills this image? Answer with one word.", "images": [_png_red()],
                     "format": None, "options": {"num_ctx": num_ctx, "temperature": 0, "num_predict": 12}})
            ans = (r.get("response") or "").strip().lower()
            P["image_input"] = {"ok": "red" in ans, "detail": {"answer": ans[:40]}}
        except Exception as e:
            P["image_input"] = {"ok": False, "detail": str(e)}
    else:
        P["image_input"] = {"ok": None, "detail": "model does not declare vision (not applicable)"}

    # generation speed from the structured probe's companion: measure one short free generation
    try:
        r = gen({"prompt": "Write two sentences about bridges.", "format": None,
                 "options": {"num_ctx": num_ctx, "temperature": 0, "num_predict": 64}})
        ev, ed = r.get("eval_count") or 0, (r.get("eval_duration") or 0) / 1e9
        res["gen_tok_per_s"] = round(ev / ed, 2) if ed else None
    except Exception:
        res["gen_tok_per_s"] = None
    required = ["availability", "structured_output", "stop_reasons", "context_capacity"]
    res["compatible"] = all(P.get(k, {}).get("ok") for k in required)
    return res


# ------------------------------------------------------------------------------------- recommendation
def recommend(hw: dict, installed: list[str], profiles: dict) -> dict:
    vram = max([g.get("vram_gb") or 0 for g in hw.get("gpus", []) if g.get("dedicated")] or [0])
    ram = hw.get("ram_total_gb") or 0
    if vram >= 12:
        rec, why = "pro", f"dedicated GPU with ~{vram} GB VRAM"
    elif vram >= 8 or ram >= 32:
        rec, why = "standard", f"{ram} GB RAM" + (f", {vram} GB VRAM" if vram else "")
    else:
        rec, why = "lite", f"{ram} GB RAM, no dedicated inference GPU detected"
    model = profiles["profiles"][rec].get("model")
    note = ""
    if rec != "lite" and not model:
        note = (f"configure a model for '{rec}' (forge.ps1 profile {rec} -Model <tag>) and probe it; "
                f"until then use 'lite'.")
    elif model and model not in installed:
        note = f"model {model!r} for '{rec}' is not installed in the isolated store."
    return {"profile": rec, "reason": why, "note": note}
