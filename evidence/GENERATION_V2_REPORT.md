# LocalForge — Generation Engine V2: Final Report

_Scope: efficiency + reliability correction after the M0–M10 bootstrap. No bootstrap repeated._
_Diagnosis detail: `evidence/GENERATION_V2_DIAGNOSIS.md`. ERP check: `evidence/ERP_ISOLATION_REPORT.md`._

## 1. Root-cause analysis
Three independent attempts failed to produce a usable Hero.tsx. Inspecting the **actual** raw responses
(evidence/agent_runs/20261212_195656, _202704, _210437) showed every attempt emitted the memorized
GitHub octocat `<svg><path d="M12 2C6.477…">` — ~730 chars (~250–400 output tokens) — **even when the
prompt forbade SVG**. That boilerplate exhausted the output budget before the file closed →
truncation → JSONDecodeError (JSON mode) or discarded cap-hit (raw mode). The hidden JSON-recovery call
re-ran a full ~377 s generation and **hallucinated a wrong model name (`Llama-3-8B`)**. The budget was
not too small — full-file free generation is the wrong unit of work for a 4B CPU model.

## 2. Actual implementation changes
- **client.py**: `format` accepts a JSON **schema** (schema-constrained decoding, verified on Ollama
  0.40.16 — valid object in 24 tokens); `stop` sequences to halt boilerplate before it burns the budget;
  explicit `done_reason` recorded.
- **modes.py** — three narrow modes, each a thin subclass reusing the snapshot → build + browser-gate →
  bounded-repair → non-destructive rollback loop:
  - **CREATE** (fallback): raw single-file source, operator-fixed path, boilerplate prevented (stop) +
    rejected, truncation rejected, **no hidden recovery**.
  - **PATCH** (secondary): schema-constrained exact-match find/replace; deterministic apply rejects
    missing/ambiguous/overlapping/no-op edits before any write; one explicit, logged, bounded corrective
    retry; never a full-file fallback.
  - **COMPOSE** (primary): model returns only a schema-constrained design spec; `validate_and_complete_spec`
    does **independent** semantic + safety validation (enums, #RRGGBB, href scheme, meta shape) and
    **WCAG-AA contrast**, deriving muted/accentInk/panel/panelInk so the contrast gate cannot fail on a
    model mistake; writes `src/generated/heroSpec.ts` (type-checked against HeroSpec).
- **foundation/** (Claude-authored, labeled): tokens→CSS-vars, editorial `SplitHero`, accessible
  primitives, configurable `Scene3D` (geometry/color/motion + WebGL fallback). The model configures it
  via the spec and makes the design decisions.
- **forge.py** + **scripts/forge.ps1**: one standalone CLI (`compose`/`patch`/`create` + runtime control).
- **tests**: 55 total (18 safety unchanged + 37 new mode/compose tests).

## 3. CREATE / PATCH / COMPOSE acceptance results (real local Qwen inference)
| Demo | Mode | Result | Gates | Evidence |
|------|------|--------|-------|----------|
| A | CREATE | ✅ PASS | build + 9/9 browser | EngineStatus.tsx; evidence/demos/A_create |
| B | PATCH | ✅ PASS | build + 9/9 browser | restyle; evidence/demos/B_patch |
| C | COMPOSE | ✅ PASS | build + 9/9 browser | LOCALFIRST; evidence/demos/C_compose_localfirst |
| D | COMPOSE | ✅ PASS | build + 9/9 browser | NOCTURNE (2nd brand); evidence/demos/D_compose_nocturne |
| E | COMPOSE (standalone) | ✅ PASS | build + 9/9 browser | evidence/demos/E_standalone/run.txt |

Demo D is a genuinely different identity from C — editorial-centered vs split, serif vs grotesk, near-black
+ cyan vs ivory + copper, torus-knot vs box, inverted light meta panel — i.e. real generalization, not a recolor.

## 4. Measured inference (actual tokens / duration; `done_reason` and all calls logged)
| Demo | prompt tok | gen tok | calls | elapsed | note |
|------|-----------:|--------:|------:|--------:|------|
| A CREATE | 755 | **424** | 1 | 157.7 s | cap 1200; no repair |
| B PATCH | 770 | **133** | 1 | 26.4 s | vs 424 to regenerate the same file (~69% fewer) |
| C COMPOSE | 546 | **342** | 1 | 104.8 s | |
| D COMPOSE | 665 | **301** | 1 | 92.9 s | after 1 bounded corrective retry on an earlier run |
| E COMPOSE | 600 | **323** | 1 | 113.2 s | standalone via forge.ps1 |

Against §9 targets: PATCH ≤400 gen → **133** ✅; COMPOSE ≤500 gen → **342/301/323** ✅; CREATE within an
explicit budget → **424** of 1200 ✅; one attempt for simple changes ✅; ≤1 bounded repair ✅; no hidden
retries ✅; no accepted truncated output ✅. (For comparison, the three failed baseline attempts spent
2800/2800/1000 gen tokens and produced nothing.)

## 5. Real screenshots
Desktop (1440) + tablet (768) + mobile (375) + dark-scheme (375) per demo, under `evidence/demos/<demo>/`
(versioned via a `.gitignore` exception). `verify_report.json` beside each records the 9 gate results.

## 6. Safety regression results
`python -m pytest agent/tests/` → **55 passed** (18 safety invariants + 37 mode/compose). Browser/a11y
gates were **not** weakened (same 9 fail-closed gates). Every mode routes writes through the unchanged
`resolve_in_workspace` allowlist + protected-path rules and the non-destructive snapshot/rollback.

## 7. Known limitations
- ~6 gen tok/s on CPU; COMPOSE is the fast path (~300 tokens). A browser-feedback repair is a full
  build+browser pass (~2–5 min); default is ≤1.
- COMPOSE constrains the model to the foundation's vocabulary (by design); a genuinely novel layout
  needs CREATE or a new Claude-authored primitive. 4B unaided from-scratch R3F remains unreliable.
- Dependency vulnerabilities unchanged at **7 (3 moderate, 4 high)**, all dev/build/test transitive;
  **no new dependencies added**; not force-upgraded (see HANDOVER §7). Not enterprise-ready on tests alone.
- Palette **contrast is guaranteed by construction**; other aesthetic quality is shown via real screenshots,
  not a fabricated score.

## 8. Exact standalone workflow (fresh PowerShell, no Claude session)
```powershell
cd D:\Local_Frontend_Inference
.\scripts\forge.ps1 status                                   # (auto-starts the runtime if needed)
# PRIMARY — design a hero from a brief:
.\scripts\forge.ps1 compose frontend\BRIEF_localfirst.md
# SECONDARY — targeted edit of an existing file:
.\scripts\forge.ps1 patch src\EngineStatus.tsx frontend\TASK_demoB_restyle.md
# FALLBACK — a novel small component:
.\scripts\forge.ps1 create src\EngineStatus.tsx frontend\TASK_demoA_engine_status.md
.\scripts\forge.ps1 verify                                   # browser-verify the current app
```
No paid model participates; all inference is local Qwen on 127.0.0.1:11435.

## 9. Final GitHub commit SHA
`main` only, no branches/worktrees, no force-push. The handover SHA is the latest commit on
`origin/main` (see `git rev-parse origin/main`), stated in the session handover message.

## 10. ERP preservation verification
Re-checked post-V2: manifest SHA-256s and 14-blob/5.503 GB inventory **unchanged**, global
`OLLAMA_MODELS` still points at ERP and untouched, and **no ERP process started** — only the LocalForge
runtime runs. Detail: `evidence/ERP_ISOLATION_REPORT.md` (V2 re-check section).
