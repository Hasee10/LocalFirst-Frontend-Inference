# LocalForge — Architecture

LocalForge is a **small, local-only** frontend engineering setup. No cloud, no paid inference, no heavyweight agent framework. Everything substantial lives on `D:`.

```
D:\Local_Frontend_Inference
├─ runtime/ollama/        # independent COPY of Ollama 0.40.16 (CPU inference)
│  ├─ ollama.exe, lib/    # llama.cpp runners
│  ├─ tmp/                # process-scoped TMP/TEMP (keeps C: clean)
│  └─ server.log          # runtime stdout/stderr
├─ models/                # ISOLATED Ollama store (blobs + manifests), qwen3.5:4b-q4_K_M
├─ scripts/               # PowerShell: env/start/stop/status (process-scoped env, port 11435)
├─ agent/
│  ├─ localforge/         # the agent package
│  │  ├─ core.py          # config + safety boundary + schema validation + redaction
│  │  ├─ client.py        # Ollama HTTP client (schema/stop/done_reason) + evidence logging
│  │  ├─ skills.py        # progressive skill selection (metadata + task keywords)
│  │  ├─ agent.py         # orchestrator: task→skills→context→ops→validate→bounded repair
│  │  └─ modes.py         # V2 generation modes: COMPOSE (primary) / PATCH / CREATE
│  ├─ forge.py            # V2 single CLI (compose|patch|create)
│  └─ run_task.py         # legacy JSON-ops CLI
├─ skills/                # compact Markdown skills with frontmatter (name/activation/priority)
├─ knowledge/             # reference notes (progressive-load, not injected wholesale)
├─ benchmark/             # bench.py harness + fixtures
├─ frontend/              # Vite+React+TS app
│  └─ src/foundation/     # Claude-authored editorial hero foundation (COMPOSE assembles this)
└─ evidence/              # preflight, benchmarks, agent_runs, demos, isolation + reports
```

## Generation modes (V2) — `agent/forge.py` / `scripts/forge.ps1`
A 4B CPU model wastes its budget free-generating whole files (memorized boilerplate + fabrications;
see evidence/GENERATION_V2_DIAGNOSIS.md). V2 narrows the model's job into three modes that all reuse the
same snapshot → build + browser-gate → bounded-repair → non-destructive rollback loop:
- **COMPOSE (primary)** — the model returns ONLY a schema-constrained design spec (layout, palette,
  display, geometry, motion, copy). Deterministic code validates it independently (enums, hex, href,
  **WCAG-AA contrast**) and assembles the Claude-authored `src/foundation` primitives into
  `src/generated/heroSpec.ts`. The model never writes JSX/CSS/Three.js.
- **PATCH (secondary)** — schema-constrained exact-match find/replace on one existing file; deterministic
  apply rejects missing/ambiguous/overlapping edits before any write.
- **CREATE (fallback)** — raw single-file source for a novel component; boilerplate prevented (stop
  sequences) + rejected; truncation rejected; no hidden recovery.

Reliability rules: schema-constrained decoding (no JSON-recovery call), explicit `done_reason`, bounded
output budgets, at most one explicit logged corrective retry, and no fallback to full-file generation.

## V3 — complete multi-section websites + per-engineer projects
- **PageSpec** (`frontend/src/foundation/page.ts`): a page = global tokens + an ordered list of typed,
  independently-editable `SectionSpec`s (stable ids) + nav + footer. Rendered by `ComposedPage` via an
  extensible **registry** of Claude-authored section renderers (`foundation/sections/`): hero,
  feature-grid, editorial, showcase, process, metrics, cta, scene. Only registered types render.
- **Two-step COMPOSE** (`agent/localforge/compose_page.py`): the model emits a compact **PagePlan**
  (brand, tokens, ordered sections), then one **SectionSpec per section** (guided by compact per-type
  design knowledge, which is recorded). Deterministic code validates each response independently
  (enums, hex, **AA contrast**, bounded lists), assembles the registry, and writes a typed PageSpec.
- **Refine** regenerates ONE section (others untouched) — or a **zero-token deterministic** edit
  (recolor/density/display). **Advanced 3D**: `OrbitalScene` (layered metallic sculpture, pointer
  parallax, adaptive quality, offscreen suspend, fallback), verified by decoded-pixel + interaction gates.
- **Projects** (`agent/localforge/project.py`, `projects/` — git-ignored): independent per-engineer
  sites (`page.spec.json` + history). The shared app previews the **active** project; **export** emits a
  self-contained, runtime-independent buildable copy.
- **Portable + budgeted**: roots derive from the install location (env `LF_ROOT`/`LF_PROJECTS` override);
  a hard total inference-call budget is enforced in the client; `MaxRepairs=0` truly disables corrective
  inference. One engineer CLI: `scripts/forge.ps1` (doctor/new/generate/preview/refine/export/…).
  Engineer handover docs live in `docs/`.

## Data flow (one agent task)
1. `run_task.py` loads a **task file** + a canonical **workspace** (a frontend project dir).
2. Git **pre-task checkpoint** (rollback anchor).
3. Agent selects up to **3 relevant skills** by keyword/metadata (never all skills).
4. Agent reads the workspace source files into a **budgeted context blob**.
5. Agent asks the local model for a **single JSON object** of file operations
   (`{summary, operations:[{op:"write", path, content}]}`) with `format=json`.
6. Output is **schema-validated** and every path is **boundary-checked** (no `..`, no absolute,
   no symlink/junction, no protected files, size-bounded) before any write.
7. Diffs are computed and saved; files are written.
8. **Allowlisted validation commands** (e.g. `tsc`, `vite build`, Playwright checks) run in the
   workspace. The model never runs shell.
9. On failure: **bounded repair** (≤3 attempts) feeds focused errors back to the model. If it
   still fails, **git rollback** to the last good checkpoint; evidence preserved.

## Isolation
- Runtime binds `127.0.0.1:11435`; process-scoped `OLLAMA_*` only; global env untouched.
- Model store is an independent byte-verified copy. ERP project is read-only (see evidence/ERP_ISOLATION_REPORT.md).
- CPU-only inference (no supported GPU on this host).

## Deliberately NOT built
Vector stores, databases, microservices, agent dashboards, or a general-purpose autonomous platform.
The flagship 3D landing page is produced later **by the local agent**, not during bootstrap.
