#!/usr/bin/env python3
"""forge — the single documented entry point for the LocalForge local frontend engine.

    python agent/forge.py compose --brief frontend/BRIEF_x.md   # primary: spec -> assembled primitives
    python agent/forge.py patch   --task  frontend/TASK_x.md --target src/Foo.tsx   # secondary: edits
    python agent/forge.py create  --task  frontend/TASK_x.md --target src/Foo.tsx   # fallback: novel file

Ordinary use needs no Claude session and no manual multi-command PowerShell: one brief, one command.
Every mode reuses the same safety boundary, build + browser gates, bounded repair, and non-destructive
rollback. Portable: the project root is derived from this file's location (override with env LF_ROOT);
inference uses the isolated endpoint (override with env LF_BASEURL, default 127.0.0.1:11435).
"""
from __future__ import annotations
import argparse, os, re, sys, urllib.request, json
from pathlib import Path


def ensure_runtime(base_url: str) -> str:
    """Fail fast with a clear message if the isolated runtime is not reachable."""
    try:
        with urllib.request.urlopen(base_url.rstrip("/") + "/api/version", timeout=8) as r:
            return json.loads(r.read().decode()).get("version", "?")
    except Exception as e:
        raise SystemExit(f"[forge] local runtime not reachable at {base_url} ({e}).\n"
                         f"        Start it first:  .\\scripts\\forge.ps1 start")


def _project_root_guard() -> Path:
    env = os.environ.get("LF_ROOT")
    root = Path(env).resolve() if env else Path(__file__).resolve().parent.parent
    if not (root / "agent" / "localforge").is_dir() or not (root / "frontend").is_dir():
        raise SystemExit(f"[forge] not a LocalForge checkout: {root} (expected agent/ and frontend/)")
    sys.path.insert(0, str(root / "agent"))
    return root


def _input_roots(root: Path, workspace: Path) -> list[Path]:
    """Where briefs/tasks/refine requests may be read from. Private inputs belong in projects/<name>/
    (git-ignored); examples/briefs holds the sanitized, published demo briefs; frontend/ is legacy."""
    from localforge import project as proj
    return [Path(proj.projects_root()).resolve(), (root / "examples").resolve(), workspace.resolve()]


def _task_file(root: Path, workspace: Path, rel_or_abs: str) -> str:
    p = Path(rel_or_abs)
    if not p.is_absolute():
        p = root / p
    p = p.resolve()
    roots = _input_roots(root, workspace)
    if not p.is_file() or p.suffix.lower() != ".md" or not any(r in p.parents for r in roots):
        raise SystemExit("[forge] task/brief must be an existing .md file inside one of: "
                         + ", ".join(str(r) for r in roots))
    return str(p)


_KIND_DEFAULTS = {"create": 1200, "patch": 500, "compose": 650, "page": 700, "refine": 700}


def build_cfg(root: Path, task_file: str, *, max_output_tokens: int | None, max_repairs: int,
              allow_corrective: bool = False, allowed_write_dirs=None, browser: bool = True,
              max_files: int = 1, budget_override: int | None = None, kind: str = "page",
              profile: str | None = None, model: str | None = None):
    """Build the agent config from the effective model PROFILE (lite/standard/pro). The profile sets the
    model, context and per-call-kind output caps; explicit CLI values still win."""
    from localforge.core import AgentConfig, Limits
    from localforge import profiles as profs
    try:
        prof = profs.resolve(profile, model)
    except profs.ProfileError as e:
        raise SystemExit(f"[forge] {e}")
    cap_key = {"page": "section_max_tokens", "refine": "refine_max_tokens", "patch": "patch_max_tokens",
               "create": "create_max_tokens", "compose": "section_max_tokens"}[kind]
    if max_output_tokens is None:
        max_output_tokens = int(prof.get(cap_key) or _KIND_DEFAULTS[kind])
    if kind == "page" and budget_override:
        budget_override = int(prof.get("page_call_budget") or budget_override)
    if kind == "refine" and budget_override:
        budget_override = int(prof.get("refine_call_budget") or budget_override)
    workspace = root / "frontend"
    browser_cmd = (["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                    str(root / "scripts" / "verify-frontend.ps1"), "-SkipBuild"] if browser else [])
    # Hard total inference-call budget: initial + (corrective per attempt) + repairs, + small margin.
    budget = budget_override if budget_override else (
        1 + (1 if allow_corrective else 0) + max_repairs * (2 if allow_corrective else 1) + 1)
    print(f"[forge] profile={prof['name']} model={prof['model']} ctx={prof['num_ctx']} "
          f"cap={max_output_tokens} call-budget={budget} stream={bool(prof.get('stream'))}")
    return AgentConfig(
        workspace=str(workspace), task_file=task_file,
        base_url=os.environ.get("LF_BASEURL", "http://127.0.0.1:11435"),
        model=prof["model"], num_ctx=int(prof["num_ctx"]),
        use_skills=True,
        allowed_write_dirs=list(allowed_write_dirs or ["src"]),
        limits=Limits(max_files_per_run=max_files, max_repair_attempts=max_repairs,
                      max_output_tokens=max_output_tokens,
                      allow_corrective=allow_corrective, max_total_inference_calls=budget),
        evidence_dir=str(root / "evidence" / "agent_runs"),
        validation_commands=[["npm.cmd", "run", "build"]],
        browser_verify_command=browser_cmd,
        profile=prof,
    )


def cmd_create(args, root: Path) -> int:
    from localforge.modes import CreateAgent
    workspace = root / "frontend"
    task_file = _task_file(root, workspace, args.task)
    target = args.target.replace("\\", "/")
    if not re.fullmatch(r"src/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.(?:tsx|ts|jsx|js|css)", target):
        raise SystemExit("[forge] --target must be one explicit frontend src/ source path")
    cfg = build_cfg(root, task_file, max_output_tokens=args.max_output_tokens,
                    max_repairs=args.max_repairs,
                    allow_corrective=args.allow_corrective or args.max_repairs > 0,
                    browser=not args.no_browser, kind="create", profile=args.profile)
    ensure_runtime(cfg.base_url)
    agent = CreateAgent(cfg, target=target, allow_svg=args.allow_svg, edit=args.edit)
    report = agent.run()
    return 0 if report.get("result") == "PASS" else 1


def cmd_patch(args, root: Path) -> int:
    from localforge.modes import PatchAgent
    workspace = root / "frontend"
    task_file = _task_file(root, workspace, args.task)
    target = args.target.replace("\\", "/")
    if not re.fullmatch(r"src/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.(?:tsx|ts|jsx|js|css)", target):
        raise SystemExit("[forge] --target must be one explicit frontend src/ source path")
    cfg = build_cfg(root, task_file, max_output_tokens=args.max_output_tokens,
                    max_repairs=args.max_repairs,
                    allow_corrective=args.allow_corrective or args.max_repairs > 0,
                    browser=not args.no_browser, kind="patch", profile=args.profile)
    ensure_runtime(cfg.base_url)
    report = PatchAgent(cfg, target=target, allow_svg=args.allow_svg).run()
    return 0 if report.get("result") == "PASS" else 1


def cmd_compose(args, root: Path) -> int:
    from localforge.modes import ComposeAgent
    workspace = root / "frontend"
    brief = _task_file(root, workspace, args.brief)
    cfg = build_cfg(root, brief, max_output_tokens=args.max_output_tokens,
                    max_repairs=args.max_repairs,
                    allow_corrective=args.allow_corrective or args.max_repairs > 0,
                    browser=not args.no_browser, kind="compose", profile=args.profile)
    ensure_runtime(cfg.base_url)
    report = ComposeAgent(cfg).run()
    return 0 if report.get("result") == "PASS" else 1


def cmd_compose_page(args, root: Path) -> int:
    from localforge.compose_page import ComposePageAgent
    from localforge import project as proj
    brief = _task_file(root, root / "frontend", args.brief)
    if args.project:
        if not proj.exists(args.project):
            proj.create(args.project, brief=open(brief, encoding="utf-8").read()[:500])
        proj.set_active(args.project)
    cfg = build_cfg(root, brief, max_output_tokens=args.max_output_tokens, max_repairs=args.max_repairs,
                    allow_corrective=args.allow_corrective or args.max_repairs > 0,
                    browser=not args.no_browser, budget_override=24,
                    kind="page", profile=args.profile)
    ensure_runtime(cfg.base_url)
    guard_generated(root, getattr(args, "force", False))
    if args.project:
        bp = Path(proj.project_dir(args.project)) / "BRIEF.md"
        if not bp.is_file():      # keep the brief with its (private) project for explore/status/audit
            bp.write_text(open(brief, encoding="utf-8").read(), encoding="utf-8")
    report = ComposePageAgent(cfg, project=args.project).run()
    if report.get("result") == "PASS":
        stamp_generated(root)
    return 0 if report.get("result") == "PASS" else 1


def cmd_replay(args, root: Path) -> int:
    """Re-apply the CURRENT validators/composer/gates to a recorded compose-page run's model outputs
    (zero inference). For runs that failed on a foundation or gate defect that has since been fixed."""
    from localforge.compose_page import ComposePageAgent
    from localforge.client import ReplayClient
    from localforge import project as proj
    run = Path(args.run)
    if not run.is_absolute():
        run = root / run
    plan_rec = next((p for p in (run / "infer_001_plan.json", run / "infer_001_app_plan.json") if p.is_file()), None)
    if plan_rec is None:
        raise SystemExit(f"[forge] {run} is not a recorded compose-page/app run "
                         "(no infer_001_plan.json / infer_001_app_plan.json)")
    rec = json.loads(plan_rec.read_text(encoding="utf-8"))
    prompt = rec["request"]["prompt"]
    head = "APPLICATION BRIEF:\n" if "APPLICATION BRIEF:\n" in prompt else "BRAND / DESIGN BRIEF:\n"
    brief_text = prompt.split(head, 1)[1]
    for marker in ("\n\nPAGE KIND:", "\nRELEVANT DESIGN VOCABULARY", "\n\nAllowed section types:",
                   "\n\nREQUIRED BY THE BRIEF"):
        brief_text = brief_text.split(marker)[0]
    if not proj.exists(args.project):
        proj.create(args.project)
    proj.set_active(args.project)
    bp = Path(proj.project_dir(args.project)) / "BRIEF.md"
    if not bp.is_file():
        bp.write_text(brief_text.lstrip("﻿"), encoding="utf-8")
    cfg = build_cfg(root, str(bp), max_output_tokens=None, max_repairs=0, allow_corrective=False,
                    browser=not args.no_browser, budget_override=24, kind="page")
    guard_generated(root, args.force)
    agent = ComposePageAgent(cfg, project=args.project)
    # Runs recorded before V5 planned applications as PageSpecs (first call tagged 'plan'): replay them
    # through that same legacy path so recorded outputs stay reproducible.
    agent.legacy_app = rec.get("tag") == "plan"
    agent.client = ReplayClient(str(run), agent.run_dir)
    agent._say(f"[replay] re-applying current validators/composer/gates to {run.name} (0 inference tokens)")
    report = agent.run()
    if report.get("result") == "PASS":
        stamp_generated(root)
        proj.add_history(args.project, {"event": "replay", "source_run": run.name})
    return 0 if report.get("result") == "PASS" else 1


def cmd_refine(args, root: Path) -> int:
    from localforge.compose_page import RefinePageAgent
    from localforge import project as proj
    if not proj.exists(args.project):
        raise SystemExit(f"[forge] no such project {args.project!r}; generate it first")
    proj.set_active(args.project)
    req = _task_file(root, root / "frontend", args.request)
    cfg = build_cfg(root, req, max_output_tokens=args.max_output_tokens, max_repairs=args.max_repairs,
                    allow_corrective=args.allow_corrective or args.max_repairs > 0,
                    browser=not args.no_browser, budget_override=6,
                    kind="refine", profile=args.profile)
    ensure_runtime(cfg.base_url)
    guard_generated(root, getattr(args, "force", False))
    report = RefinePageAgent(cfg, project=args.project, section=args.section).run()
    if report.get("result") == "PASS":
        stamp_generated(root)
    return 0 if report.get("result") == "PASS" else 1


def cmd_new(args, root: Path) -> int:
    from localforge import project as proj
    d = proj.create(args.name, force=args.force)
    proj.set_active(args.name)
    print(f"[forge] created project {proj.safe_name(args.name)!r} -> {d} (now active)")
    return 0


def cmd_list(args, root: Path) -> int:
    from localforge import project as proj
    act = proj.active()
    names = proj.list_projects()
    if not names:
        print("[forge] no projects yet (create one: forge.ps1 new <name>)")
        return 0
    for n in names:
        print(("* " if n == act else "  ") + n)
    return 0


# --------------------------------------------------------------- manual-edit protection (V4)
def _gen_path(root: Path) -> Path:
    return root / "frontend" / "src" / "generated" / "pageSpec.ts"


def _sha(text: str) -> str:
    import hashlib
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def guard_generated(root: Path, force: bool = False) -> None:
    """Refuse to overwrite src/generated/pageSpec.ts if an engineer hand-edited it since the engine last
    wrote it (edits belong in projects/<name>/page.spec.json; `forge adopt` imports them)."""
    from localforge import project as proj
    gp = _gen_path(root)
    if force or not gp.is_file():
        return
    cur = gp.read_text(encoding="utf-8")
    if "Neutral seed" in cur.split("\n", 1)[0]:
        return
    stamp = Path(proj.projects_root()) / ".last_written.sha256"
    last = stamp.read_text(encoding="utf-8").strip() if stamp.is_file() else None
    if last and last != _sha(cur):
        raise SystemExit("[forge] src/generated/pageSpec.ts was edited by hand since LocalForge wrote it; "
                         "refusing to overwrite. Import the edits with: forge.ps1 adopt <project>  "
                         "(or re-run with -Force to discard them).")


def stamp_generated(root: Path) -> None:
    from localforge import project as proj
    gp = _gen_path(root)
    if gp.is_file():
        (Path(proj.projects_root()) / ".last_written.sha256").write_text(_sha(gp.read_text(encoding="utf-8")),
                                                                        encoding="utf-8")


def cmd_preview(args, root: Path) -> int:
    from localforge import project as proj, compose_page as cp
    if not proj.exists(args.project):
        raise SystemExit(f"[forge] no such project {args.project!r}")
    spec = proj.load_spec(args.project)
    if spec is None:
        raise SystemExit(f"[forge] project {args.project!r} has no page yet; generate first")
    guard_generated(root, getattr(args, "force", False))
    proj.set_active(args.project)
    out = _gen_path(root)
    out.write_text(cp.page_spec_ts(spec), encoding="utf-8")
    stamp_generated(root)
    print(f"[forge] active project = {args.project}; wrote {out.relative_to(root)}")
    return 0


def cmd_adopt(args, root: Path) -> int:
    """Import hand edits made in src/generated/pageSpec.ts into the project's accepted spec."""
    from localforge import project as proj, preferences as pref
    gp = _gen_path(root)
    text = gp.read_text(encoding="utf-8")
    body = re.split(r"export const pageSpec: (?:PageSpec|ApplicationSpec) =", text, maxsplit=1)
    if len(body) != 2:
        raise SystemExit("[forge] pageSpec.ts is not in the generated format; edit projects/<name>/page.spec.json instead")
    try:
        spec = json.loads(body[1].strip().rstrip(";"))
    except json.JSONDecodeError as e:
        raise SystemExit(f"[forge] cannot parse hand-edited pageSpec.ts as JSON ({e}); fix it or edit page.spec.json")
    if spec.get("kind") == "application":
        from localforge import compose_app as ca
        problems = ca.validate_app_spec(spec)
        if problems:
            raise SystemExit("[forge] hand-edited application spec is invalid; not adopted:\n  - "
                             + "\n  - ".join(problems[:12]))
    old = proj.load_spec(args.project) or {}
    n = pref.diff_count(old, spec)
    proj.save_spec(args.project, spec)
    proj.add_history(args.project, {"event": "adopt-manual-edits", "changed_values": n})
    stamp_generated(root)
    print(f"[forge] adopted {n} hand-edited value(s) into projects/{args.project}/page.spec.json")
    return 0


def cmd_explore(args, root: Path) -> int:
    """Zero-token design exploration: n compositions of the accepted content, built once, screenshotted
    at identical viewports, ranked by the deterministic heuristic. The engineer then selects one."""
    import subprocess, time as _t
    from localforge import project as proj, design_rules as dr, compose_page as cp, profiles as profs
    spec = proj.load_spec(args.project)
    if spec is None:
        raise SystemExit(f"[forge] project {args.project!r} has no accepted page; generate first")
    if spec.get("kind") == "application":
        raise SystemExit("[forge] explore composes marketing art directions; for an application use refine "
                         "(theme/density/accent are zero-token) or the in-app light/dark toggle.")
    n = args.n or int(profs.resolve().get("candidates", 3))
    brief_p = Path(proj.project_dir(args.project)) / "BRIEF.md"
    brief = brief_p.read_text(encoding="utf-8") if brief_p.is_file() else proj.load_meta(args.project).get("brief", "")
    cands = dr.candidates(spec, brief, n)
    cdir = Path(proj.project_dir(args.project)) / "candidates"
    created = _t.strftime("%Y-%m-%dT%H:%M:%S")
    for c in cands:
        d = cdir / str(c["index"]); d.mkdir(parents=True, exist_ok=True)
        (d / "page.spec.json").write_text(json.dumps(c["page"], indent=2), encoding="utf-8")
        (d / "decisions.json").write_text(json.dumps({"created": created, "decisions": c["decisions"],
                                                      "score": c["score"]}, indent=2), encoding="utf-8")
    gen = root / "frontend" / "src" / "generated" / "candidates.ts"
    gen.write_text("// GENERATED by forge explore (git-ignored). Deterministic compositions of ONE accepted\n"
                   "// content plan - zero inference tokens. View with ?candidate=N.\n"
                   "import type { PageSpec } from '../foundation/page'\n\n"
                   f"export const candidates: PageSpec[] = {json.dumps([c['page'] for c in cands], indent=2, ensure_ascii=False)}\n",
                   encoding="utf-8")
    print(f"[explore] {len(cands)} candidates for {args.project!r} (0 inference tokens):")
    for c in sorted(cands, key=lambda c: -c["score"]["score"]):
        print(f"  #{c['index']}  score={c['score']['score']:3d}  {c['decisions']['summary']}")
    if args.no_shots:
        return 0
    ws = root / "frontend"
    if subprocess.run(["npm.cmd", "run", "build"], cwd=ws).returncode != 0:
        raise SystemExit("[explore] build failed; candidates saved but not rendered")
    port = 4174
    prev = subprocess.Popen(["npm.cmd", "run", "preview", "--", "--port", str(port), "--strictPort"], cwd=ws,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        import urllib.request
        for _ in range(60):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{port}", timeout=2); break
            except Exception:
                _t.sleep(0.5)
        env = dict(os.environ, BASE_URL=f"http://127.0.0.1:{port}", OUT_DIR=str(cdir), CANDIDATES=str(len(cands)))
        r = subprocess.run(["node", "tests/shoot.mjs"], cwd=ws, env=env)
    finally:
        subprocess.run(["taskkill", "/PID", str(prev.pid), "/T", "/F"], capture_output=True)
    print(f"[explore] screenshots: {cdir}\\<N>\\screenshot_<width>.png   select: forge.ps1 select {args.project} <N>")
    return r.returncode


def _decide(args, root: Path, accepted: bool) -> int:
    import time as _t
    from localforge import project as proj, preferences as pref, design_rules as dr
    d = Path(proj.project_dir(args.project)) / "candidates" / str(args.candidate)
    if not (d / "page.spec.json").is_file():
        raise SystemExit(f"[forge] no candidate {args.candidate} for {args.project!r}; run explore first")
    cand = json.loads((d / "page.spec.json").read_text(encoding="utf-8"))
    meta = json.loads((d / "decisions.json").read_text(encoding="utf-8"))
    created = _t.mktime(_t.strptime(meta["created"], "%Y-%m-%dT%H:%M:%S"))
    brief_p = Path(proj.project_dir(args.project)) / "BRIEF.md"
    ev = {"event": "select" if accepted else "reject", "candidate": args.candidate,
          "reason": args.reason or "", "seconds_to_decision": round(_t.time() - created),
          "brief_hash": pref.brief_hash(brief_p.read_text(encoding="utf-8") if brief_p.is_file() else ""),
          "features": pref.features(cand), "score": dr.score(cand)["score"],
          "checks_failed": [c["check"] for c in dr.score(cand)["checks"] if not c["ok"]]}
    vr = d / "verify_report.json"
    if vr.is_file():
        ev["verification_pass"] = json.loads(vr.read_text(encoding="utf-8")).get("pass")
    if accepted:
        old = proj.load_spec(args.project) or {}
        ev["values_changed_vs_previous"] = pref.diff_count(old, cand)
        proj.save_spec(args.project, cand)
        proj.add_history(args.project, {"event": "select-candidate", "candidate": args.candidate,
                                        "direction": cand.get("tokens", {}).get("direction")})
    path = pref.record(args.project, ev)
    print(f"[forge] {'selected' if accepted else 'rejected'} candidate {args.candidate}; preference logged -> {path}")
    if accepted:
        print(f"[forge] now: forge.ps1 preview {args.project}   (renders + verifies the selected design)")
    return 0


def cmd_select(args, root: Path) -> int:
    return _decide(args, root, True)


def cmd_reject(args, root: Path) -> int:
    return _decide(args, root, False)


def cmd_status(args, root: Path) -> int:
    from localforge import project as proj, profiles as profs, preferences as pref
    name = args.project or proj.active()
    try:
        prof = profs.resolve(); print(f"profile : {prof['name']} ({prof['model']}, ctx {prof['num_ctx']})")
    except profs.ProfileError as e:
        print(f"profile : INVALID - {e}")
    print(f"active  : {proj.active() or '-'}")
    if not name:
        return 0
    meta = proj.load_meta(name); spec = proj.load_spec(name)
    print(f"project : {name}  created {meta.get('created')}")
    if spec and spec.get("kind") == "application":
        print(f"app     : {spec.get('brand')}  theme={spec['theme']['mode']}/{spec['theme']['density']}  "
              f"views={[v['id'] for v in spec['views']]}")
        print(f"widgets : {[w['id'] for v in spec['views'] for w in v['widgets']]}  (refine one with: refine PROJECT REQUEST.md <widget-id>)")
    elif spec:
        print(f"page    : {spec.get('brand')}  direction={spec.get('tokens', {}).get('direction')}  "
              f"sections={[s['id'] + ':' + s['type'] for s in spec.get('sections', [])]}")
    else:
        print("page    : (none yet - generate first)")
    for h in meta.get("history", [])[-5:]:
        print(f"history : {h}")
    fb = pref.load(name)
    if fb:
        print(f"feedback: {len(fb)} decision(s) recorded (projects/{name}/feedback.jsonl)")
    return 0



def cmd_export(args, root: Path) -> int:
    from localforge import compose_page as cp
    try:
        dest = cp.export_project(root, args.project, Path(args.dir).resolve())
    except Exception as e:
        raise SystemExit(f"[forge] {e}")
    print(f"[forge] exported {args.project!r} -> {dest}")
    print("[forge] build it independently (no AI runtime needed):  npm install && npm run build")
    return 0


def cmd_doctor(args, root: Path) -> int:
    from localforge import doctor, profiles as profs
    base = os.environ.get("LF_BASEURL", "http://127.0.0.1:11435")
    hw = doctor.hardware()
    inv = doctor.inventory(base)
    allp = profs.load_all()
    print(f"LocalForge doctor  (root: {root})")
    print(f"  os      : {hw['os']}  python {hw['python']}")
    print(f"  cpu     : {hw['cpu']['name']}  ({hw['cpu']['logical_cores']} logical cores)")
    print(f"  ram     : {hw['ram_total_gb']} GB total, {hw['ram_available_gb']} GB available")
    for g in hw["gpus"] or [{"name": "none detected"}]:
        print(f"  gpu     : {g.get('name')}  vram={g.get('vram_gb')} GB  dedicated={g.get('dedicated')}")
    print(f"  disk    : {hw['disk_free_gb']} GB free on {hw['disk_path']}")
    if inv:
        for mdl in inv:
            print(f"  model   : {mdl['name']}  {mdl['params']} {mdl['quant']}  {mdl['size_gb']} GB  "
                  f"caps={','.join(mdl['capabilities'] or [])}")
    else:
        print("  runtime : NOT reachable at " + base + " (start: forge.ps1 start) - model inventory unknown")
    rec = doctor.recommend(hw, [m["name"] for m in inv], allp)
    try:
        cur = profs.resolve()
        cur_s = f"{cur['name']} ({cur['model']}, ctx {cur['num_ctx']})"
    except profs.ProfileError as e:
        cur, cur_s = None, f"INVALID - {e}"
    print(f"  profile : current = {cur_s}")
    print(f"  advice  : recommended = {rec['profile']} ({rec['reason']})" + (f"; {rec['note']}" if rec['note'] else ""))
    out = {"hardware": hw, "inventory": inv, "recommendation": rec,
           "current_profile": cur and {k: cur[k] for k in ("name", "model", "num_ctx")}}
    code = 0
    if args.probe:
        model = args.model or (cur and cur["model"])
        if not model:
            raise SystemExit("[forge] no model to probe (select a profile/model first)")
        ctx = args.num_ctx or (cur and int(cur["num_ctx"])) or 4096
        print(f"[probe] {model} @ ctx {ctx} - real bounded inference calls; this takes a few minutes on CPU ...")
        pr = doctor.probe(base, model, ctx)
        for k, v in pr["probes"].items():
            flag = "PASS" if v.get("ok") else ("n/a " if v.get("ok") is None else "FAIL")
            print(f"  {flag}  {k:18s} {json.dumps(v.get('detail'))[:150]}")
        print(f"  gen speed: {pr.get('gen_tok_per_s')} tok/s   compatible={pr['compatible']}")
        out["probe"] = pr
        pdir = root / "runtime" / "probes"
        pdir.mkdir(parents=True, exist_ok=True)
        (pdir / (re.sub(r"[^A-Za-z0-9._-]", "_", model) + f"_ctx{ctx}.json")).write_text(
            json.dumps(pr, indent=2), encoding="utf-8")
        code = 0 if pr["compatible"] else 1
    if args.json:
        Path(args.json).write_text(json.dumps(out, indent=2), encoding="utf-8")
    return code


def cmd_profile(args, root: Path) -> int:
    from localforge import profiles as profs, doctor
    try:
        if args.name:
            if args.model:
                installed = [m["name"] for m in doctor.inventory(os.environ.get("LF_BASEURL", "http://127.0.0.1:11435"))]
                if installed and args.model not in installed:
                    raise SystemExit(f"[forge] model {args.model!r} is not installed in the isolated store "
                                     f"(installed: {installed}). Nothing is downloaded automatically.")
            prof = profs.select(args.name, args.model, args.num_ctx)
            print(f"[forge] profile set: {prof['name']}  model={prof['model']}  ctx={prof['num_ctx']}")
            print("[forge] validate it with: forge.ps1 doctor -Probe")
        else:
            prof = profs.resolve()
            print(json.dumps({k: v for k, v in prof.items() if not k.startswith("_")}, indent=2))
    except profs.ProfileError as e:
        raise SystemExit(f"[forge] {e}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(prog="forge", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)

    c = sub.add_parser("create", help="fallback: generate a genuinely novel small source file (raw)")
    c.add_argument("--task", required=True, help="task Markdown file inside frontend/")
    c.add_argument("--target", required=True, help="explicit target, e.g. src/StatusPill.tsx")
    c.add_argument("--allow-svg", action="store_true", help="permit inline SVG (off by default)")
    c.add_argument("--edit", action="store_true", help="include current target source for editing")
    c.add_argument("--max-output-tokens", type=int, default=None)
    c.add_argument("--max-repairs", type=int, choices=(0, 1), default=1)
    c.add_argument("--allow-corrective", action="store_true",
                   help="permit one corrective inference retry even when --max-repairs 0")
    c.add_argument("--no-browser", action="store_true", help="skip browser gates (build only)")

    p = sub.add_parser("patch", help="secondary: targeted exact-match edits to an existing file")
    p.add_argument("--task", required=True, help="change-request Markdown file inside frontend/")
    p.add_argument("--target", required=True, help="existing file to edit, e.g. src/EngineStatus.tsx")
    p.add_argument("--allow-svg", action="store_true", help="permit SVG in the edited result")
    p.add_argument("--max-output-tokens", type=int, default=None)
    p.add_argument("--max-repairs", type=int, choices=(0, 1), default=1)
    p.add_argument("--allow-corrective", action="store_true",
                   help="permit one corrective inference retry even when --max-repairs 0")
    p.add_argument("--no-browser", action="store_true", help="skip browser gates (build only)")

    m = sub.add_parser("compose", help="primary: local model emits a design spec; foundation assembles it")
    m.add_argument("--brief", required=True, help="brand/design brief Markdown file inside frontend/")
    m.add_argument("--max-output-tokens", type=int, default=None)
    m.add_argument("--max-repairs", type=int, choices=(0, 1), default=1)
    m.add_argument("--allow-corrective", action="store_true",
                   help="permit one corrective inference retry even when --max-repairs 0")
    m.add_argument("--no-browser", action="store_true", help="skip browser gates (build only)")

    pg = sub.add_parser("compose-page", help="PRIMARY V3: plan + generate a complete multi-section site")
    pg.add_argument("--brief", required=True, help="brand/design brief Markdown file inside frontend/")
    pg.add_argument("--project", help="save the page spec into projects/<name> (enables refine/export)")
    pg.add_argument("--max-output-tokens", type=int, default=None)
    pg.add_argument("--max-repairs", type=int, choices=(0, 1), default=0)
    pg.add_argument("--allow-corrective", action="store_true",
                    help="permit one corrective inference retry per call even when --max-repairs 0")
    pg.add_argument("--no-browser", action="store_true", help="skip browser gates (build only)")
    pg.add_argument("--force", action="store_true", help="overwrite hand edits in src/generated/pageSpec.ts")

    rf = sub.add_parser("refine", help="refine ONE section of a project (zero-token when deterministic)")
    rf.add_argument("--project", required=True, help="project name")
    rf.add_argument("--request", required=True, help="refinement request Markdown file inside frontend/")
    rf.add_argument("--section", help="section id to regenerate (not needed for deterministic edits)")
    rf.add_argument("--max-output-tokens", type=int, default=None)
    rf.add_argument("--max-repairs", type=int, choices=(0, 1), default=0)
    rf.add_argument("--allow-corrective", action="store_true")
    rf.add_argument("--no-browser", action="store_true", help="skip browser gates (build only)")
    rf.add_argument("--force", action="store_true", help="overwrite hand edits in src/generated/pageSpec.ts")

    nw = sub.add_parser("new", help="create a new independent project")
    nw.add_argument("--name", required=True)
    nw.add_argument("--force", action="store_true", help="overwrite an existing project")

    sub.add_parser("list", help="list projects (active marked with *)")

    pv = sub.add_parser("preview", help="make a project active: write its PageSpec into the app")
    pv.add_argument("--project", required=True)
    pv.add_argument("--force", action="store_true", help="overwrite hand edits in src/generated/pageSpec.ts")

    ex = sub.add_parser("export", help="export a self-contained, runtime-independent buildable copy")
    ex.add_argument("--project", required=True)
    ex.add_argument("--dir", required=True, help="destination directory (must not exist)")

    rp = sub.add_parser("replay", help="re-validate + re-render a recorded run's model outputs (0 tokens)")
    rp.add_argument("--run", required=True, help="evidence/agent_runs/<timestamp> of a compose-page run")
    rp.add_argument("--project", required=True)
    rp.add_argument("--no-browser", action="store_true")
    rp.add_argument("--force", action="store_true")

    exp = sub.add_parser("explore", help="zero-token design candidates of the accepted page (+ screenshots)")
    exp.add_argument("--project", required=True)
    exp.add_argument("--n", type=int, help="number of candidates (default: profile setting)")
    exp.add_argument("--no-shots", action="store_true", help="save candidates without building/screenshotting")
    for nm, hp in (("select", "accept a candidate as the project's page (logs the preference)"),
                   ("reject", "record that a candidate was rejected (and why)")):
        sp = sub.add_parser(nm, help=hp)
        sp.add_argument("--project", required=True)
        sp.add_argument("--candidate", type=int, required=True)
        sp.add_argument("--reason", help="why (stored locally in feedback.jsonl)")
    ad = sub.add_parser("adopt", help="import hand edits from src/generated/pageSpec.ts into the project")
    ad.add_argument("--project", required=True)
    st = sub.add_parser("status", help="profile, active project, page summary, history")
    st.add_argument("--project")

    dr = sub.add_parser("doctor", help="hardware + runtime + model inventory + profile recommendation")
    dr.add_argument("--probe", action="store_true", help="run REAL capability probes on the profile model")
    dr.add_argument("--model", help="probe this installed model instead of the profile's")
    dr.add_argument("--num-ctx", type=int, help="context size to probe (default: profile num_ctx)")
    dr.add_argument("--json", help="also write the full diagnostic JSON to this path")

    pf = sub.add_parser("profile", help="show or select this workstation's model profile")
    pf.add_argument("name", nargs="?", choices=("lite", "standard", "pro"))
    pf.add_argument("--model", help="local model tag to use for this profile (must be installed)")
    pf.add_argument("--num-ctx", type=int)

    for sp in (c, p, m, pg, rf):
        sp.add_argument("--profile", choices=("lite", "standard", "pro"),
                        help="model profile for this run (default: workstation setting)")

    args = ap.parse_args()
    root = _project_root_guard()
    dispatch = {"create": cmd_create, "patch": cmd_patch, "compose": cmd_compose,
                "compose-page": cmd_compose_page, "refine": cmd_refine,
                "new": cmd_new, "list": cmd_list, "preview": cmd_preview, "export": cmd_export,
                "doctor": cmd_doctor, "profile": cmd_profile, "explore": cmd_explore, "select": cmd_select,
                "reject": cmd_reject, "adopt": cmd_adopt, "status": cmd_status,
                "replay": cmd_replay}
    fn = dispatch.get(args.mode)
    if fn:
        return fn(args, root)
    ap.error(f"unknown mode {args.mode!r}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
