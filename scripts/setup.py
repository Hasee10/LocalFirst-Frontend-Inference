#!/usr/bin/env python3
"""LocalForge workstation setup: idempotent, resumable, explicit about every download.

Run from the repository root (or pass --root). Each step checks what is already present and skips
it; re-running the same command after fixing a failure continues where it stopped.

    python scripts/setup.py --ollama-bin "C:/Users/me/AppData/Local/Programs/Ollama/ollama.exe" \
        --copy-model-from "D:/other-store/models"            # authorised copy, SHA-256 verified
    python scripts/setup.py --ollama-bin <exe> --pull-model   # explicit 3.3 GB registry download
    python scripts/setup.py --check                          # report only, change nothing

Steps: toolchain -> runtime -> model -> frontend deps -> browser -> optional retrieval -> profile -> doctor.
Never touches global Ollama settings (only process-scoped OLLAMA_* for the isolated server on
127.0.0.1:11435), never writes outside the install root, never downloads a model without --pull-model.
"""
from __future__ import annotations
import argparse, hashlib, json, os, shutil, subprocess, sys, time, urllib.request
from pathlib import Path

MODEL_DEFAULT = "qwen3.5:4b-q4_K_M"
PORT = 11435
MINILM_REV = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
MINILM_FILES = {  # file -> (url path, sha256, bytes)
    "model_quint8_avx2.onnx": ("onnx/model_quint8_avx2.onnx",
                               "b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21", 23046789),
    "tokenizer.json": ("tokenizer.json", "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037", 466247),
}
RETRIEVAL_PIP = ["onnxruntime==1.23.2", "tokenizers==0.23.1", "numpy==2.2.6"]
RESULTS: list[tuple[str, str, str]] = []


def step(name: str, status: str, detail: str = "") -> None:
    RESULTS.append((name, status, detail))
    print(f"[setup] {status:8s} {name}" + (f" - {detail}" if detail else ""), flush=True)


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run(cmd, cwd=None, env=None, check=True) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, env=env, check=check, capture_output=True, text=True)


def local_cfg(root: Path) -> dict:
    p = root / "config" / "local.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}


def save_local_cfg(root: Path, cfg: dict) -> None:
    p = root / "config" / "local.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(cfg, indent=2), encoding="utf-8")


# ----------------------------------------------------------------------------------------- steps
def check_toolchain() -> bool:
    ok = True
    if sys.version_info < (3, 10):
        step("python >= 3.10", "FAIL", sys.version.split()[0]); ok = False
    else:
        step("python >= 3.10", "OK", sys.version.split()[0])
    for tool, args, minimum in (("node", ["--version"], 18), ("git", ["--version"], None)):
        exe = shutil.which(tool)
        if not exe:
            step(tool, "FAIL", f"not found on PATH; install {tool}"); ok = False; continue
        v = run([exe, *args], check=False).stdout.strip()
        if minimum and tool == "node":
            try:
                if int(v.lstrip("v").split(".")[0]) < minimum:
                    step(tool, "FAIL", f"{v} < v{minimum}"); ok = False; continue
            except ValueError:
                pass
        step(tool, "OK", v)
    npm = shutil.which("npm.cmd") or shutil.which("npm")
    step("npm", "OK" if npm else "FAIL", run([npm, "--version"], check=False).stdout.strip() if npm else "not found")
    return ok and bool(npm)


def ensure_runtime(root: Path, a) -> Path | None:
    copied = root / "runtime" / "ollama" / ("ollama.exe" if os.name == "nt" else "ollama")
    cfg = local_cfg(root)
    if a.ollama_bin:
        exe = Path(a.ollama_bin).expanduser().resolve()
        if not exe.is_file():
            step("runtime", "FAIL", f"--ollama-bin {exe} does not exist"); return None
        if not a.check:
            cfg["ollama_bin"] = str(exe); save_local_cfg(root, cfg)
        step("runtime", "OK", f"using existing binary {exe} (recorded in config/local.json; settings stay process-scoped)")
        return exe
    if a.copy_runtime_from:
        src = Path(a.copy_runtime_from).expanduser().resolve()
        if not (src / copied.name).is_file():
            step("runtime", "FAIL", f"{src} has no {copied.name}"); return None
        if copied.is_file():
            step("runtime", "SKIP", f"already copied at {copied.parent}")
        elif not a.check:
            print(f"[setup] copying runtime {src} -> {copied.parent} (no files outside the install root are changed) ...")
            shutil.copytree(src, copied.parent, dirs_exist_ok=True)
            step("runtime", "OK", f"copied to {copied.parent}")
        return copied
    if cfg.get("ollama_bin") and Path(cfg["ollama_bin"]).is_file():
        step("runtime", "SKIP", f"configured: {cfg['ollama_bin']}"); return Path(cfg["ollama_bin"])
    if copied.is_file():
        step("runtime", "SKIP", f"present: {copied}"); return copied
    found = shutil.which("ollama")
    hint = f" (found one on PATH: --ollama-bin \"{found}\")" if found else ""
    step("runtime", "FAIL", "no Ollama binary. Install Ollama, then pass --ollama-bin <path to ollama.exe>"
         f" or --copy-runtime-from <ollama install dir>{hint}")
    return None


def model_present(store: Path, tag: str) -> bool:
    name, _, ver = tag.partition(":")
    return (store / "manifests" / "registry.ollama.ai" / "library" / name / (ver or "latest")).is_file()


def copy_model(src_store: Path, dst_store: Path, tag: str) -> str:
    """Authorised copy of ONE model (manifest + referenced blobs) between Ollama stores, verifying each
    blob's SHA-256 against its content-addressed name. Source is only read."""
    name, _, ver = tag.partition(":")
    ver = ver or "latest"
    man = src_store / "manifests" / "registry.ollama.ai" / "library" / name / ver
    if not man.is_file():
        raise RuntimeError(f"{tag} not found in {src_store} (expected {man})")
    m = json.loads(man.read_text(encoding="utf-8"))
    digests = [m["config"]["digest"]] + [l["digest"] for l in m.get("layers", [])]
    (dst_store / "blobs").mkdir(parents=True, exist_ok=True)
    total = 0
    for d in digests:
        fn = d.replace(":", "-")
        s, t = src_store / "blobs" / fn, dst_store / "blobs" / fn
        if not s.is_file():
            raise RuntimeError(f"missing blob {fn} in source store")
        if not (t.is_file() and t.stat().st_size == s.stat().st_size and sha256(t) == fn.split("-", 1)[1]):
            shutil.copy2(s, t)
        got = sha256(t)
        if got != fn.split("-", 1)[1]:
            t.unlink(missing_ok=True)
            raise RuntimeError(f"SHA-256 mismatch for {fn} after copy (removed); source may be corrupt")
        total += t.stat().st_size
    tman = dst_store / "manifests" / "registry.ollama.ai" / "library" / name / ver
    tman.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(man, tman)
    return f"{len(digests)} blobs, {total / 2**30:.2f} GiB, all SHA-256 verified"


def isolated_env(root: Path) -> dict:
    env = dict(os.environ)
    env.update({"OLLAMA_MODELS": str(root / "models"), "OLLAMA_HOST": f"127.0.0.1:{PORT}", "OLLAMA_NO_CLOUD": "1",
                "OLLAMA_NUM_PARALLEL": "1", "OLLAMA_MAX_LOADED_MODELS": "1"})
    (root / "runtime" / "tmp").mkdir(parents=True, exist_ok=True)
    env["TMP"] = env["TEMP"] = str(root / "runtime" / "tmp")
    return env


def runtime_up() -> bool:
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/version", timeout=3); return True
    except Exception:
        return False


def ensure_model(root: Path, exe: Path | None, a) -> bool:
    store = root / "models"
    tag = a.model
    if model_present(store, tag):
        step("model", "SKIP", f"{tag} already in {store}"); return True
    if a.check:
        step("model", "MISSING", f"{tag} not in {store}"); return False
    if a.copy_model_from:
        try:
            step("model", "OK", f"copied {tag}: " + copy_model(Path(a.copy_model_from).expanduser().resolve(), store, tag))
            return True
        except Exception as e:
            step("model", "FAIL", str(e)); return False
    if a.pull_model:
        if exe is None:
            step("model", "FAIL", "cannot pull without a runtime"); return False
        print(f"[setup] --pull-model: downloading {tag} (~3.3 GB for the default) from the Ollama registry into {store}")
        started = None
        if not runtime_up():
            if runtime_port_busy():
                step("model", "FAIL", f"port {PORT} is busy with another process"); return False
            started = subprocess.Popen([str(exe), "serve"], env=isolated_env(root), stdout=subprocess.DEVNULL,
                                       stderr=subprocess.DEVNULL)
            for _ in range(60):
                if runtime_up():
                    break
                time.sleep(0.5)
        try:
            req = urllib.request.Request(f"http://127.0.0.1:{PORT}/api/pull", json.dumps({"model": tag}).encode(),
                                         {"Content-Type": "application/json"})
            last = ""
            with urllib.request.urlopen(req, timeout=7200) as r:
                for line in r:
                    ev = json.loads(line)
                    if ev.get("error"):
                        raise RuntimeError(ev["error"])
                    st = ev.get("status", "")
                    if st != last:
                        print(f"[setup]   {st}", flush=True); last = st
            ok = model_present(store, tag)
            step("model", "OK" if ok else "FAIL", f"pulled {tag}" if ok else "pull finished but manifest missing")
            return ok
        except Exception as e:
            step("model", "FAIL", f"pull failed: {e} (re-run the same command to resume)"); return False
        finally:
            if started:
                started.terminate()
    step("model", "FAIL", f"{tag} not installed. Use --copy-model-from <ollama store> (authorised copy, verified) "
         "or --pull-model (explicit ~3.3 GB download). Nothing was downloaded.")
    return False


def runtime_port_busy() -> bool:
    import socket
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", PORT)) == 0


def ensure_npm(root: Path, a) -> bool:
    fe = root / "frontend"
    if (fe / "node_modules" / ".package-lock.json").is_file() and not a.reinstall_npm:
        step("frontend deps", "SKIP", "node_modules present (use --reinstall-npm to force npm ci)"); return True
    if a.check:
        step("frontend deps", "MISSING", "run setup without --check"); return False
    env = dict(os.environ, NPM_CONFIG_CACHE=str(root / "runtime" / "npm-cache"), PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD="1")
    npm = shutil.which("npm.cmd") or shutil.which("npm")
    r = run([npm, "ci", "--no-audit", "--no-fund"], cwd=fe, env=env, check=False)
    step("frontend deps", "OK" if r.returncode == 0 else "FAIL",
         "npm ci (exact lockfile)" if r.returncode == 0 else r.stderr.strip()[-400:])
    return r.returncode == 0


def ensure_browser(root: Path, a) -> bool:
    edge = [Path(os.environ.get("ProgramFiles(x86)", "")) / "Microsoft/Edge/Application/msedge.exe",
            Path(os.environ.get("ProgramFiles", "")) / "Microsoft/Edge/Application/msedge.exe"]
    if any(p.is_file() for p in edge):
        step("browser", "OK", "Microsoft Edge found (used by the verification gates)"); return True
    pw = root / "runtime" / "pw-browsers"
    if pw.is_dir() and any(pw.iterdir()):
        step("browser", "SKIP", f"Playwright Chromium present in {pw}"); return True
    if a.install_chromium and not a.check:
        env = dict(os.environ, PLAYWRIGHT_BROWSERS_PATH=str(pw))
        npx = shutil.which("npx.cmd") or shutil.which("npx")
        r = run([npx, "playwright", "install", "chromium"], cwd=root / "frontend", env=env, check=False)
        step("browser", "OK" if r.returncode == 0 else "FAIL", f"Chromium installed into {pw}" if r.returncode == 0 else r.stderr[-300:])
        return r.returncode == 0
    step("browser", "FAIL", "no Edge; pass --install-chromium (explicit ~150 MB download into runtime/pw-browsers)")
    return False


def ensure_retrieval(root: Path, a) -> None:
    if not a.with_retrieval:
        step("retrieval (optional)", "SKIP", "not requested; engine uses BM25 (pass --with-retrieval for MiniLM)"); return
    lib = root / "runtime" / "pylib"
    have = True
    try:
        sys.path.insert(0, str(lib))
        import onnxruntime, tokenizers, numpy  # noqa: F401
    except Exception:
        have = False
    if not have and not a.check:
        r = run([sys.executable, "-m", "pip", "install", "--target", str(lib), *RETRIEVAL_PIP], check=False)
        if r.returncode != 0:
            step("retrieval deps", "FAIL", r.stderr.strip()[-300:]); return
        step("retrieval deps", "OK", f"installed into {lib} (project-local, not global)")
    elif have:
        step("retrieval deps", "SKIP", "onnxruntime/tokenizers/numpy importable")
    mdir = root / "models" / "micro" / "all-MiniLM-L6-v2" / MINILM_REV
    mdir.mkdir(parents=True, exist_ok=True)
    for fn, (rel, sha, size) in MINILM_FILES.items():
        p = mdir / fn
        if p.is_file() and sha256(p) == sha:
            step(f"retrieval model {fn}", "SKIP", "present, SHA-256 verified"); continue
        if a.check:
            step(f"retrieval model {fn}", "MISSING", ""); continue
        url = f"https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/{MINILM_REV}/{rel}"
        tmp = p.with_suffix(p.suffix + ".part")
        urllib.request.urlretrieve(url, tmp)
        if sha256(tmp) != sha or tmp.stat().st_size != size:
            tmp.unlink(missing_ok=True)
            step(f"retrieval model {fn}", "FAIL", "SHA-256/size mismatch; removed"); continue
        tmp.replace(p)
        step(f"retrieval model {fn}", "OK", f"{size / 1e6:.1f} MB, SHA-256 verified (pinned revision {MINILM_REV[:7]})")


def ensure_profile(root: Path, a) -> None:
    cfg = local_cfg(root)
    if a.profile:
        if a.check:
            step("profile", "INFO", f"would set {a.profile}"); return
        cfg["profile"] = a.profile
        if a.profile_model:
            cfg.setdefault("models", {})[a.profile] = a.profile_model
        save_local_cfg(root, cfg)
        step("profile", "OK", f"{a.profile}" + (f" (model {a.profile_model})" if a.profile_model else ""))
    else:
        step("profile", "SKIP", f"current: {cfg.get('profile', 'lite (default)')}")


def doctor(root: Path, exe: Path | None) -> bool:
    started = None
    if exe and not runtime_up() and not runtime_port_busy():
        started = subprocess.Popen([str(exe), "serve"], env=isolated_env(root), stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL)
        for _ in range(60):
            if runtime_up():
                break
            time.sleep(0.5)
    try:
        r = run([sys.executable, str(root / "agent" / "forge.py"), "doctor"], env=dict(os.environ, LF_ROOT=str(root)),
                check=False)
        print(r.stdout)
        ok = r.returncode == 0 and "NOT reachable" not in r.stdout
        step("doctor", "OK" if ok else "WARN", "runtime reachable, inventory listed" if ok else "see doctor output")
        return ok
    finally:
        if started:
            started.terminate()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent), help="install root (repo checkout)")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--ollama-bin", help="reuse an existing Ollama binary (no copy)")
    g.add_argument("--copy-runtime-from", help="copy an Ollama install directory into runtime/ollama")
    m = ap.add_mutually_exclusive_group()
    m.add_argument("--copy-model-from", help="Ollama model store to copy the model from (SHA-256 verified)")
    m.add_argument("--pull-model", action="store_true", help="EXPLICITLY download the model from the registry")
    ap.add_argument("--model", default=MODEL_DEFAULT)
    ap.add_argument("--with-retrieval", action="store_true", help="optional MiniLM (~23.5 MB + ~60 MB Python deps)")
    ap.add_argument("--install-chromium", action="store_true", help="install Playwright Chromium if Edge is absent")
    ap.add_argument("--profile", choices=("lite", "standard", "pro"))
    ap.add_argument("--profile-model", help="model tag for --profile standard/pro (must be installed)")
    ap.add_argument("--reinstall-npm", action="store_true")
    ap.add_argument("--skip-doctor", action="store_true")
    ap.add_argument("--check", action="store_true", help="report only; change nothing")
    a = ap.parse_args()
    root = Path(a.root).resolve()
    if not (root / "agent" / "forge.py").is_file() or not (root / "frontend" / "package.json").is_file():
        print(f"[setup] {root} is not a LocalForge checkout"); return 2
    print(f"[setup] install root: {root}  (mode: {'check only' if a.check else 'apply'})")
    ok = check_toolchain()
    exe = ensure_runtime(root, a)
    ok &= exe is not None
    ok &= ensure_model(root, exe, a)
    ok &= ensure_npm(root, a)
    ok &= ensure_browser(root, a)
    ensure_retrieval(root, a)
    ensure_profile(root, a)
    if ok and not a.skip_doctor and not a.check:
        doctor(root, exe)
    failed = [r for r in RESULTS if r[1] in ("FAIL", "MISSING")]
    print("\n[setup] summary: " + ("READY" if not failed else f"{len(failed)} step(s) need attention"))
    for n, s, d in failed:
        print(f"  - {n}: {d}")
    if not failed:
        print("[setup] next: .\\scripts\\forge.ps1 doctor -Probe   then   .\\scripts\\forge.ps1 new <name>")
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
