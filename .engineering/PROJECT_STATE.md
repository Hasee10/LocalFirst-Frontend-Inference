# PROJECT_STATE — LocalFirst V5 (application intelligence & enterprise dashboard engine)

Recovery ledger. Git + files are truth; keep this short. Update at every milestone.

## Authorization (user, 2026-12-15, quoted)
> "Proceed autonomously within this approved scope. Do not stop at a design proposal and ask for routine
> approval." / "Proceed autonomously. Implement, verify, checkpoint, push and deliver the handover."
Scope = Phases A–H + demos A (NEXORA) / B (QUANTIX) / C (SENTINEL) + handover of the brief
"LOCALFIRST — APPLICATION INTELLIGENCE & ENTERPRISE DASHBOARD ENGINE".
Limits: keep Qwen 4B + MiniLM + Lite; no model downloads / fine-tuning; no new frontend framework; no new
chart dependency unless native is insufficient; no backend/auth/DB; main only; no force-push; ERP + global
Ollama untouched; preserve accepted projects + manual edits; Claude must not author final demo specs.

## Baseline (verified 2026-12-15)
HEAD 1bad1e8 == origin/main. 160/160 Python tests. Doctor path fix already in 1bad1e8.
Private evidence snapshot: evidence/private/preserved_20261215/ (projects aether/nexora/nexora-kpi, runs
20261214_*, verify dirs, briefs; MANIFEST.sha256). Untracked evidence/verify/20261214_* = private screenshots.

## Design (V5, additive)
- Root cause NEXORA: classify_line rule order (data-table cue "orders" precedes metrics). Fix: head-noun
  precedence (phrase before "showing/with/…", rightmost type noun wins), then full line.
- Application briefs -> NEW additive ApplicationSpec (`kind: "application"`), rendered by a separate
  app foundation (src/foundation/app, `.lfa-` CSS). Existing PageSpec projects untouched (no migration).
- Model decides: brand, theme (mode/accent/density), views+nav, widget selection, dataset fields/types,
  sample records, chart/table/form config. Deterministic: brief-supplied aggregates (exact), required
  columns/fields/record counts, derived KPIs, cross-widget filters, form options from shared datasets.
- Hash routing (#/view), native SVG charts, fixture data mode + typed adapter contract.

## Current task
Phase A (requirements reliability).

## Test results (latest)
160/160 Python (baseline).

## Blockers
None.
