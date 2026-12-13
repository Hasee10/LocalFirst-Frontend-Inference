# LocalForge — QUICKSTART

Generate complete, professional frontends from a natural-language brief, entirely on your own machine.
**Zero paid inference. No Claude, Codex, Cursor or cloud model needed to operate.**

## Fresh-workstation install

The repository contains no runtime binaries and no model weights. `scripts/setup.py` provisions them
into the install folder: idempotent, resumable, and explicit about every download. It never changes
global Ollama settings: LocalForge's server always runs with process-scoped `OLLAMA_*` variables, its
own model store (`models\`) and its own port (127.0.0.1:11435).

**Prerequisites (install once):** Windows 10/11, PowerShell, **Git**, **Python 3.10+**,
**Node 18+** (npm included), **Microsoft Edge** (preinstalled on Windows; used by the browser checks),
**Ollama** (any recent install; only its binary is reused). Plan for about 5 GB free disk (model 3.1 GiB,
dependencies ~0.3 GB).

```powershell
git clone https://github.com/Hasee10/LocalFirst-Frontend-Inference D:\LocalFirst
cd D:\LocalFirst
```

Then run **one** of the following. Paths are examples; use your own.

```powershell
# A) Copy the model from another LocalForge/Ollama store you are authorised to use (USB drive, team
#    share, another install). Every blob's SHA-256 is verified; the source is only read.
python scripts\setup.py --ollama-bin "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" --copy-model-from "E:\localforge-models"
```

```powershell
# B) Download the model from the Ollama registry (explicit opt-in, about 3.3 GB).
python scripts\setup.py --ollama-bin "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" --pull-model
```

Useful options:

| Option | Effect |
|---|---|
| `--copy-runtime-from <Ollama install dir>` | copy the runtime into `runtime\ollama` instead of reusing its binary (~3 GB; fully self-contained) |
| `--with-retrieval` | optional MiniLM retrieval: Python deps installed project-locally into `runtime\pylib`, plus the 23.5 MB pinned, SHA-256-checked model. Without it the engine uses BM25. |
| `--install-chromium` | only if Edge is missing: Playwright Chromium (~150 MB) into `runtime\pw-browsers` |
| `--profile lite\|standard\|pro [--profile-model <tag>]` | choose this workstation's model profile (see `docs/MODELS.md`) |
| `--root <dir>` | install root, if not the checkout running the script |
| `--check` | report what is present or missing; change nothing |

Each step prints `OK`, `SKIP` (already done) or `FAIL` with the exact fix. After fixing a failure, run
the **same command again**; finished steps are skipped. The final line is `summary: READY`.

Then validate the model for real (bounded inference calls, a few minutes on CPU):

```powershell
.\scripts\forge.ps1 doctor -Probe
```

Notes:
- The reused Ollama binary may be shared with other Ollama installs. LocalForge only ever stops the
  server process it started (recorded PID, listening on 11435), never another install's server.
- To move projects elsewhere, set `$env:LF_PROJECTS`. To run from a different root, set `$env:LF_ROOT`
  (both process-scoped).
- What was tested: on 2026-12-13 a fresh clone from GitHub into an isolated folder on the reference
  laptop went from `FAIL` (no sources; nothing downloaded) to `READY` in 70 s with option A. It then
  passed 160 tests and generated, exported and built a site (`evidence/install_test/`). A real second
  workstation has **not** been tested yet.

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
