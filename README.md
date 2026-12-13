# LocalForge

A lightweight, **fully local** frontend engineering setup: a small Python agent drives a locally
hosted model (Ollama, CPU) to generate and repair React/TypeScript/Vite/Three.js UIs, verified by a
real browser pipeline. **Zero paid inference, no cloud fallback.**

> The flagship interactive 3D landing page is **not** built here — it is produced later by the local
> agent (see `ROADMAP.md`).

## Layout
See `ARCHITECTURE.md`. Governance: `AGENTS.md`, `DESIGN_STANDARDS.md`, `QUALITY_GATE.md`.
Live status: `STATUS.md`. Proof: `evidence/`.

## Quick commands (PowerShell)
```powershell
# Start / status / stop the isolated local runtime (127.0.0.1:11435)
.\scripts\start-runtime.ps1
.\scripts\status-runtime.ps1
.\scripts\stop-runtime.ps1

# Benchmark the model (writes evidence/benchmarks/)
python benchmark\bench.py --reps 3

# V3 — complete multi-section websites, one standalone command set (no Claude session):
.\scripts\forge.ps1 doctor                                  # environment + runtime health
.\scripts\forge.ps1 new acme                                # a new independent project
.\scripts\forge.ps1 generate frontend\BRIEF_acme.md acme    # plan + generate a complete site
.\scripts\forge.ps1 preview acme                            # make active + browser-verify
.\scripts\forge.ps1 refine acme frontend\REFINE.md hero     # refine ONE section (0 tokens if deterministic)
.\scripts\forge.ps1 export acme C:\sites\acme               # self-contained, builds with no AI runtime
# Advanced single-file modes: compose BRIEF.md | patch FILE TASK.md | create FILE TASK.md

# Full browser verification (screenshots + a11y + responsive -> evidence\verify)
.\scripts\verify-frontend.ps1
```
Each mode runs: generate -> production build (tsc+vite) -> browser gates (Playwright/axe) -> bounded
repair -> non-destructive rollback. Report + measured numbers: `evidence/GENERATION_V2_REPORT.md`.
Engineer handover package (start here): `docs/QUICKSTART.md`, `docs/ENGINEER_GUIDE.md`,
`docs/PROMPT_PLAYBOOK.md`, `docs/DESIGN_REGISTRY.md`, `docs/TROUBLESHOOTING.md`, `docs/SECURITY.md`.
V2 report: `evidence/GENERATION_V2_REPORT.md`. V3 report: `evidence/GENERATION_V3_REPORT.md`.
Remote: https://github.com/Hasee10/LocalFirst-Frontend-Inference (branch `main`).

## Host & model (measured in M0/M3)
- HP EliteBook 840 G5, i5-8350U (4C/8T), 16 GB RAM, CPU-only inference.
- Model: `qwen3.5:4b-q4_K_M` (4.2B, Q4_K_M, multimodal). See `evidence/benchmarks/summary.md`.

## Constraints honored
On-D: storage, process-scoped env, ERP baseline frozen (read-only), no new paid services, no Docker/WSL,
no global env changes, no exposure beyond localhost.
