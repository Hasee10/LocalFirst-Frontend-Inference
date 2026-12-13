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

## Completed (all pushed to origin/main)
- Confidentiality isolation; requirement-driven planning (MONOLITH fix); profiles + doctor + probes;
  V4 foundation (directions, fonts, compositions, assembly/monolith 3D, motion, visuals, interface
  sections); design_rules; retrieval (MiniLM kept); preferences; explore/select/reject/adopt/replay/status;
  rollback scoped to run-written files; npm audit 5 -> 0; perf/interface/shoot/vision tooling; docs.
- Demos: A KESTREL, B MONOLITH, C HARBORLINE, D explore, E refine, F export, G portability. Evidence in
  evidence/demos/*; final report evidence/V4_REPORT.md; ERP re-check evidence/erp_check_v4.json (unchanged).

## Current task
None. V4 release gate delivered (prerender/hydration, deferred 3D, setup.py, PID-safe runtime, fresh-install
test in D:\LF_install_test). Runtime left STOPPED (start with forge.ps1 start).

## Remaining (needs humans / other hardware)
Independent visual review (rubric), fresh-workstation install test, three-engineer pilot, validation of a
standard/pro model on stronger hardware, optional SSG prerender for low-end mobile LCP.

## Test results (latest)
160/160 Python tests (also 160/160 in a fresh clone); tsc 0; 9 browser gates on demos A/B/C + export; 8 3D gates (assembly);
interface 7/7; npm audit 0.

## Blockers
None.
