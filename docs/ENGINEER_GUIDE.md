# LocalForge — ENGINEER GUIDE

For three frontend engineers operating the engine day to day. No Python, Ollama, or inference-parameter
knowledge required — everything is driven by `.\scripts\forge.ps1`.

## Mental model
- **The local model makes design decisions and writes copy.** It never writes JSX/CSS/Three.js.
- **Deterministic code validates and assembles** verified, Claude-authored components (the *registry*).
  It completes the color palette so contrast always meets WCAG AA, wires links, and builds the page.
- **A real browser is the judge.** Nothing is accepted unless it builds and passes the gates.
- Work is organised into **projects**. Each project owns its design spec; the shared app previews the
  **active** project. **Export** turns a project into a standalone app that builds with no AI runtime.

## The commands
| Command | What it does |
|---|---|
| `forge.ps1 doctor` | Runtime + model + toolchain + disk health. |
| `forge.ps1 new NAME` | Create an independent project (refuses to overwrite). |
| `forge.ps1 generate BRIEF.md [PROJECT]` | Plan + generate a complete multi-section site. |
| `forge.ps1 preview PROJECT` | Make a project active and browser-verify it (screenshots in `evidence\verify`). |
| `forge.ps1 refine PROJECT REQUEST.md [SECTION_ID]` | Refine one section (0 tokens when deterministic). |
| `forge.ps1 export PROJECT OUTDIR` | Self-contained, runtime-independent buildable copy. |
| `forge.ps1 list / status / start / stop / verify` | Projects, runtime control, re-verify current app. |

Advanced single-file modes: `compose BRIEF.md` (one hero), `patch src/File.tsx TASK.md` (targeted edit),
`create src/File.tsx TASK.md` (novel component). These are the extension mechanisms beyond the registry.

## A typical session
1. `forge.ps1 new storefront`
2. Write `frontend\BRIEF_storefront.md` (see `docs/PROMPT_PLAYBOOK.md`).
3. `forge.ps1 generate frontend\BRIEF_storefront.md storefront` — watch the plan + per-section log.
4. `forge.ps1 preview storefront` — open `evidence\verify\<timestamp>\screenshot_*.png`.
5. Refine: `forge.ps1 refine storefront frontend\REFINE.md hero` (or a deterministic recolor with no id).
6. `forge.ps1 export storefront C:\sites\storefront` and hand it off / deploy it.

## Refinement: what is preserved
- Refining **one section** regenerates only that section's spec. **All other sections are untouched**
  (verified byte-for-byte in `evidence/demos/v3_s5_compose`).
- Deterministic refinements (recolor accent/surface/ink, change density or display family) consume
  **zero** model tokens.
- The project's canonical source of truth is `projects\<name>\page.spec.json`. `preview` regenerates
  `frontend\src\generated\pageSpec.ts` from it.

## Editing by hand
- To hand-edit the rendered **source**, `export` the project first and edit the standalone copy — that
  copy is yours and no engine command will overwrite it.
- To change a project's **content/design** through the engine, edit its `page.spec.json` section config
  directly (deterministic, no tokens) or use `refine`. Editing other sections' specs by hand is safe —
  `refine <id>` only rewrites the named section.

## Extending the registry
- Add a verified section renderer in `frontend/src/foundation/sections/`, register it with
  `registerSection('my-type', MyComponent)`, add a `catalog.ts` entry, and add its type + schema to the
  COMPOSE planner (`agent/localforge/compose_page.py`). Only registered types ever render, so
  unreviewed/third-party components cannot execute. See `docs/DESIGN_REGISTRY.md`.

## Concurrency & limits (important)
- **One active project previews at a time** (the shared app renders the active project). Generating or
  previewing switches the active project. Independent project **specs** never overwrite each other;
  only the shared preview and `src/generated/pageSpec.ts` are shared.
- Run **one generation at a time** on a given machine — CPU inference is single-model, single-parallel.
- `MaxRepairs=0` (the default for `generate`/`refine` via the Python CLI) genuinely performs **no**
  corrective inference. `forge.ps1` passes `--allow-corrective` for reliability (one bounded, logged
  retry per call). A hard total inference-call budget is always enforced — no hidden retries.
- Recommended for a team: **independent local installs** (one per engineer). Centralised inference is
  NOT recommended until real team hardware and throughput are benchmarked — this laptop is not validated
  for three concurrent workloads.
