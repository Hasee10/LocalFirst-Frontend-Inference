# V5 report — application intelligence & enterprise dashboard engine

_2026-12-15 · host i5-8350U, 16 GB, CPU-only, Windows 11 · profile **lite** (Qwen 3.5 4B q4_K_M, ctx 4096) ·
MiniLM retrieval active · no paid inference_

All numbers below were measured on this machine. Screenshots, generated specs, raw inference records and
per-run reports are **private** (git-ignored: `projects/`, `evidence/agent_runs/`, `evidence/private/v5_demos/`,
`evidence/verify/2026*/`); this file holds only aggregate results. Nothing here declares enterprise readiness:
independent visual review, a second-workstation install and the three-engineer pilot are still required.

## 1. Root-cause analysis

| Defect (evidence) | Root cause | Fix |
|---|---|---|
| NEXORA section 1 became a data table (run 20261214_165554) | `classify_line` tried rules in a fixed order over the whole line; "…open **orders**…" hit the table rule before "metrics" | head-noun precedence: the phrase before *showing/with/…* decides, rightmost type noun wins, kind-aware (`requirements.py`). The **unmodified** brief now resolves to metrics / data-table / form (regression test pins its SHA-256) |
| NEXORA-KPI rendered as a luxe serif marketing page, "Total Spend (FY24)", no shell (run 20261214_174904) | applications were PageSpec sections styled by marketing art directions; the model picked `luxe`/serif and invented a fiscal period; a colour (`#0A192F`) was accepted as a link | new additive **ApplicationSpec** + application foundation; supplied figures shown verbatim; legacy app path can no longer pick luxe/editorial/cinematic or serif against the brief; colour-as-href rejected |
| App plan truncated at 700 tokens (Demo A #1) | model re-declared datasets and wrote long free-text dataset references per widget | brief-defined datasets built at 0 tokens; widgets reference datasets by a 1-token integer |
| Model added a dataset restating the supplied totals and bound the spend chart to it (Demo A #2) | nothing prevented "aggregate" datasets that would force invented numbers | numeric datasets restating supplied figures are rejected, duplicates of brief datasets merged, charts rebound to groupable data |
| 10 records truncated at 650 tokens (Demo B #1) | record objects repeat every key: ~130 tokens/record | columnar records (typed fixed-length arrays per field); old shape still replays |
| QUANTIX: "Net Profit" = sum of income; "Monthly Revenue" = all-time total; "Revenue vs Expenses" drawn as one line | derived KPIs/titles were free text | label-honesty rules (no period or calculation claims, labels must name what they measure), multi-series charts, titles may only name shown measures |
| SENTINEL: "Latency & Throughput Trends" bound to a count of deployments; all 8 measurements in one month → 1 point | no dataset held latency/throughput over time; monthly buckets only | temporal chart requests get a brief-defined time-series dataset (records model-written), one line per named measure, rates averaged; adaptive day/week/month buckets |
| Existing `axe_after_interaction` gate clicked a hidden desktop control; focused skip link covered the mobile menu | gate assumed the first DOM button is visible | gate (and perf tool) interact with the first *visible* button; skip link shows top-centre |

## 2. Architecture (additive)

`requirements.analyze` + `app_requirements` (0 tokens) → `app_plan` → `data_<dataset>` → `view_<view>` →
deterministic enforcement → `validate_app_spec` + `check_brief_preserved` → build → prerender → 9 browser
gates + `app_functional` gate → accept (persist) or restore. Details: `ARCHITECTURE.md` (V5),
`docs/APPLICATIONS.md`. Marketing PageSpec projects are untouched; pre-V5 recorded runs replay through the
legacy path.

## 3. Component inventory (Claude-authored foundation, `frontend/src/foundation/app`)

Shell (sidebar · collapse · mobile drawer · breadcrumbs · contextual actions · hash routing · theme toggle ·
cross-widget filter bar with date range) · KPI cards (supplied / derived, `where`, status, sparkline) ·
native SVG charts (line, bar, donut, multi-series, sparkline; keyboard/hover inspection, legends, data
table) · data grid (typed sort, search, pagination, selection, CSV, details drawer, empty/loading/error) ·
forms (text, email, number+range, date, select, textarea; dataset-bound options; dialog or inline; honest
status) · native `<dialog>` modal/drawer with focus containment · `.lfa` design system (light/dark,
compact/comfortable, AA tokens, tabular numerals) · `DataAdapter` contract + fixture adapter.

## 4. Demonstrations (real local inference)

| Demo | Accepted run | Calls | Prompt / generated tokens | Inference s | Run s | Result |
|---|---|---|---|---|---|---|
| A NEXORA (original brief) | 20261215_165845 | 5 | 2,594 / **1,258** | 562 | 654 | generated + built; first gate run hit the harness defect above → zero-token replay PASS |
| B QUANTIX (4 views) | 20261215_172815 | 6 | 2,923 / 2,077 | 829 | 924 | generated + built + 9 gates; functional oracle defect → zero-token replay PASS |
| C SENTINEL (4 views, 3 datasets) | 20261215_183452 | 8 | 3,975 / 2,252 | 1,010 | 1,141 | **PASS first run** (build, 9 gates, app_functional) |

Failed / aborted attempts (kept as evidence, all rolled back, nothing persisted): A #1 20261215_164339
(plan truncated, 778/700), A #2 20261215_165022 (stopped by me after the plan showed the aggregate-dataset
defect, 833/581), B #1 20261215_171944 (records truncated, 1,153/1,200), C #1 20261215_175401 (session
interrupted during call 7 of 7). Every accepted spec's configuration, copy and fictional records come from
the local model; deterministic corrections are logged in each run (`normalized`). Final zero-token replays
through the committed engine: 20261215_190222 / 190353 / 190521 — all PASS.

Supplied NEXORA figures render verbatim ($248,500 · 24 · 18 · 3, "Supplied figure"); the 5-supplier sample
is labelled as a sample of the 24-supplier population and was scaled ×0.30 so it cannot exceed the supplied
total. QUANTIX derives revenue/expenses from its 10 transactions (the 4B model wrote only one income
record; the UI shows that truthfully). SENTINEL states its monitoring values are fictional examples.

Token targets: typical dashboard ≤ 1,500 → NEXORA **1,258** ✔. Larger multi-view apps are bounded by
per-call caps (plan 700, each dataset 650, each view 450) and the 24-call budget (hard maximum 4,900
generated tokens for 3 datasets + 5 views); measured 2,077 and 2,252.

## 5. Refinement and efficiency

| Request | Calls | Generated tokens | Time |
|---|---|---|---|
| "Show spend by supplier risk level as a donut" (`procurement-overview-chart-2`, run 20261215_190657) | 1 | **43** | 31 s inference, 114 s incl. build + gates |
| "Switch to dark mode" (run 20261215_190858) | 0 | 0 | build + gates only |
| filtering, sorting, search, paging, theme toggle | 0 | 0 | runtime UI |

`MaxRepairs=0` and corrective retries off throughout; every call capped; no hidden retries.

## 6. Functional verification (`tests/app.mjs`, real Edge)

| Target | Applicable checks | Pass | n/a (feature not in that spec) |
|---|---|---|---|
| Foundation fixture (`?fixture=app`) | 29 | 29 | none |
| NEXORA | 24 | 24 | date range, date sort, pagination, selection, dialog form |
| QUANTIX | 26 | 26 | pagination, selection, dialog form |
| SENTINEL | 25 | 25 | date sort, pagination, selection, dialog form |

Checks: sidebar navigation + focus, back/forward, deep link, unknown-route fallback, collapse, mobile drawer
(open, Esc, focus return, navigate), supplied + derived KPI values, cross-widget filter (table, KPIs, chart
totals), clear, date range, numeric/currency sort, date sort, search, empty state, pagination, selection,
CSV export, details drawer, dialog keyboard containment, required + range validation, honest submission,
dataset-bound options, theme toggle (+ persistence + axe in dark), axe on every view, responsive layout and
charts at 375/768/1440, no 3D/WebGL requests, no runtime errors. The 9 pre-existing gates also pass on all
three demos.

## 7. Regression, performance, security

* Python **199/199** (160 pre-existing + 39 new); `tsc` 0 errors; production build + prerender OK.
* Marketing: renderers/styles byte-identical to the pre-V5 baseline; AETHER re-verified (9/9 gates); its
  screenshots match the pre-V5 ones in height at all widths, differing pixels ≤ 0.3% and confined to the
  animated 3D hero. Marketing retrieval output byte-identical (BM25 and MiniLM).
* Lab perf, standalone SENTINEL export: desktop FCP/LCP 576 ms, CLS 0, max interaction 40 ms; mobile
  profile (4× CPU, 150 ms RTT, 1.6 Mbps) FCP/LCP 1,568 ms, CLS 0, max interaction 168 ms, long tasks
  673 ms; no 3D, 0 runtime errors, no overflow. Transfer: JS 227 KB, CSS 51 KB (uncompressed preview
  server; gzip ≈ 73 KB / 12 KB). The application stylesheet and code are also in the marketing bundle
  (isolated by class, not loaded lazily); that size increase was not separately measured.
* `npm audit`: 0 vulnerabilities (production and all). No dependency added.
* Export: SENTINEL exported to `D:\LF_v5_export_sentinel`, `npm ci` + `npm run build` with no AI runtime;
  no other project's names in its source or build.
* ERP isolation: `evidence/erp_check_v5.json` — manifests, 14 blobs / 5,909,097,435 bytes and global
  Ollama settings identical to the recorded baseline; nothing listening on 11434.

## 8. Known limitations

* The 4B model's sample data can be lopsided (QUANTIX: 1 income vs 9 expenses) and its view descriptions are
  often generic (omitted by rule). Visual quality is reasonable but has not been independently reviewed.
* One measure per chart axis; series split ≤ 4 values; derived KPIs support one equality filter.
* Filters are per view and not in the URL. Live-adapter loading/error states are implemented but only the
  fixture adapter was exercised.
* Generation is slow on this CPU (~2.5–3 tok/s measured during runs): 10–19 minutes per application.
* The NEXORA brief is committed as a test fixture (`agent/tests/fixtures/nexora_brief.md`) because the
  regression must use the unmodified original; it is fictional demo content.

## 9. Still required (not claimed)

Independent visual assessment · second-workstation installation · three-engineer pilot · validation of a
standard/pro model on stronger hardware.
