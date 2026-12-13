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
1. Confidentiality (0ad56ab): briefs -> examples/briefs; private dirs ignored; generated seeds; export
   isolation; test_confidentiality.py.
2. ae00b8e: requirement-driven planning (MONOLITH fix, requirements.py, slots schema, probes in
   evidence/demos/monolith_fix), profiles + doctor + probes (lite probe 5/6 pass; context probe
   miscalibrated -> fixed, rerun pending), streaming client, V4 foundation (6 directions, OFL fonts,
   3 hero compositions, variants, assembly+monolith scenes, lazy 3D, reveal motion, interface
   sections, visuals), design_rules.py, verifier scroll-through.
3. Uncommitted (in progress): explore/select/reject/adopt/status/replay CLI, preferences.py,
   retrieval.py + benchmark fixtures, MiniLM downloaded (23.5 MB, models/micro, sha verified),
   perf.mjs, shoot.mjs, docs (PLAYBOOK, ENGINEER_GUIDE, MODELS, ASSETS), copy cleanup, heading wrap.

## MONOLITH evidence
- Original fail: run 20261213_131750 (plan typed hero as 'scene'; 1 call, 469/450 tok, 117 s).
- Rerun (real inference): run 20261213_142740 -> plan OK first call, 7 calls, 3490/1319 tok, 608.7 s,
  0 normalizations; FAILED browser gate horizontal_overflow @375 (model title "01_STUDIO_MANIFESTO"
  unbreakable; foundation lacked overflow-wrap on .lf-statement__title). Rolled back correctly.
- Fix: heading wrap CSS + semantic copy cleanup; zero-token `forge replay` of the recorded outputs.

## Current task
Replay MONOLITH; then retrieval bench, vision bench, demos A/C/D/E/F/G, perf, npm audit, docs, report.

## Test results (latest)
146/146 Python tests; tsc 0; 3 fixture directions pass all 9 browser gates.

## Blockers
None.
