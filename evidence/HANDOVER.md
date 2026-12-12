# LocalForge — HANDOVER

_Bootstrap completed 2026-12-12 by Claude (Opus 4.8). This document lets another assistant or the user
continue without Claude. The flagship 3D landing page was intentionally NOT built; it is produced later
by the local agent._

## 1. Milestone status

| ID | Milestone | Status | Evidence |
|----|-----------|--------|----------|
| M0 | Preflight (HW/disk/tooling) | ✅ PASS | `evidence/preflight.json` |
| —  | ERP isolation baseline | ✅ PASS | `evidence/ERP_ISOLATION_REPORT.md`, `evidence/erp_baseline_pre.json` |
| M1 | Isolated Ollama runtime (port 11435) | ✅ PASS | `scripts/*`, runtime serving on 127.0.0.1:11435 |
| M2 | Primary model copy + verify | ✅ PASS | 7 blobs SHA-256 MATCH; CPU generation confirmed |
| M3 | Real model benchmark | ✅ PASS | `evidence/benchmarks/{results.json,summary.md}` |
| M4 | Local Python frontend agent | ✅ PASS | `agent/localforge/*`; safety boundary unit-checked |
| M5 | Knowledge + skills | ✅ PASS | `skills/*` (11), governance `*.md` |
| M6 | Frontend foundation | ✅ PASS | `frontend/` builds (`tsc`+`vite build` exit 0) |
| M7 | Verification engine | ✅ PASS | `frontend/tests/verify.mjs`; 7/7 gates on scaffold |
| M8 | Autonomous acceptance | ✅ PASS | `evidence/agent_runs/*`, `evidence/verify/*` |
| M9 | Handover | ✅ (this file) | — |

**No milestones are FAILED or BLOCKED.** One capability (8192-token context) is UNVALIDATED due to RAM
headroom — see §9.

## 2. Installed versions (reused; nothing new installed system-wide)
- Node `v22.22.3`, npm `10.9.8`, Python `3.10.11` (+ py launcher 3.13.6), Git `2.55.0.windows.1`.
- Ollama `0.40.16` (copied into `runtime/ollama`; the shared `D:\Ollama` install was not modified).
- Model: `qwen3.5:4b-q4_K_M` (4.2B, Q4_K_M, multimodal/vision).

## 3. Final directory structure
```
D:\Local_Frontend_Inference\
├─ runtime/ollama/      independent Ollama copy (CPU)        [gitignored]
├─ runtime/{tmp,npm-cache}  process-scoped scratch/cache     [gitignored]
├─ models/             isolated Ollama store (qwen3.5:4b)    [gitignored]
├─ scripts/            env/start/stop/status/benchmark/run-task/verify-frontend/review/localforge.ps1
├─ agent/localforge/   core.py client.py skills.py agent.py  (+ run_task.py)
├─ skills/             11 skills + SOURCES.md
├─ benchmark/          bench.py + fixtures/vision_test.png
├─ frontend/           Vite+React+TS scaffold, Hero.tsx (agent-authored), tests/verify.mjs
│                      node_modules/ dist/                    [gitignored]
├─ evidence/           preflight, benchmarks, agent_runs, verify, isolation + this handover
├─ AGENTS.md ARCHITECTURE.md DESIGN_STANDARDS.md QUALITY_GATE.md ROADMAP.md README.md STATUS.md
```

## 4. Disk consumption / remaining
- models 3.17 GB · runtime/ollama 3.20 GB · npm-cache 0.38 GB · frontend/node_modules 0.22 GB · evidence small.
- Project total ≈ 6.9 GB. **D: free ≈ 21.8 GB** (reserve of ≥10 GB maintained). C: untouched (~2.6 GB).
- Playwright reused installed **Edge** (no browser download).

## 5. Measured inference speed + memory (M3, CPU, real)
- Placement: **100% CPU** (model ~3.0 GB resident; vram 0).
- Cold load ~6 s. **Generation ≈ 6 tok/s** (median of 3 reps); prompt eval ≈ 75 tok/s.
- Threads 4 vs 8: 5.03 vs 5.23 tok/s (negligible — memory-bandwidth bound).
- Non-thinking (5.69 tok/s) faster than thinking (5.09 tok/s) for routine work → default non-thinking.
- Memory: system available RAM dropped ~2.6 GB while loaded (the meaningful footprint). Min free during
  runs ~3.1 GB.

## 6. Capability benchmark results (M3) — all genuine model output
6/6 PASS: TypeScript React component · responsive CSS · broken-component repair · design-spec adherence
· schema-valid JSON · **vision** (read "HELLO", identified blue). See `evidence/benchmarks/summary.md`.

## 7. Autonomous smoke-test evidence (M8)
- `frontend/TASK_hero.md` → local model wrote `src/Hero.tsx` (useState toggle, accessible button,
  clamp() responsive). tsc + build PASS on first generation. (`evidence/agent_runs/20261212_140954`)
- Browser gates caught a **real** serious color-contrast violation.
- Controlled compile defect (`isDarkTypo`) injected → agent diagnosed + repaired, tsc/build PASS
  (`evidence/agent_runs/20261212_141851`).
- Accessibility repair task → agent set button bg `#1e3a8a` (≈8.6:1) → **all 7 browser gates PASS**
  (`evidence/verify/20261212_143138/verify_report.json`, screenshots at 375/768/1440).
- Claude did NOT write or repair the hero; all implementation is the local model's output (raw I/O in
  each run's `infer_*.json`, redacted).

## 8. Exact operating commands (PowerShell, from `D:\Local_Frontend_Inference`)
```powershell
.\scripts\localforge.ps1 start        # start runtime (127.0.0.1:11435)
.\scripts\localforge.ps1 status       # runtime + loaded model
.\scripts\localforge.ps1 benchmark    # model benchmark -> evidence/benchmarks/
.\scripts\localforge.ps1 task -Task frontend\TASK_hero.md   # run a frontend task via the local agent
.\scripts\localforge.ps1 review       # summarize the latest agent run (report + diffs)
.\scripts\localforge.ps1 verify       # build + browser gates -> evidence/verify/
.\scripts\localforge.ps1 stop         # stop ONLY LocalForge's runtime
```

## 9. Unresolved problems / limitations
- **8192-token context UNVALIDATED:** M3's RAM guard skipped it (free RAM fell to ~3.1 GB). Use 4096 as
  the proven default; retest 8192 only with more free RAM (close other apps).
- **CPU speed:** ~6 tok/s. A ~300-token file ≈ 1 min; a full hero took ~2–5 min. Keep agent tasks small
  and sectioned. The flagship page must be generated section-by-section, not in one call.
- **Small-model drift:** the 4B model needs tight tasks, a schema example, and clean context (lockfiles
  were excluded after poisoning an early run). Prop-less components and relaxed `noUnusedLocals` reduce
  avoidable TS failures. See `agent/localforge/agent.py`.
- **Per-process memory metric** in the benchmark under-reports (runner is a child process); rely on the
  system-available-RAM delta.
- **Git remote:** none configured yet. Commits are local on `main`. Provide an `origin` URL to push
  (see §10 and `AGENTS.md` git policy). Claude did not create a remote or push externally.
- GitHub MCP connector and Graphiti memory were unavailable this session (unrelated to LocalForge).

## 10. Recommended next step toward the flagship 3D landing page
1. Set the remote and push: `git remote add origin <URL>` then `git push -u origin main`.
2. Warm up: run 2–3 small component tasks through the agent and pass all gates (build confidence).
3. Write a concrete creative brief (narrative, palette, type, motion, the 3D centerpiece) as a task file.
4. Generate **section by section** (layout → content → R3F 3D scene → motion), verifying each before the
   next — never one giant generation (CPU speed + small-model drift make that fail).
5. For the 3D scene use R3F + Drei, cap DPR, provide a WebGL fallback and reduced-motion path (gates 8–9).
6. Assemble, run full verification at 375/768/1440, then have a human judge originality (vision critique
   is advisory only). See `ROADMAP.md`.
