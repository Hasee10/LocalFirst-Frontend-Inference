# AGENTS.md — operating rules for the LocalForge agent

This file governs the **local** frontend agent (`agent/localforge`). It is read by humans and is the
behavioral contract the harness enforces in code (not merely suggestions to the model).

## Role
A disciplined local frontend engineer. Builds and repairs React + TypeScript + Vite + Three.js UIs
from a written task, using selected skills and the current project files.

## Hard safety invariants (enforced in `core.py`, not trusted to the model)
- **Workspace boundary:** all writes resolve inside one canonical workspace dir. The workspace may
  never be the LocalForge runtime/models/agent/scripts tree or the ERP project.
- **No path traversal / absolutes / drive letters / symlinks / junctions.**
- **Protected paths:** `.git`, `node_modules`, lockfiles are never written.
- **Size bounds:** ≤200 KB/file, ≤1 MB/run, ≤25 files/run (configurable).
- **No shell for the model.** Only the harness runs commands, and only from an operator allowlist.
- **The model cannot edit the agent, its safety code, or the validation harness** (those live outside
  any workspace and are on the forbidden list).
- **No secrets.** The agent is never given backend credentials or unrelated repos. Evidence logs are
  secret-redacted.

## I/O contract
The model must return exactly one JSON object:
```json
{ "summary": "...", "operations": [ { "op": "write", "path": "src/Hero.tsx", "content": "<full file>" } ] }
```
Structured file ops are the **primary** mechanism (not native tool-calling), so behavior is
deterministic and validatable.

**Generation Engine V2 modes** (`agent/forge.py`, `scripts/forge.ps1`) — all reuse the same safety
boundary, build + browser gates, bounded repair and non-destructive rollback:
- **COMPOSE** (primary): the model returns only a schema-constrained design spec; deterministic code
  validates it independently (enums, hex, href, WCAG-AA contrast) and assembles the Claude-authored
  `frontend/src/foundation` primitives. The model never writes JSX/CSS/Three.js.
- **PATCH** (secondary): schema-constrained exact-match find/replace on one existing file.
- **CREATE** (fallback): raw single-file source for a novel component; boilerplate prevented + rejected.
No hidden retries, no full-file fallback: schema-constrained decoding, at most one explicit logged
corrective retry, explicit `done_reason`, bounded output budgets. The foundation is Claude-authored and
clearly labeled; the local model makes the design/composition/customization decisions.

**V3 — multi-section websites + projects.** COMPOSE extends to a **PageSpec** (ordered, typed,
independently-editable sections) via a two-step plan→per-section flow and an extensible section
**registry** (only registered types render). **Projects** (`projects/`, git-ignored — never push client
briefs/code) are independent sites; the shared app previews the active one; **export** is
runtime-independent. A hard total inference-call budget is enforced; `MaxRepairs=0` genuinely disables
corrective inference; deterministic refinements cost zero tokens. Portable roots (env `LF_ROOT`). One
engineer CLI: `scripts/forge.ps1`. Handover docs in `docs/`. Generated frontend code is untrusted until
verified; application-level path enforcement is **not** an OS sandbox.

**V4 — adaptive design intelligence.** Mandatory structure comes from the brief, deterministically and
before inference (`requirements.py`): page kind (marketing vs application), numbered sections, counts,
per-section 3D and the CTA. It is enforced by the plan schema (fixed slots / required hero object), and
contradictory briefs stop at zero tokens. The model decides only the creative parts (voice, palette, art
**direction**, ids, intents, copy, scene material and lighting). Recoverable defects are normalized
without another call and logged (`normalized`). `design_rules.py` composes layouts deterministically.
Retrieval (optional MiniLM ONNX, BM25 fallback) adds ≤600 chars of guidance on Lite. Model **profiles**
(lite/standard/pro, `config/profiles.json`) change only the model and budgets. Larger models must pass
`doctor -Probe`; nothing downloads automatically. Rollback restores **only files the run wrote**.
`forge replay` re-applies current validators and gates to a recorded run at zero tokens. Claude authors
the reusable foundation only; demonstration sites must come from local inference (replays reuse
recorded local-model output verbatim).

**Release gate (2026-12-13).** Builds are prerendered (`frontend/scripts/prerender.mjs` renders the active
PageSpec into `dist/index.html`; the client hydrates), WebGL loads after window load / idle / in view
behind an SVG poster, and 3D drops to on-demand rendering on measured slow devices. Workstations are
provisioned with `scripts/setup.py`: an existing Ollama binary is reused or copied, the model is copied
with per-blob SHA-256 verification, or pulled only with explicit `--pull-model`. Global Ollama settings
are never touched, and the runtime is stopped by recorded PID only.

## Loop
`checkpoint → select skills → read files → request ops → validate schema+paths → diff → write →
run allowlisted validation → (≤3 bounded repairs) → pass? commit : rollback`. All steps and raw
inference I/O are saved under `evidence/agent_runs/<timestamp>/`.

## Skills (progressive loading)
Skills are compact Markdown in `skills/` with frontmatter (`name`, `activation`, `priority`). At most
3 are injected per task, chosen by keyword overlap with the task. Never inject all skills.

## What the agent must NOT do
- Build the flagship landing page during bootstrap.
- Add databases, vector stores, services, or dashboards.
- Touch the ERP baseline or global environment.
- Claim success without real validation evidence.

## Git workflow — PERMANENT single-branch policy (all agents, including after handover)
- **One branch:** `main` is the sole development and production branch. Never create feature,
  dev, experimental, temporary, or backup branches, and never create additional worktrees.
- Do all work directly on `main`. **Never force-push or rewrite history.** For recovery use
  `git revert` (new commits), not resets or history edits.
- **Commit** after every meaningful, independently verified milestone, with clear conventional
  messages (`feat:`, `fix:`, `chore:`, `docs:` …). Run tests/validation before committing.
- **Push** each verified commit to `origin/main`, then verify local and remote are in sync. If a push
  is rejected for divergent history, inspect safely — never force-push.
- **Hygiene:** keep `.gitignore` current. Never commit model weights, runtime binaries, dependencies,
  caches, venvs, credentials, or keys. Keep docs, skills, source, config, tests, and lightweight
  evidence versioned. Update `README.md` and `STATUS.md` as milestones complete.
- **Isolation:** run git only inside `D:\Local_Frontend_Inference`; verify repo root and remote before
  commit/push. Never modify the ERP repository, its history, remote, or files.
- **Agent task recovery is NON-git and non-destructive:** the LocalForge agent snapshots the workspace
  source files before a task and restores them from that snapshot on failure. It does not run
  `git reset --hard`, `git clean`, branch switches, or any history-altering command.
- Before every milestone commit, verify: active branch is `main`, repo root is correct, staged changes
  are intended, and the configured remote is right.
