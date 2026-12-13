# LocalForge — QUICKSTART

Generate complete, professional frontends from a natural-language brief, entirely on your own machine.
**Zero paid inference. No Claude, Codex, Cursor or cloud model needed to operate.**

## Fresh-workstation install checklist
1. **Windows 10/11**, PowerShell. ~10 GB free on the drive you install to.
2. Install (once): **Node 18+**, **Python 3.10+**, **Git**, and **Ollama**.
3. Clone the repo and `cd` into it:
   ```powershell
   git clone https://github.com/Hasee10/LocalFirst-Frontend-Inference
   cd LocalFirst-Frontend-Inference
   ```
4. Install frontend deps (once, exact lockfile versions):
   ```powershell
   cd frontend; npm ci; cd ..
   ```
5. Make sure the local model `qwen3.5:4b-q4_K_M` is available to the runtime (the runtime serves on
   `127.0.0.1:11435`; it is independent of any other Ollama you may run on 11434).
6. Health check:
   ```powershell
   .\scripts\forge.ps1 doctor
   ```
   You should see the runtime, model, node, npm, python and free disk. If the runtime is "NOT running",
   `.\scripts\forge.ps1 start` (or just run `generate` — it auto-starts).

> Portable paths: the engine derives its root from the repo location. To install elsewhere, set
> `$env:LF_ROOT` (and optionally `$env:LF_PROJECTS` for where projects live).

## Your first website
```powershell
.\scripts\forge.ps1 doctor
.\scripts\forge.ps1 new acme
# write a brief (10-30 lines, see docs/PROMPT_PLAYBOOK.md) to projects\acme\BRIEF.md, then:
.\scripts\forge.ps1 generate projects\acme\BRIEF.md acme
.\scripts\forge.ps1 explore acme                 # 3 alternative compositions, 0 tokens, screenshots
.\scripts\forge.ps1 select acme 2 "why"          # optional: accept a candidate
.\scripts\forge.ps1 preview acme                 # builds + browser-verifies + screenshots
.\scripts\forge.ps1 export acme D:\handoff\acme  # standalone app; builds with no AI runtime
```
Refine one part without regenerating the rest (request files live in the project folder):
```powershell
.\scripts\forge.ps1 refine acme projects\acme\REFINE.md        # deterministic, e.g. "change the accent to #1F6F5C" (0 tokens)
.\scripts\forge.ps1 refine acme projects\acme\REFINE.md hero   # one model call, only the 'hero' section
```

## Stronger workstation?
```powershell
.\scripts\forge.ps1 profile standard -Model <a-model-you-installed> -NumCtx 8192
.\scripts\forge.ps1 doctor -Probe
```
See `docs/MODELS.md`.

## Offline check after setup (no Claude, no internet needed for generation)
1. Close every AI assistant. Disconnect the network if you want to prove it.
2. `.\scripts\forge.ps1 doctor` → runtime installed, model present.
3. `.\scripts\forge.ps1 generate examples\briefs\BRIEF_demoC_ops.md offline-check` → `result=PASS`.
4. `.\scripts\forge.ps1 export offline-check D:\tmp\offline-check` then `.\scripts\forge.ps1 stop`.
5. In the export: `npm ci --offline` (works when the npm cache was filled during install), then
   `npm run build` and `npm run preview`. The site renders with no AI process running.

## What to expect
- Lite profile on a 4-core laptop CPU: ~5–6 generated tokens/s. A six-section site is 7 calls
  (~1,300 generated tokens, ~10 minutes). Explore/select/preview/export cost no inference.
- Every result must pass a production build (tsc + vite) and real browser gates (accessibility,
  responsive, keyboard, reduced-motion, genuine 3D) before it is accepted; otherwise it is rolled back.
- See `docs/ENGINEER_GUIDE.md` for the full workflow, `docs/PROMPT_PLAYBOOK.md` for writing briefs,
  and `docs/TROUBLESHOOTING.md` if something stalls.
