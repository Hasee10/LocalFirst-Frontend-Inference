# PROJECT_STATE — LocalFirst V4 (adaptive design intelligence release)

Recovery ledger. Git + files are truth; keep this short. Update at every milestone.

## Authorization (user, 2026-12-13, quoted)
> "Work autonomously within this approved scope. Do not stop after producing another architecture
> proposal and ask for approval." — scope = Phases A–G + demos A–G + handover of the V4 brief
> ("LOCALFIRST — ADAPTIVE DESIGN INTELLIGENCE & PROFESSIONAL FRONTEND RELEASE").
Limits: no large model downloads; retrieval micromodel ≤500 MB combined; ERP untouched; main only;
no force-push; no paid inference; Claude must not author final demo specs.

## Baseline (verified at session start)
- HEAD a89be8c, clean tree. 81/81 Python tests, tsc 0. Runtime down.
- MONOLITH: NOT running. Last run 20261213_131750 = ERROR "plan must include a 'hero' section"
  (model typed id 'hero' as 'scene'). Preserved privately: projects/monolith/{BRIEF.md,preserved/}.

## Completed
1. Confidentiality: briefs/tasks moved frontend/ → examples/briefs (sanitized, fictional, published);
   frontend/*.md, frontend/src/generated/, evidence/{agent_runs,private,perf,vision}/, exports/ ignored;
   generated seeds via frontend/scripts/ensure-generated.mjs (prebuild); export resets candidates +
   drops *.md; tests/test_confidentiality.py. MONOLITH root cause fixed (deterministic hero promotion).

## Current task
Phase A — model profiles + capability probes + doctor.

## Remaining
A profiles/doctor · B retrieval bench, design rules, preference log, vision bench · C visual
foundations (fonts, directions, composition variants, 2 scene families, motion, visuals) · D explore ·
E streaming/accounting · F perf bench + npm audit · G CLI/docs · Demos A–G · final report.

## Test results (latest)
86/86 Python tests; frontend build OK.

## Blockers
None.
