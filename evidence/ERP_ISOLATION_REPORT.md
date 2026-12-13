# ERP Isolation Report

_Frozen baseline: `D:\ERP_AI_Local_Lab` — treated as read-only throughout the LocalForge bootstrap._

## Isolation guarantees applied

| Concern | LocalForge approach |
|---------|--------------------|
| Project files | LocalForge lives entirely under `D:\Local_Frontend_Inference`. No ERP path is written. |
| Model weights | ERP's `qwen3.5:4b` blobs are **copied** (byte-for-byte) into `D:\Local_Frontend_Inference\models`. Source opened read-only. No symlink/junction/hardlink. |
| Runtime binaries | ERP/shared Ollama at `D:\Ollama` is **copied** into `D:\Local_Frontend_Inference\runtime\ollama`. Source never upgraded/reinstalled/modified. |
| Environment vars | LocalForge sets **process-scoped** `OLLAMA_*` only (within its own PowerShell scripts). Machine/user-level env vars are left exactly as observed. |
| Port | LocalForge binds **127.0.0.1:11435**. ERP default is 11434. No port collision. |
| Concurrency | LocalForge runs `OLLAMA_NUM_PARALLEL=1`, `OLLAMA_MAX_LOADED_MODELS=1`. Operator should avoid running ERP + LocalForge inference simultaneously (CPU-only host). |
| Cloud | `OLLAMA_NO_CLOUD=1` (process-scoped). |
| Services / processes | No ERP process is started or stopped. |

## Pre-bootstrap integrity (2026-12-12)

- ERP model blobs: **14 files, 5.503 GB total.**
- Manifests (SHA-256, first 16 hex): embedding/0.6b `D84267E5DF12E19A`, qwen3.5/2b `2FCBA4E039B23928`, qwen3.5/4b `0BFD9B30A103A15F`.
- All 7 blobs referenced by the `qwen3.5:4b` manifest verified: file SHA-256 == digest in filename → **MATCH** (see `erp_baseline_pre.json`).
- Runtime source `D:\Ollama`: Ollama **0.40.16**, 3197.30 MB.

## Post-bootstrap verification (2026-12-12, M9) — PASS
Re-hashed after the full bootstrap (including the agent runs and verification):

- Manifests (SHA-256, first 16 hex): embedding/0.6b `D84267E5DF12E19A`, qwen3.5/2b `2FCBA4E039B23928`,
  qwen3.5/4b `0BFD9B30A103A15F` — **identical to pre-baseline.**
- Blobs: **14 files, 5.503 GB** — unchanged.
- Global `OLLAMA_MODELS` (User scope) still `D:\ERP_AI_Local_Lab\models\ollama` — **not modified**
  (LocalForge used process-scoped env only; machine scope remained empty).
- Shared `D:\Ollama\ollama.exe` intact (copied, never modified).

**Conclusion: the ERP baseline was not altered in any tracked respect. Isolation held.**

## M10 post-audit re-check (2026-12-12) — PASS
Re-verified after all M10 hardening + audit corrections: manifest SHA-256s **unchanged**
(`D84267E5DF12E19A`, `2FCBA4E039B23928`, `0BFD9B30A103A15F`), blobs **14 / 5.503 GB** unchanged, global
`OLLAMA_MODELS` (User) still `D:\ERP_AI_Local_Lab\models\ollama`, shared `D:\Ollama\ollama.exe` intact, and
**no ERP ollama process was started** by LocalForge. ERP remained frozen and untouched throughout.

## Generation Engine V2 re-check (2026-12-12) — PASS
Re-verified after the V2 work (CREATE/PATCH/COMPOSE modes, foundation, forge CLI, Demos A–E, all of
which ran local inference against the isolated 11435 endpoint):
- Manifest SHA-256s **unchanged**: qwen3-embedding/0.6b `D84267E5DF12E19A`, qwen3.5/2b-q4_K_M
  `2FCBA4E039B23928`, qwen3.5/4b-q4_K_M `0BFD9B30A103A15F` — identical to the pre-bootstrap baseline.
- Blobs: **14 files, 5.503 GB** — unchanged.
- Global `OLLAMA_MODELS` (User scope) still `D:\ERP_AI_Local_Lab\models\ollama`; Machine scope empty —
  **not modified** (V2 used only process-scoped env via scripts/env.ps1).
- Only `ollama.exe` running is the LocalForge runtime (`D:\Local_Frontend_Inference\runtime\ollama\ollama.exe`,
  PID observed 7204). **No ERP process was started.**

**Conclusion: ERP remained frozen and untouched throughout Generation Engine V2.**

## V3 re-check (2026-12-13) — PASS
Re-verified after the V3 product work (multi-section COMPOSE, registry, advanced 3D, projects/export,
and the AURELIS + HALCYON acceptance generations, all local inference on 11435):
- Manifest SHA-256s **unchanged**: `D84267E5DF12E19A`, `2FCBA4E039B23928`, `0BFD9B30A103A15F`.
- Blobs **14 / 5.503 GB** unchanged. Global `OLLAMA_MODELS` (User) still `D:\ERP_AI_Local_Lab\models\ollama`.
- Only `ollama.exe` running is the LocalForge runtime; **no ERP process started**.

**Conclusion: ERP remained frozen and untouched throughout V3.**

## Known limitations
- A full SHA-256 of all 5.503 GB of ERP blobs on every pass is time-costly; integrity is tracked via (a) the manifest hashes above and (b) blob filenames (which are themselves SHA-256 digests) plus count/size. The 7 blobs LocalForge actually reads are fully hash-verified.
- CPU-only host: LocalForge and ERP must not run inference concurrently for acceptable performance; this is an operational note, not an isolation breach.
