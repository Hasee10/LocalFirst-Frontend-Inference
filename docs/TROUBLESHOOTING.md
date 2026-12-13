# LocalForge — TROUBLESHOOTING & RECOVERY

## Health first
```powershell
.\scripts\forge.ps1 doctor
```
Shows the runtime, model, node/npm/python and free disk. Most problems show up here.

## Common issues
**"runtime not reachable / NOT running"**
- `.\scripts\forge.ps1 start` (or just run `generate` — it auto-starts). Check `runtime\server.log`.
- The engine uses `127.0.0.1:11435` (not the default 11434). It never exposes the endpoint off-host.

**Generation is slow**
- CPU inference is ~6 tok/s. A full site is a plan + one call per section (minutes, not seconds). This
  is expected. Watch the per-call log lines (`[compose-page] section_<id> ...`).
- Don't launch a second generation on the same machine — inference is single-model/single-parallel.

**A run ended with `result=ERROR` / `rolled_back`**
- The workspace is **non-destructively restored** from a pre-task snapshot; nothing is left half-written.
- Read the `[error] ...` line. Common causes: a spec rejected twice (contrast/enum/shape), output
  truncation, or the inference-call budget being exhausted (`BudgetError`) — all honest, logged failures.
- Fix the brief (more specific, real facts) or raise `-MaxRepairs 1`, and re-run.

**Browser gate failed (`pass=False`)**
- Open the failing gate in `evidence\...\verify_report.json`. Colour-contrast, overflow, keyboard,
  reduced-motion and genuine-3D are checked. The palette is AA by construction, so contrast failures
  usually mean a hand-edited spec; revert it or `refine`.

**Build failed (tsc/vite)**
- Re-run `cd frontend; npm run build` to see the TypeScript error. If it followed a hand-edit to a
  `src/generated/*` file, regenerate with `preview <project>` (it rewrites from the project spec).

**"project already exists" / "export dir already exists"**
- Both refuse to overwrite on purpose. Use a new name/dir, or `new <name> -Force` to replace a project.

**`npm` errors in PowerShell output but exit code 0**
- `npm` writes progress to stderr; that is not a failure. Avoid wrapping engine commands in `2>&1` —
  the scripts already handle streams. Check the real exit code / `verify_report.json`.

## Recovery (non-destructive)
- **Task recovery is NOT git** — each run snapshots workspace source before it writes and restores on
  failure. It never runs `git reset --hard`, `git clean`, or history edits.
- To undo a *committed* change, use `git revert` (a new commit). Never force-push or rewrite history.
- Your per-engineer projects live under `projects\` (git-ignored). Back them up by copying that folder
  or by `export`ing each project.

## When the model can't meet the bar
If a brief repeatedly fails to produce an acceptable section within the bounded budget, stop retrying
and narrow the brief (fewer sections, more specific facts/identity), or author the section yourself with
`create`/`patch` and register it. The engine reports the precise failure rather than faking a result.
