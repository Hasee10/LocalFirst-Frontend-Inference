# Applications: dashboards, analytics tools and admin portals (V5)

LocalFirst builds two kinds of frontend from a plain-English brief:

| Brief says | Engine builds | Spec | Renderer |
|---|---|---|---|
| a website (default) | multi-section marketing site | `PageSpec` | `src/foundation/sections` (`.lf-*` styles) |
| `Page type: application`, or words like *dashboard, console, admin, portal, internal tool* | an application workspace | `ApplicationSpec` | `src/foundation/app` (`.lfa-*` styles) |

The two design systems are isolated: application styles are all scoped under `.lfa`, marketing styles
under `.lf-`, and a test (`test_styles_are_isolated`) fails if an application rule escapes its scope.
Existing projects are never migrated: a project keeps the spec type it was generated with.

## The workflow (PowerShell, no Claude, no paid AI)

```powershell
.\scripts\forge.ps1 start                                   # local runtime (Qwen 4B, CPU)
.\scripts\forge.ps1 new procurement                         # 1. create a project
notepad projects\procurement\BRIEF.md                       # 2. write the brief (examples below)
.\scripts\forge.ps1 generate projects\procurement\BRIEF.md procurement   # 3. generate + build + verify
.\scripts\forge.ps1 preview procurement                     # 4. make active + browser-verify
cd frontend; npm run preview                                #    then open http://127.0.0.1:4173
.\scripts\forge.ps1 status procurement                      #    lists the widget ids
.\scripts\forge.ps1 refine procurement projects\procurement\REFINE.md overview-chart-2   # 5. one widget
.\scripts\forge.ps1 export procurement D:\out\procurement   # 6. editable, runtime-independent source
```

`generate` only saves the project after the build, the 9 browser gates and the application functional
gate all pass; on failure the previous project and generated files are restored.

### Refinement costs

| Request (REFINE.md) | Cost |
|---|---|
| `Switch to dark mode` / `light mode` | 0 tokens (deterministic) |
| `Make it comfortable density` / `compact density` | 0 tokens |
| `Use accent #0F766E as the brand colour` | 0 tokens (contrast-corrected for both themes) |
| `Show spend by risk as a donut` + widget id | 1 call, only that widget regenerated |
| filtering, sorting, searching, paging, light/dark toggle | runtime UI, no inference at all |

KPI widgets that show **supplied** figures cannot be regenerated: change the brief instead.

## Writing an application brief

The engine extracts everything you state explicitly **before** any inference, and enforces it:

* `Page type: application` (or dashboard / console / admin / portal wording) selects the application engine.
* A numbered list of sections fixes the required widgets. The **head noun** decides the type:
  `Procurement metrics showing ... open orders` is a KPI strip (not a table), `Supplier records table with ...`
  is a table, `Purchase request form with ...` is a form, `Spending analytics by category` is a chart.
* `... with a, b, c and d` lists the **required columns / form fields** — they are always present.
* `Label: value` lines are **supplied figures** (`Total spend: $248,500`). They are shown verbatim, marked
  *Supplied figure*, and never recomputed or filtered.
* `Use 5 fictional supplier records` fixes the sample size. When supplied totals describe a larger
  population (24 suppliers vs 5 records), the table says so.
* `dark` / `white or light surfaces`, `compact` / `comfortable`, `sans-serif` set theme, density, type.
* `filtering`, `search`, `sorting`, `pagination`, `CSV export`, `date filtering`, `validate` switch on
  those interactions.

The model then decides navigation, views, widget selection, chart types and bindings, table features,
form field types and validation, the accent colour, copy, and the fictional sample records. Every model
binding is constrained by a JSON schema built from the real field keys, then validated again.

### Example: procurement (the NEXORA regression brief)

```text
Page type: application
Brand: NEXORA
Product: Enterprise procurement intelligence dashboard.
Create exactly three sections:
1. Procurement metrics showing total spend, active suppliers, open orders and high-risk suppliers.
2. Supplier records table with supplier, category, spend, status and risk. Enable filtering and sorting.
3. Purchase request form with supplier, item, quantity, priority and notes. Validate required fields.
Fictional example metrics:
Total spend: $248,500
Active suppliers: 24
Use 5 fictional supplier records with varied statuses.
```

More complete examples: `examples/briefs/BRIEF_app_quantix.md` (financial analytics, derived revenue /
expense KPIs, date filtering, CSV) and `examples/briefs/BRIEF_app_sentinel.md` (dark AI-operations console,
two tables, time-series charts, configuration form with numeric ranges).

Tips: name the fields you need; say which figures are supplied; ask for charts by what they compare
("monthly revenue over time", "spend by category"); do not ask for login, notifications or profile pages
— the engine does not build fake functionality.

## What the foundation does (Claude-authored, reusable)

| Area | Behaviour |
|---|---|
| Shell | sidebar with active state, collapsible on desktop, modal drawer below 900 px; header with breadcrumbs, title and contextual actions (dialog forms); skip link; focus moves to the page title on navigation |
| Routing | hash routes `#/<view-id>`: back/forward, deep links, unknown routes fall back to the first view; works with static hosting and the build-time prerender |
| KPIs | supplied (verbatim) or derived (count / sum / avg / max, optional `where` filter) from shared data; semantic status with text, not colour alone; sparkline when the dataset has dates |
| Charts | native SVG line / bar / donut (no chart dependency); every mark focusable with a label; hover/focus tooltip; legend for donuts; "Show data" table; width measured, so text never scales |
| Tables | typed sorting (numbers, currency, dates), search, pagination, selection, CSV export (formula-injection safe), details drawer, empty state, horizontal overflow contained |
| Forms | text / email / number (min, max) / date / select / textarea; required + range validation with linked messages; focus on the first error; options bound to shared datasets; honest submission status |
| Filters | view-level category / status selects and date range; they update every table, chart and derived KPI of the view together; supplied figures are never filtered |
| Themes | light and dark (toggle remembered per browser), compact and comfortable density; all text tokens checked for WCAG AA by `test_app.py` |

## Data: fixture mode and the adapter contract

Every dataset in a generated spec is **fictional sample data** (`"sample": true`), labelled *Example data*
in the header, on every table and chart. Nothing is sent or saved: forms say so after validation.

To connect an authorized backend later, edit one file, `frontend/src/foundation/app/adapter.ts`:

```ts
export const adapter: DataAdapter = {
  mode: 'live',
  async load(ds) { const r = await fetch(`/api/${ds.id}`); if (!r.ok) throw new Error(r.statusText); return r.json() },
  async submit(formId, values) {
    const r = await fetch(`/api/forms/${formId}`, { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(values) })
    return { ok: r.ok, simulated: false, message: r.ok ? 'Saved.' : `Not saved (HTTP ${r.status}).` }
  },
}
```

`load` must return records with the dataset's field keys (numbers as numbers, dates as `YYYY-MM-DD`). In
live mode the widgets show loading and error states (with Retry); labels switch to *Live data*.

## Extending the registry

* **A widget option** (e.g. a new chart type): add it to `spec.ts`, render it in `charts.tsx` /
  `widgets.tsx`, add the enum value in `compose_app.py` (`CHARTS`, `FORM_TYPES` …) and a check in
  `validate_app_spec`, then a test in `agent/tests/test_app.py` and a functional check in `tests/app.mjs`.
* **A domain pattern** for retrieval: add an entry with `"kind": "app"` or `"widget"` to
  `knowledge/design_registry.json`. Application entries are retrieved only for application briefs
  (marketing retrieval uses its own sub-corpus and is unaffected).
* **An icon**: add a path to `icons.tsx` and the name to `ICONS` in `compose_app.py`.

## Verification

* `npm run verify` (via `forge.ps1 verify` / every generate) runs the 9 existing browser gates and, for an
  application, the required `app_functional` gate (`tests/app.mjs`): navigation, back/forward, deep link,
  collapse, mobile drawer, KPI values, cross-widget and date filters, typed sorting, search, pagination,
  selection, CSV, details drawer, form validation and ranges, dialog keyboard behaviour, honest
  submission, shared-data options, theme toggle (+ axe in dark), axe on every view, responsive charts
  at 375 / 768 / 1440, no 3D/WebGL requests, no runtime errors. A check the spec does not use is
  reported `n/a`, never as a pass.
* Foundation proof independent of model output: `FIXTURE=1 node tests/app.mjs` against `?fixture=app`
  (a Claude-authored test fixture; not a demo).

## Limits (honest)

* Charts are single-series (one measure per chart); a second measure is a second chart.
* Filters live per view and are not stored in the URL.
* Derived KPIs support one equality filter (`where`), not arbitrary expressions.
* The 4B Lite model chooses reasonable but not always ideal layouts; refine one widget at a time.
* Automated gates do not replace a human visual review.
