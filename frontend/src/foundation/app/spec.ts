// =============================================================================================
// LocalForge V5 ApplicationSpec — AUTHORED BY CLAUDE (Opus 5.5), NOT the local model.
// An additive spec for dashboards / analytical apps / admin portals, rendered by src/foundation/app.
// Marketing sites keep using PageSpec (src/foundation/page.ts); existing projects are never migrated.
//
// The local model fills this through schema-constrained calls (agent/localforge/compose_app.py); the
// Python validator enforces the brief's explicit requirements (supplied figures verbatim, required
// columns / form fields / record counts) before anything is written. All behaviour (filtering, sorting,
// aggregation, validation, routing) lives in this Claude-authored foundation, never in generated code.
// =============================================================================================

export type FieldType = 'text' | 'number' | 'currency' | 'percent' | 'date' | 'status' | 'category' | 'duration'
export type CellValue = string | number

export interface FieldDef {
  key: string
  label: string
  type: FieldType
  unit?: string            // currency code (USD) for currency, 'ms' / 's' for duration, free text for number
}

/** One shared, typed dataset. Every widget that shows the same data binds to the same dataset id, so
 *  tables, charts, derived KPIs and form options stay consistent. */
export interface Dataset {
  id: string
  label: string
  entity: string           // singular noun for one record, e.g. "supplier"
  fields: FieldDef[]
  records: Record<string, CellValue>[]
  sample: boolean          // true => records are a fictional SAMPLE, rendered with an explicit label
  note?: string            // e.g. "5 sample records (the supplied totals describe all 24 suppliers)"
}

export type KpiFormat = 'currency' | 'number' | 'percent' | 'duration-ms' | 'duration-s' | 'raw'
export type Tone = 'good' | 'warn' | 'bad' | 'neutral'

export interface KpiItem {
  id: string
  label: string
  /** supplied = a figure stated in the brief (rendered VERBATIM, never recomputed or filtered);
   *  derived  = computed by the foundation from a dataset (responds to the view's filters). */
  source: 'supplied' | 'derived'
  display?: string         // supplied: exactly as written in the brief
  value?: number
  format: KpiFormat
  unit?: string
  /** where: only records whose `field` equals `equals` (e.g. type = Revenue). */
  derive?: { dataset: string; op: 'count' | 'sum' | 'avg' | 'min' | 'max'; field?: string; where?: { field: string; equals: string } }
  tone?: Tone
  compare?: { display: string; label: string }   // only when an engineer/brief supplies one
}

export type ChartKind = 'line' | 'bar' | 'donut'
export type Agg = 'sum' | 'count' | 'avg'

export interface KpiWidget { kind: 'kpis'; id: string; title?: string; items: KpiItem[] }
export interface ChartWidget {
  kind: 'chart'; id: string; title: string; description?: string
  chart: ChartKind
  dataset: string
  x: string                // a category / status / date field (dates group by month)
  y?: string               // a numeric field; omitted when agg = count
  agg: Agg
  /** optional: split into one series per value of this category/status field (2-4 values), e.g. type -> Income / Expense */
  series?: string
}
export interface TableWidget {
  kind: 'table'; id: string; title: string; description?: string
  dataset: string
  columns: string[]
  search: boolean
  pageSize: number         // 0 = no pagination
  selectable: boolean
  exportCsv: boolean
  detail: boolean          // row "View" button opens a details drawer
}
export interface FormFieldDef {
  name: string
  label: string
  type: 'text' | 'email' | 'number' | 'date' | 'select' | 'textarea'
  required: boolean
  min?: number
  max?: number
  step?: number
  options?: string[]
  optionsFrom?: { dataset: string; field: string }   // options = distinct values of a shared dataset field
  placeholder?: string
}
export interface FormWidget {
  kind: 'form'; id: string; title: string; description?: string
  fields: FormFieldDef[]
  submitLabel: string
  presentation: 'inline' | 'dialog'   // dialog => opened from the view header's action button
}
export type Widget = KpiWidget | ChartWidget | TableWidget | FormWidget

export type IconName = 'grid' | 'table' | 'chart' | 'form' | 'list' | 'cpu' | 'users' | 'wallet' | 'settings'
  | 'box' | 'activity' | 'file'

export interface ViewFilters {
  dataset: string
  fields: string[]         // category / status fields rendered as select filters (cross-widget)
  dateField?: string       // date field for a from/to range filter (cross-widget)
}

export interface AppView {
  id: string
  label: string            // sidebar label
  title: string            // page title
  description?: string
  icon: IconName
  filters?: ViewFilters
  widgets: Widget[]
}

export interface AppTheme {
  mode: 'light' | 'dark'
  density: 'compact' | 'comfortable'
  /** Accent per mode, contrast-checked by the Python validator (AA for text and for button labels). */
  accent: { light: string; dark: string }
  accentInk: { light: string; dark: string }
}

export interface ApplicationSpec {
  kind: 'application'
  brand: string
  product?: string
  theme: AppTheme
  /** 'fixture' = bundled example data; no backend is connected and nothing is persisted. */
  dataMode: 'fixture'
  datasets: Dataset[]
  views: AppView[]
}

export function isApplicationSpec(s: unknown): s is ApplicationSpec {
  return !!s && typeof s === 'object' && (s as { kind?: string }).kind === 'application'
}
