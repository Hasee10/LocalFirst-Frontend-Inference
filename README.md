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

# Run a frontend task with the local agent
py -3.10 agent\run_task.py --workspace <project-dir> --task <task-file> `
   --validate "npm run typecheck" --validate "npm run build"
```
A consolidated set of launch commands is finalized in `scripts/` and `evidence/HANDOVER.md` at M9.

## Host & model (measured in M0/M3)
- HP EliteBook 840 G5, i5-8350U (4C/8T), 16 GB RAM, CPU-only inference.
- Model: `qwen3.5:4b-q4_K_M` (4.2B, Q4_K_M, multimodal). See `evidence/benchmarks/summary.md`.

## Constraints honored
On-D: storage, process-scoped env, ERP baseline frozen (read-only), no new paid services, no Docker/WSL,
no global env changes, no exposure beyond localhost.
