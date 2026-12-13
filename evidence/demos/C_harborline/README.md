# Demo C — HARBORLINE OPS (functional enterprise interface)

Brief: `BRIEF.md` (`Page type: application`; fictional freight team). Model: qwen3.5:4b-q4_K_M, Lite, CPU.

| Stage | Run | Calls | Tokens (prompt/gen) | Time | Result |
|---|---|---|---|---|---|
| Real local inference | `1_real_inference` (20261213_205731) | 4 (plan + 3 sections) | 1450 / 1140 | 290.5 s | PASS first run (build + 9 browser gates) |
| Final (zero-token replay) | `2_final_replay` (20261213_210330) | 0 new | 0 / 0 | 34.7 s | PASS. Same model output; application pages now label model-written KPIs as example data and drop the marketing nav CTA the brief did not request |

Requirements (0 tokens): application kind, 3 fixed slots (metrics, data-table, form), and **no
marketing hero forced**. The model chose the `technical` direction.

## What is real and what is mock

| Implemented functionality (real, tested in a browser: `interface_report.json`) | Mock / example |
|---|---|
| Text filter across all columns, live "N of M rows" announcement, empty state | All table rows (shipment ids, cities, ETAs) are model-written **example data**, labelled on the page |
| Sortable columns with `aria-sort`, numeric-aware sort | KPI figures (142, 08:42, 98%) are model-written examples, labelled "Example data" |
| Status pills coloured by meaning (delivered / hold / pending) | No live data source or API |
| Form: labelled fields, required markers, email/number validation, focus moves to the first error | Submit does **not** send anything: no backend is connected, and the page says so |

To make it real, wire a data source and the form `action`; see `docs/ENGINEER_GUIDE.md` → Backend integration.

**Limitation:** the planner supports one-page application layouts (metrics, table, form, text). It does
not yet generate multi-view apps, routing, authentication or persistent state.

**Final accepted build:** `3_final` (20261213_213211), with `interface_report.json` re-run on that build (7/7).
