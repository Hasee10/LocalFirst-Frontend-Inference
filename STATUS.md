# LocalForge — STATUS

_Last updated: 2026-12-15 (V5 application intelligence)_

Project root: `D:\Local_Frontend_Inference`
Goal of bootstrap: stand up a fully local, zero-paid-inference frontend engineering agent (LocalForge). The flagship 3D landing page is **not** built in this session — it is produced later by the local agent.

## Milestone status

| ID | Milestone | Status | Notes |
|----|-----------|--------|-------|
| M0 | Hardware/disk/tooling preflight | ✅ PASS | CPU-only host confirmed; evidence/preflight.json written. Recycle Bins emptied (negligible recovery). |
| —  | ERP isolation baseline | ✅ DONE | 7 blobs + manifests hashed; ERP_ISOLATION_REPORT.md written. ERP read-only. |
| M1 | Local inference runtime (isolated, port 11435) | ✅ PASS | Runtime copied (3.2 GB) to runtime/ollama; serving on 127.0.0.1:11435; 11434 untouched. |
| M2 | Primary model (qwen3.5:4b) copy + verify | ✅ PASS | 7 blobs + manifest copied, all dest SHA-256 MATCH. Cold load 5.2s; gen works; 100% CPU. |
| M3 | Real model benchmark | ✅ PASS | ~6.0 gen tok/s (CPU), prompt ~75 tok/s; 6/6 capability tests PASS incl. vision. evidence/benchmarks/. |
| M4 | Lightweight Python frontend agent | ✅ PASS | agent/localforge + run_task.py; safety boundary; recovery/safety suite 18/18. |
| M5 | Knowledge + skills | ✅ PASS | 12 skills (+ design-intelligence) + SOURCES.md provenance; governance docs. |
| M6 | Frontend dev foundation | ✅ PASS | Pinned Vite+React+TS+Three+R3F+Drei+Playwright+axe; node_modules 223 MB (D:); tsc+build exit 0. |
| M7 | Verification engine | ✅ PASS | Playwright(Edge)+axe browser gates; now incl. keyboard/post-interaction/dark-scheme, fail-closed. |
| M8 | Autonomous acceptance demonstration | ✅ PASS | Local model generated hero; gates caught real a11y defect; agent repaired injected compile defect AND the contrast defect. |
| M9 | Handover | ✅ PASS | HANDOVER.md + launch scripts; single-branch `main`; ERP post-check PASS. |
| M10 | Hardening + audit corrections | ✅ PASS | Browser-verify in auto-repair loop (demonstrated); token budgets; write allowlist + protected files (tests 18/18); verifier fixes (keyboard/interaction/dark-scheme/fail-closed/port-ownership); decoded-pixel 3D + Claude-authored R3F reference (verified) + local-agent customization; npm audit reviewed; pushed to origin/main. |
| V2 | Generation Engine V2 (efficiency + reliability) | ✅ PASS | Root-caused the boilerplate-budget failures; three modes **COMPOSE/PATCH/CREATE** (schema-constrained, independently validated, AA-by-construction); Claude-authored editorial `src/foundation` + configurable 3D; single standalone `forge.ps1`; Demos A–E all build + 9/9 browser gates PASS with real local inference; tests 55/55; ERP unchanged; pushed to origin/main. See `evidence/GENERATION_V2_REPORT.md`. |
| V3 | Professional hybrid frontend engine | ✅ PASS | Multi-section **PageSpec** (two-step plan→per-section COMPOSE); extensible 8-type section **registry**; advanced **OrbitalScene** 3D (interaction-verified); per-engineer **projects** + export; per-section **refine** (zero-token deterministic path); portable roots; hard inference-call budget + `MaxRepairs=0` honored. Demo A (AURELIS, 6 sections) generated + refined (sections preserved); tests 78/78; ERP unchanged. Docs in `docs/`. See `evidence/GENERATION_V3_REPORT.md`. |
| V4 | Adaptive design intelligence release | ✅ PASS (technical) / ⬜ human review pending | MONOLITH planning failure fixed (requirement-driven, schema-enforced structure); lite/standard/pro profiles + real capability probes; 6 art directions, self-hosted OFL fonts, new hero compositions and section variants, assembly + monolith 3D families; zero-token explore/select/replay; MiniLM retrieval (kept on measured gains, BM25 fallback); rollback scoped to run-written files. See `evidence/V4_REPORT.md` and `.engineering/PROJECT_STATE.md`. |
| V5 | Application intelligence & enterprise dashboards | ✅ PASS (technical) / ⬜ human review pending | NEXORA classification fixed (head-noun precedence; original brief pinned in tests); additive ApplicationSpec + `.lfa` application foundation (shell, routing, KPIs, native SVG charts, data grid, forms, dialogs, filters, themes); schema-constrained app composition with data-honesty rules; app_functional browser gate. Demos NEXORA / QUANTIX / SENTINEL by real local inference, all gates PASS; widget refine 43 tokens; tests 199/199; npm audit 0; ERP unchanged. See `evidence/V5_REPORT.md`, `docs/APPLICATIONS.md`. |
| V5.1 | Speed + multi-page behaviour study | ✅ PASS (technical) / ⬜ human review pending | Prompt-prefix cache for the hybrid qwen3.5 model (section prompts read at ~63–110 tok/s vs ~20 cold); schema list bounds + logged trims; "No 3D" now enforced (schema + validator). Five-page fictional law-firm site (Ashgrove & Vale) by real local inference, all pages pass all gates; four pages replayed at zero tokens after the 3D fix. Tests 223/223. Screenshots in `evidence/demos/ashgrove/`. |

> Remote: https://github.com/Hasee10/LocalFirst-Frontend-Inference (branch `main`, in sync).

## Generation Engine V2 (2026-12-12)
The local engine now produces professional frontends efficiently without any paid inference. Ordinary use
is one standalone command: `.\scripts\forge.ps1 compose <brief.md>` (also `patch` / `create`). COMPOSE is
the primary path (~300 generated tokens/run); PATCH is the token-cheap editor (~133 tokens vs 424 to
regenerate the same file); CREATE is the fallback for novel files. Full report + measured numbers:
`evidence/GENERATION_V2_REPORT.md`; diagnosis: `evidence/GENERATION_V2_DIAGNOSIS.md`.

## Key host facts (from M0)
- i5-8350U, 4C/8T @ 1.7GHz. No inference GPU → **CPU inference**.
- RAM 15.85 GB total (~6 GB free at inspection). 4B Q4 fits; peak memory measured in M3.
- Disk: **C: 2.6 GB free (critical)**, D: 28.73 GB free (NVMe SSD), E: 12 GB. All substantial writes → D:. Reserve ≥10 GB free on D:.
- Toolchain present: Node v22.22.3, npm 10.9.8, Python 3.10.11, Git 2.55. No installs needed.
- Ollama 0.40.16 present at `D:\Ollama`.

## Isolation constraints (user directive)
- Root `D:\Local_Frontend_Inference`; everything substantial on D:.
- Frozen ERP baseline `D:\ERP_AI_Local_Lab` — **read-only**, never modified.
- Runtime port **11435**; **process-scoped** env vars only; global env vars untouched.
- Independent model store (copied, no symlinks/junctions); cloud inference disabled; 1 loaded model, 1 parallel request.
- Claude must not build the flagship landing page.

## Open risks / watch items
- **8192-token context NOT validated** (M3): free RAM dipped to ~3.1 GB and the harness RAM guard skipped it. 4096 context is the proven default on this host. Re-test 8192 only with more free RAM.
- Peak per-process memory metric under-reports (model memory is in the runner child process); use system-available-RAM delta (~2.6 GB drop) as the real footprint.
- ~6 tok/s CPU generation: a ~300-token component ≈ 60 s. Keep agent tasks small/sectioned.
- C: must not be consumed; verify caches (npm, Playwright) resolve to D: (M6).
- `qwen3.5:4b` tag verified present locally (pulled from official registry); digest re-verified in M2.
