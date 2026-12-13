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
4. Install frontend deps (once):
   ```powershell
   cd frontend; npm install; cd ..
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

## Your first website in five commands
```powershell
.\scripts\forge.ps1 doctor
.\scripts\forge.ps1 new acme
# write a brief (a few sentences) to frontend\BRIEF_acme.md, then:
.\scripts\forge.ps1 generate frontend\BRIEF_acme.md acme
.\scripts\forge.ps1 preview acme        # builds + browser-verifies + screenshots (evidence\verify)
.\scripts\forge.ps1 export acme C:\sites\acme   # self-contained, builds with no AI runtime
```
Refine one part without regenerating the rest:
```powershell
# deterministic (0 model tokens):
.\scripts\forge.ps1 refine acme frontend\REFINE.md         # e.g. "change the accent to #1F6F5C"
# model-driven (one section only):
.\scripts\forge.ps1 refine acme frontend\REFINE.md hero    # regenerates just the 'hero' section
```

## What to expect
- CPU inference is ~6 tokens/sec. A full multi-section site is a page plan plus one call per section
  (~1,000–1,600 generated tokens total); budget a few minutes per site. COMPOSE is the fast path.
- Every result must pass a production build (tsc + vite) and real browser gates (accessibility,
  responsive, keyboard, reduced-motion, genuine 3D) before it is accepted; otherwise it is rolled back.
- See `docs/ENGINEER_GUIDE.md` for the full workflow, `docs/PROMPT_PLAYBOOK.md` for writing briefs,
  and `docs/TROUBLESHOOTING.md` if something stalls.
