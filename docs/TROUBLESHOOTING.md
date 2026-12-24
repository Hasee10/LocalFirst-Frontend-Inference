# LocalForge — TROUBLESHOOTING & RECOVERY

## Health first
```powershell
.\scripts\forge.ps1 doctor
```
Shows the runtime, model, node/npm/python and free disk. Most problems show up here.

## Installation (scripts\setup.py)

Run `python scripts\setup.py --check` to see what is present without changing anything. Every failure
prints its fix; re-run the same command after fixing it (completed steps are skipped).

| Message | Fix |
|---|---|
| `runtime - no Ollama binary` | Install Ollama, then pass `--ollama-bin <path to ollama.exe>` (the hint shows one found on PATH), or `--copy-runtime-from <Ollama install dir>`. |
| `model - ... not installed` | `--copy-model-from <store>` (an Ollama `models` folder that contains `manifests\registry.ollama.ai\library\qwen3.5\4b-q4_K_M`) or `--pull-model`. Nothing downloads without `--pull-model`. |
| `SHA-256 mismatch ... removed` | The source blob is corrupt. Copy from another source; the bad file was deleted and the model is not registered. |
| `pull failed` | Network or registry issue. Re-run; Ollama resumes partial downloads. |
| `port 11435 is busy` | Another LocalForge install is running. `.\scripts\forge.ps1 stop` in that install, or stop that process. |
| `frontend deps` FAIL | Check Node 18+ and network (or a filled npm cache at `runtime\npm-cache`), then `--reinstall-npm`. |
| `browser` FAIL | Install Microsoft Edge, or pass `--install-chromium`. |
| `retrieval model ... mismatch` | Re-run `--with-retrieval`. The engine keeps working with BM25 meanwhile. |

To undo an install, delete the clone folder. Setup writes nothing outside it, except Ollama's own
per-user key file, which any Ollama server creates on first start.

## Common issues
**"runtime not reachable / NOT running"**
- `.\scripts\forge.ps1 start` (or just run `generate` — it auto-starts). Check `runtime\server.log`.
- The engine uses `127.0.0.1:11435` (not the default 11434). It never exposes the endpoint off-host.

**`doctor -Probe` reports `compatible=False`**
- Read which probe failed. `structured_output` or `stop_reasons` failing means the model or runtime
  cannot be driven safely; pick another model. `context_capacity` failing means lower `-NumCtx` for that
  profile. `image_input` is advisory.

**Standard/Pro "has no model configured"**
- By design. Install a model into the isolated runtime yourself, then
  `.\scripts\forge.ps1 profile standard -Model <tag>`. Nothing is downloaded automatically.

**Generation is slow**
- CPU inference is ~5–6 tok/s on the Lite profile. Streaming prints progress every 5 s. A full site is a plan + one call per section (minutes, not seconds). This
  is expected. Watch the per-call log lines (`[compose-page] section_<id> ...`).
- Don't launch a second generation on the same machine — inference is single-model/single-parallel.
- To see *where* the time went, open the run's `run_report.json`: `token_summary.prompt_eval_s` (reading
  prompts) vs `generation_s` (writing tokens). Each `infer_*.json` also records `prompt_tok_s` and
  `gen_tok_s`. On this laptop a cold prompt reads at ~15 tok/s, so long briefs cost time on every call.

**A browser verification ended `FAIL gates=build/fatal`**
- The console line and `attempts[].browser_fatal` in `run_report.json` now show the verifier's own error.
  A control that is covered or disappears no longer crashes the run; it fails `axe_after_interaction`
  with the reason (`method: failed`) and every other gate still runs.

**"brief requirements conflict (no inference spent)"**
- The brief contradicts itself (e.g. "four sections" but a five-item list, "no 3D" plus an interactive
  3D hero, two heroes) or a numbered item maps to no section type. Nothing was generated. Edit the brief;
  the message names the exact problem. The word mapping is in `docs/PROMPT_PLAYBOOK.md`.

**"src/generated/pageSpec.ts was edited by hand ... refusing to overwrite"**
- Your hand edits are protected. `.\scripts\forge.ps1 adopt <project>` imports them into the project's
  `page.spec.json`; `-Force` on the command discards them.

**`[plan-normalize]` / `[section-normalize]` lines in the log**
- Recoverable defects in model output were fixed deterministically at zero tokens (a hero typed as
  `scene`, a missing requested CTA, an identifier-style title, design tokens listed as facts). They are
  recorded in the run report under `normalized`.

**A run failed a browser gate because of a foundation bug you then fixed**
- Don't pay for inference again: `python agent\forge.py replay --run evidence\agent_runs\<ts> --project <name>`
  re-applies the current validators, composer and gates to that run's recorded model outputs (0 tokens).

**A run ended with `result=ERROR` / `rolled_back`**
- Only the files that run wrote are restored from its pre-task snapshot; your own concurrent edits are
  untouched, and the project spec/history are only saved after acceptance.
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
