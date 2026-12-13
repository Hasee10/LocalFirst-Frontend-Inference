# LocalForge / LocalFirst — HANDOVER (final)

> **Current handover (V4 release gate, 2026-12-13):** install with `scripts/setup.py` (`docs/QUICKSTART.md`),
> operate with `docs/ENGINEER_GUIDE.md`, results and remaining blockers in `evidence/V4_REPORT.md`
> (see the "Release gate addendum"). The sections below are the earlier M0–M10 / V2 record.


_Updated 2026-12-12 after M10 hardening + independent-audit corrections._
Repo: https://github.com/Hasee10/LocalFirst-Frontend-Inference (branch `main`).
The flagship landing page is **not** built by Claude — it is produced next by the **local agent** (commands in §11).

## 0. Generation Engine V2 (2026-12-13) — efficiency + reliability
The engine now produces professional frontends efficiently with **zero paid inference**, via one
standalone command (no Claude session): `.\scripts\forge.ps1 compose <brief.md>` (`patch` / `create` too).
Root cause of the earlier Hero failures: the 4B model spent its output budget on a memorized GitHub SVG
`<path>` (even when SVG was forbidden) and the hidden JSON-recovery call doubled cost + hallucinated.
Fix: three narrow modes — **COMPOSE** (primary; model emits a schema-constrained, independently
validated, AA-by-construction design spec that deterministic code assembles from the Claude-authored
`src/foundation`), **PATCH** (exact-match edits), **CREATE** (novel files; boilerplate blocked).
Demos A–E all build + pass all 9 browser gates with real local inference (COMPOSE ~300 gen tokens/run;
PATCH 133 vs 424 to regenerate). Full report: `evidence/GENERATION_V2_REPORT.md`; diagnosis:
`evidence/GENERATION_V2_DIAGNOSIS.md`. ERP re-verified unchanged.

## 1. M0–M10 acceptance matrix

| ID | Milestone | Status | Evidence |
|----|-----------|--------|----------|
| M0 | HW/disk/tooling preflight | ✅ PASS | evidence/preflight.json |
| M1 | Isolated Ollama runtime (11435) | ✅ PASS | scripts/*, runtime/ollama |
| M2 | qwen3.5:4b copy + verify | ✅ PASS | 7 blobs SHA-256 MATCH; CPU gen |
| M3 | Real model benchmark | ✅ PASS | evidence/benchmarks/ (6/6 caps incl. vision) |
| M4 | Local Python agent | ✅ PASS | agent/localforge; safety suite 18/18 |
| M5 | Knowledge + skills | ✅ PASS | 12 skills + SOURCES.md |
| M6 | Frontend foundation | ✅ PASS | frontend/ builds (tsc+vite) |
| M7 | Verification engine | ✅ PASS | tests/verify.mjs (keyboard/interaction/dark-scheme/fail-closed) |
| M8 | Autonomous acceptance | ✅ PASS | hero generated + repaired; evidence/agent_runs/* |
| M10.1 | Curated design skills + provenance | ✅ PASS | skills/design-intelligence.md, SOURCES.md (5 pinned, MIT/Apache-2.0) |
| M10.2 | Context/token optimization | ✅ PASS | budgets enforced, truncation detect, per-call accounting |
| M10.3 | Automatic browser-feedback repair | ✅ PASS | evidence/M10.3_browser_feedback.md (FAIL→3 repairs→PASS) |
| M10.4 | Recovery + safety regression | ✅ PASS | evidence/safety/ (18/18) |
| M10.5 | Genuine 3D | ✅ PASS (reference+customize) | Unaided from-scratch R3F FAILED; Claude-authored reference PASSES all 3D gates; local agent then **customized it successfully** (torus knot + orange), all 3D gates PASS. See §6. |
| M10.6 | Local vision critique benchmark | ⬜ NOT RUN | scripts ready (benchmark/vision_critique.py + fixtures); deferred — not a correction |
| M10.7 | Skills A/B comparison | ⬜ NOT RUN | `--no-skills` switch + TASK_card.md ready; deferred — not a correction |
| M10.8 | GitHub single-branch sync | ✅ PASS | pushed to origin/main; hashes verified in sync |
| M10.9 | ERP preservation audit | ✅ PASS | evidence/ERP_ISOLATION_REPORT.md (unchanged) |
| M10.10 | Final handover | ✅ (this file) | — |

M10.6/M10.7 are **benchmarks, not defect corrections**; per the audit scope they were set up but not run.
They can be run anytime (§11).

## 2. Installed versions (reused; nothing new installed)
Node v22.22.3, npm 10.9.8, Python 3.10.11, Git 2.55, Ollama 0.40.16, model `qwen3.5:4b-q4_K_M` (4.2B Q4_K_M, multimodal).

## 3. Measured model performance (CPU, real)
100% CPU (vram 0); cold load ~6 s; **~6 gen tok/s** (prompt eval ~75 tok/s); threads 4≈8 (bandwidth-bound);
non-thinking faster than thinking. System-available-RAM drop while loaded ≈ 2.6 GB. 4096 context is the
proven budget; **8192 NOT validated** (RAM guard). Audit fix: output budget is now clamped so prompt+output
always fit 4096 (a 2200+2200 over-budget config caused an earlier stall).

## 4. Curated skills + provenance
13 skills in `skills/` (progressive load, ≤3/task). Design intelligence adapted (original phrasing, attributed)
from: impeccable `d5d8b75` (Apache-2.0); vercel web-interface-guidelines `434b7f9`, agent-skills `18e8440`,
ui-ux-pro-max `24355cf` (MIT); anthropics/skills `c82f95b` (Apache-2.0, reference only). Full table: skills/SOURCES.md.

## 5. Browser repair evidence (M10.3)
`evidence/agent_runs/20261212_165712/`: initial browser gates FAIL (axe contrast + horizontal overflow) →
3 automatic repairs driven **only** by structured gate diagnostics (no Claude-written repair prompts) → PASS.
Per-attempt `browser_verify_*/verify_report.json` included.

## 6. 3D capability (M10.5)
- **Unconstrained local-model R3F: FAILED.** The 4B model could not produce compiling R3F TypeScript unaided —
  it used PascalCase imported classes instead of lowercase intrinsic elements and mistyped `useRef`
  (`evidence/agent_runs/20261212_172340`). Limiting factor: missing R3F TS idioms at 4B.
- **Claude-authored reference foundation (labeled): PASSES all 3D gates** (`src/Scene.tsx`, clearly marked
  "AUTHORED BY CLAUDE"): decoded-pixel geometry variance 309, animation 4.9%, responsive, reduced-motion,
  WebGL fallback, clean runtime (`evidence/verify3d/20261212_184000`). Verifier now uses **decoded pixels**
  (not compressed-byte diff) + a documented headless-WebGL-noise filter.
- **Local-agent customization of the reference: PASS (one shot).** Given the working reference, the local
  model changed the geometry to a torus knot (`torusKnotGeometry args={[0.9,0.3,128,16]}`) and the material
  color to `#f59e0b`, preserving the typed ref, `useFrame`, reduced-motion, lights, responsive sizing, and
  fallback. build OK + all 3D gates PASS; tokens p/g = 2021/782 (fits 4096). Evidence:
  `evidence/agent_runs/20261212_193118/` (diff + browser_verify screenshots). **Conclusion:** the viable
  path on this host is a Claude-authored (labeled) R3F foundation + bounded local-model customizations —
  not unaided from-scratch R3F generation.
  The committed `src/Scene.tsx` is the pristine Claude reference; the customization lives in the evidence diff.

## 7. Dependency vulnerabilities (`npm audit`) — 7 (3 moderate, 4 high)
All **dev/build/test transitive** deps; none in shipped runtime; **NOT force-upgraded** (would break pinned toolchain).

| Package | Via | Severity | Production exposure HERE | Remediation |
|---------|-----|----------|--------------------------|-------------|
| playwright <1.55.1 | @playwright/test | high | none — we reuse installed Edge (no browser download) | bump to ≥1.55.1 + retest (crosses pin) |
| postcss <=8.5.22 | vite/direct | high ×4 | low — build-time over local trusted CSS | bump to patched 8.5.x + retest |
| esbuild <=0.24.2 | vite | moderate | low — dev server is loopback-only | upgrade vite line + retest |
| uuid <11.1.1 | @react-three/drei | moderate | low — no untrusted uuid input | bump drei + retest |

Decision: not exploitable in LocalForge's loopback-only, Edge-reusing, local-trusted flow; address with
tested upgrades before any hosted/public deployment. Full output: evidence/security/npm_audit.txt.

## 8. Remaining limitations
- ~6 tok/s CPU: generate section-by-section, keep tasks small. A browser-feedback repair iteration is a full
  build+browser pass (~5–6 min); default is 1 repair (raise with `-MaxRepairs`).
- 8192 context unvalidated (RAM). Local model unreliable at unaided R3F (use the reference + small customizations).
- Dependency vulns above (dev/build-time). Public repo exposes committer email (git metadata) + local paths
  (see evidence/security/SECURITY_REVIEW.md); no secrets. History not rewritten (policy).
- Application-level workspace enforcement, **not** an OS sandbox; generated code untrusted until verified.

## 9. Git synchronization status
Single repo, single branch `main`, no nested repos/worktrees, no force-push. Pushed to
origin/main; local and remote `main` hashes verified equal.

## 10. ERP preservation
Frozen baseline `D:\ERP_AI_Local_Lab` re-hashed post-M10: manifests + blob inventory **unchanged**, global env
untouched, shared binary intact, no ERP process started. See evidence/ERP_ISOLATION_REPORT.md.

## 11. Operate LocalForge / start the first real landing page (PowerShell, from D:\Local_Frontend_Inference)
```powershell
.\scripts\localforge.ps1 start            # start runtime (127.0.0.1:11435)
.\scripts\localforge.ps1 status
# Write a task file describing ONE section, e.g. frontend\TASK_landing_hero.md, then:
.\scripts\run-task.ps1 -Task frontend\TASK_landing_hero.md        # generate -> build -> browser gates -> repair
.\scripts\localforge.ps1 review           # inspect the latest agent run (report + diffs)
.\scripts\verify-frontend.ps1             # full browser verification (screenshots -> evidence\verify)
.\scripts\localforge.ps1 stop
# Optional benchmarks (not run in the corrections pass):
python benchmark\vision_critique.py       # local vision-critique benchmark (needs make_vision_fixtures.ps1 first)
python agent\run_task.py --workspace frontend --task frontend\TASK_card.md --no-skills --validate "npm.cmd run build"  # A/B baseline
```
**Build the flagship section-by-section** (hero → sections → optional 3D centerpiece from `src/Scene.tsx`),
run `run-task.ps1` per section, verify each before the next. Keep each task small (1 file, prop-less, under
the 4096-ctx budget). Mount new sections by editing `src/App.tsx`.
