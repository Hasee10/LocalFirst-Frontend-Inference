# LocalForge V3 — Professional Hybrid Frontend Engine: Final Report

_Scope: turn the V2 hero generator into a practical multi-section frontend engineering product for a
small team. Baseline preserved: V2 @ 4fc1289; VANTERRA (VT-54337) preserved @ 12c12eb._

## 1. Implemented capabilities
- **Multi-section PageSpec** — a complete site = global tokens + an ordered list of typed,
  independently-editable sections (stable ids) + nav + footer, rendered by an extensible registry of
  **8 Claude-authored section renderers** (hero, feature-grid, editorial, showcase, process, metrics,
  cta, scene), each config-driven (layout/columns/alignment/orientation/background vary).
- **Two-step COMPOSE** — the local model emits a compact PagePlan, then one SectionSpec per section,
  each guided by compact per-type design knowledge (recorded). Deterministic code validates every
  response independently (enums, #RRGGBB, **WCAG-AA contrast by construction**, bounded lists) and
  assembles the registry into a typed PageSpec. The model never writes JSX/CSS/Three.js.
- **Per-section refine** — regenerate ONE section (others preserved byte-for-byte) or a **zero-token
  deterministic** edit (recolor/density/display).
- **Advanced 3D** — `OrbitalScene`: layered metallic sculpture (core + tilted rings + instanced orbiting
  bodies), multi-light metallic sheen, pointer parallax, adaptive quality, offscreen render suspension,
  reduced-motion + WebGL fallback. Verified by decoded-pixel render + animation + **pointer-interaction**
  + fallback gates (not "a canvas is mounted").
- **Per-engineer projects + export** — independent projects under `projects/` (git-ignored); the shared
  app previews the active one; `export` emits a self-contained, **runtime-independent** buildable copy.
- **Portable + budgeted + strict** — roots derive from the install location (env `LF_ROOT`/`LF_PROJECTS`);
  a hard total inference-call budget is enforced in the client (`BudgetError`, no silent calls);
  `MaxRepairs=0` genuinely disables corrective inference.
- **One engineer CLI** — `scripts/forge.ps1`: `doctor / new / generate / preview / refine / export /
  list / status / start / stop` (no Python/Ollama knowledge needed). Handover docs in `docs/`.

## 2. Acceptance matrix (complete vs incomplete)
| Requirement | Status |
|---|---|
| Multi-section PageSpec + assembler | ✅ (evidence/demos/v3_s2_page) |
| ≥8-type configurable registry + provenance | ✅ (catalog.ts, evidence/demos/v3_s3_registry) |
| Advanced 3D scene, interaction-verified | ✅ (evidence/demos/v3_s4_orbital: variance 3341, interaction 0.36) |
| Two-step COMPOSE + guidance consumed + recorded | ✅ |
| Per-section refine preserves other sections | ✅ (5/5 sections byte-identical; evidence/demos/v3_s5_compose) |
| Zero-token deterministic refine | ✅ (recolor: 0/0 tokens) |
| Portable paths; budget; MaxRepairs=0 honored | ✅ (tests + build) |
| Engineer CLI + export (runtime-independent) | ✅ |
| **Demo A — industrial, ≥5 sections + 3D** | ✅ AURELIS (6 sections, orbital, mono) |
| **Demo B — distinct enterprise site** | ✅ HALCYON (see §3–4) |
| Exported site builds with no AI runtime | ✅ (see §10 independent procedure) |
| Dependency-vuln review/remediation | ✅ (see §5) |
| Fresh-workstation install checklist | ✅ (docs/QUICKSTART.md) + actual portability test (§11) |
| Handover docs | ✅ (docs/) |

## 3. Measured inference efficiency (real local Qwen 3.5 4B, CPU)
| Run | Calls | Gen tokens | Result |
|---|---|---:|---|
| Demo A (AURELIS, 6 sections) | 8 (plan + 1 fix + 6 sections) | **1435** | build + 9/9 gates PASS |
| Demo A refine — deterministic recolor | 0 | **0** | build + 9/9 PASS |
| Demo A refine — model hero rewrite | 1 | **85** | hero only; 5/5 others preserved |
| Demo B (HALCYON, 6 sections) | 7 (plan + 6 sections, no corrective) | **1204** | build + 9/9 gates PASS (403 s) |

Per-section generation averages ~180 generated tokens — well within budget. COMPOSE is the fast path;
PATCH/deterministic refine are near-zero. **Note on wall-clock:** unattended background runs recorded
anomalous elapsed times (machine sleep/throttle); **generated-token counts are the reliable efficiency
metric**, not wall seconds. No hidden retries; every call is logged and counted.

## 4. Screenshots
Desktop (1440) + tablet (768) + mobile (375) + dark-scheme per demo under `evidence/demos/`:
`v3_s2_page`, `v3_s3_registry`, `v3_s4_orbital`, `v3_s5_compose` (+ `/refined`), `v3_demoB_halcyon`.

## 5. Security & safety verification
- Safety regression: **78 tests pass** (boundary, modes, budget, corrective-gating, project model,
  page composer). Browser/a11y/3D gates unchanged (not weakened).
- Boundaries: application-level workspace confinement (NOT an OS sandbox), protected paths, registry
  render-gate, process-scoped env, loopback-only runtime. Generated code untrusted until verified.
- Secrets/disclosure: `projects/` git-ignored (confidential briefs/client code never pushed); evidence
  redacted; no secrets/weights/binaries committed.
- Dependency vulns (release correction): **NONE affect the shipped production bundle** (react/react-dom/
  three/fiber only). Removed two unused deps (`@react-three/drei`, `framer-motion`) → eliminated the uuid
  + drei advisories; regression build + gates PASS. Remaining **5 (1 moderate, 4 high)** are all
  dev/build/test tooling (vite/esbuild dev server, postcss build-time, playwright tests), never shipped;
  each needs a major-version upgrade across the pinned toolchain, so NOT force-upgraded. Detail:
  `evidence/security/npm_audit_v3.txt`, `docs/SECURITY.md`.

## 11. Release corrections (post-audit of 2f95aa4)
Addressed the independent audit: (P0) project persistence moved to a post-accept transaction (failure
preserves prior spec/history/source — regression-tested); operational scripts de-hardcoded (portable
root; `doctor` fails on missing prerequisites); corrective inference is explicit opt-in in forge.ps1
(verified at the PowerShell entry point); confidentiality — briefs/refine/tasks + private inference
records git-ignored by default, export isolated + sanitized (regression-tested). (P1) showcase now
renders verified example-data visualizations (signal/bars/pipeline) instead of gradients; nav legibility
+ whitespace improved. **Export acceptance (real):** AURELIS exported, inference runtime **stopped**,
`npm install && npm run build` **succeeded** offline, export contained only AURELIS (no other project /
brief / private artifact). Evidence: `evidence/demos/v3_export_acceptance`.
**Fresh-install portability (real):** ran `doctor`/`list` from a different directory (code only, no
runtime/models/node_modules copied) — root derived correctly, shared runtime+model detected (not
duplicated), and `doctor` returned a meaningful FAIL (exit 1) for the missing frontend deps. Evidence:
`evidence/demos/v3_fresh_install`.

## 6. Remaining limitations
- ~6 tok/s CPU: a full site is minutes of real generation. Not validated for 3 concurrent workloads on
  this laptop — recommend independent local installs; benchmark before centralizing.
- The model follows the registry's vocabulary (by design); genuinely novel layouts need CREATE/PATCH or a
  new registered component. Not multi-tenant, not an OS sandbox.
- **Not "enterprise-ready" on automated tests alone.** Technical correctness and subjective visual quality
  are separate criteria; final readiness needs human review and real engineer productivity.
- Qwen vision was not adopted as an authoritative aesthetic judge (kept advisory); screenshots + a
  human-reviewable rubric remain the visual-quality mechanism.

## 7. Engineer onboarding (exact)
See `docs/QUICKSTART.md` (fresh-workstation checklist) and `docs/ENGINEER_GUIDE.md`. First site:
```powershell
.\scripts\forge.ps1 doctor
.\scripts\forge.ps1 new acme
.\scripts\forge.ps1 generate frontend\BRIEF_acme.md acme
.\scripts\forge.ps1 preview acme
.\scripts\forge.ps1 export acme C:\sites\acme
```

## 8. Final repository commit SHA
`main` only, no branches/worktrees, no force-push. Handover SHA: the latest `origin/main` commit at
completion (`git rev-parse origin/main`), stated in the session message.

## 9. ERP preservation
Re-verified post-V3: manifest SHA-256s (`D84267E5…`, `2FCBA4E0…`, `0BFD9B30…`) and 14-blob/5.503 GB
inventory **unchanged**; global `OLLAMA_MODELS` still points at ERP, untouched; only the LocalForge
runtime process runs. Detail: `evidence/ERP_ISOLATION_REPORT.md`.

## 10. Independent post-Claude acceptance (offline, no Claude session)
In a fresh PowerShell, with Claude closed:
```powershell
cd D:\Local_Frontend_Inference
.\scripts\forge.ps1 doctor                       # runtime + model + toolchain
.\scripts\forge.ps1 new accept
.\scripts\forge.ps1 generate frontend\BRIEF_s5.md accept   # real local generation, no paid AI
.\scripts\forge.ps1 preview accept               # build + browser gates must PASS
.\scripts\forge.ps1 export accept C:\sites\accept
cd C:\sites\accept; npm install; npm run build   # exported site builds with NO AI runtime
```
Acceptance = `preview` passes all gates and the exported site builds with no Ollama/Claude/Python.
