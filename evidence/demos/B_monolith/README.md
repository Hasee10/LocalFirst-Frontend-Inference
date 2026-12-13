# Demo B — MONOLITH (architectural studio) and the planning-failure fix

Brief: `BRIEF.md` (the user's original MONOLITH brief, unchanged). Model: qwen3.5:4b-q4_K_M, Lite
profile, CPU. All copy and design decisions below are local-model output. The rendered components are
the Claude-authored foundation.

| Stage | Run | Calls | Tokens (prompt/gen) | Time | Result |
|---|---|---|---|---|---|
| 1. Original V3 run | `1_original_failure` (20261213_131750) | 1 | 469 / 450 | 117 s | ERROR: plan rejected. The model typed its `hero` section as `scene`; the V3 validator discarded the whole plan. |
| 2. Rerun after the planning fix (real inference) | `2_rerun_real_inference` (20261213_142740) | 7 (plan + 6 sections, no corrective) | 3490 / 1319 | 608.7 s | Plan correct on the first call (fixed-slot schema: all 6 requested sections, in order, orbital 3D in the hero). Rejected by the browser gate `horizontal_overflow` at 375 px, rolled back, project untouched. |
| 3. Zero-token replay after the foundation fix | `3_replay_accepted` (20261213_203905) | 0 new (replays stage 2's recorded outputs) | 0 / 0 | 38 s | PASS: build plus all 9 browser gates; persisted to the project. |

## Root causes

1. **Planning (stage 1).** `PAGE_PLAN_SYSTEM` asked for a hero first, but `PAGE_PLAN_SCHEMA` did not
   enforce one, so the validator rejected an otherwise valid plan. The fix moves mandatory structure out
   of the model: `requirements.py` extracts the six numbered sections from the brief (0 tokens). The plan
   schema then makes them fixed slots whose types are single-value enums, and the runtime enforces that
   (`../monolith_fix/schema_enforcement_probe.md`). Replaying the stage-1 plan through the new validator
   recovers it with 2 logged normalizations and no extra call (`agent/tests/test_planning.py`).
2. **Rendering (stage 2).** The model titled the studio section `01_STUDIO_MANIFESTO`, a single
   unbreakable string 383 px wide in a 337 px column. `.lf-statement__title` lacked `overflow-wrap`.
   The fix: wrap safety on all heading and label classes, plus deterministic copy cleanup. Identifier-style
   strings become words ("Studio Manifesto"), and meta items that merely dump design tokens are dropped
   (the model had listed `surface/ink/accent` hex values as hero facts).

Stage 3 uses `forge replay`. It feeds the **exact recorded model responses** of stage 2 back through the
current validators, composer and gates. Nothing is re-generated or hand-written.

Screenshots for desktop, tablet, mobile and dark-scheme mobile come from the same accepted build:
`3_replay_accepted/screenshot_{1440,768,375,dark_375}.png`.

**Final accepted version:** `4_final_replay` (20261213_205541). This is the same recorded stage-2 model
output, replayed at 0 tokens after two further deterministic improvements: an editorial paragraph that
merely repeated the pull quote is dropped, and dark bands are dark relative to the palette. It runs on
the patched toolchain (vite 6.4.6, postcss 8.5.34, @playwright/test 1.65.1; `npm audit`: 0
vulnerabilities). All 9 browser gates pass.

**Current accepted revision:** `5_final_after_refine`. This is the stage-4 page after Demo E (one-section
refine + an engineer's manual edit), rendered on the final foundation; all 9 gates pass. Its
`page.spec.json` is included.
