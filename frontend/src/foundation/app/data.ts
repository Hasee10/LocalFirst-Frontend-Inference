// AUTHORED BY CLAUDE (Opus 5.5). Shared data layer for ApplicationSpec widgets: typed value handling,
// formatting, cross-widget filtering, aggregation, derived KPIs, CSV export and the adapter contract.
// Pure functions (no React) so they are deterministic, testable and identical on server and client.
import type { Agg, ApplicationSpec, CellValue, Dataset, FieldDef, KpiItem, Tone } from './spec'

// ------------------------------------------------------------------ typed values
export const isNumeric = (f?: FieldDef) => !!f && ['number', 'currency', 'percent', 'duration'].includes(f.type)

export function toNumber(v: CellValue | undefined): number | null {
  if (typeof v === 'number') return Number.isFinite(v) ? v : null
  if (v == null) return null
  const n = parseFloat(String(v).replace(/[^0-9.-]/g, ''))
  return Number.isNaN(n) ? null : n
}

export function toTime(v: CellValue | undefined): number | null {
  if (v == null || v === '') return null
  const t = Date.parse(String(v))
  return Number.isNaN(t) ? null : t
}

/** Comparator that sorts by the field's real type (numbers/currency numerically, dates chronologically). */
export function compareBy(f: FieldDef | undefined) {
  return (a: CellValue | undefined, b: CellValue | undefined): number => {
    if (f && isNumeric(f)) return (toNumber(a) ?? -Infinity) - (toNumber(b) ?? -Infinity)
    if (f?.type === 'date') return (toTime(a) ?? -Infinity) - (toTime(b) ?? -Infinity)
    return String(a ?? '').localeCompare(String(b ?? ''), undefined, { numeric: true, sensitivity: 'base' })
  }
}

// ------------------------------------------------------------------ formatting (tabular, locale-stable)
const LOCALE = 'en-US'
export function formatValue(v: CellValue | undefined, f?: Pick<FieldDef, 'type' | 'unit'>): string {
  if (v == null || v === '') return '—'
  if (!f) return String(v)
  const n = toNumber(v)
  switch (f.type) {
    case 'currency':
      return n == null ? String(v) : new Intl.NumberFormat(LOCALE, { style: 'currency', currency: f.unit || 'USD',
        minimumFractionDigits: Number.isInteger(n) || Math.abs(n) >= 1000 ? 0 : 2,
        maximumFractionDigits: Number.isInteger(n) || Math.abs(n) >= 1000 ? 0 : 2 }).format(n)
    case 'percent':
      return n == null ? String(v) : `${new Intl.NumberFormat(LOCALE, { maximumFractionDigits: 1 }).format(n)}%`
    case 'duration':
      return n == null ? String(v) : `${new Intl.NumberFormat(LOCALE, { maximumFractionDigits: 1 }).format(n)} ${f.unit || 'ms'}`
    case 'number':
      return n == null ? String(v) : new Intl.NumberFormat(LOCALE, { maximumFractionDigits: 2 }).format(n) + (f.unit ? ` ${f.unit}` : '')
    case 'date': {
      const t = toTime(v)
      return t == null ? String(v) : new Date(t).toLocaleDateString(LOCALE, { year: 'numeric', month: 'short', day: 'numeric', timeZone: 'UTC' })
    }
    default:
      return String(v)
  }
}

export function formatCompact(n: number, f?: Pick<FieldDef, 'type' | 'unit'>): string {
  const c = new Intl.NumberFormat(LOCALE, { notation: 'compact', maximumFractionDigits: 1 }).format(n)
  if (f?.type === 'currency') return (f.unit === 'EUR' ? '€' : f.unit === 'GBP' ? '£' : '$') + c
  if (f?.type === 'percent') return `${c}%`
  if (f?.type === 'duration') return `${c} ${f.unit || 'ms'}`
  return c
}

export function formatKpi(k: KpiItem, value: number | null): string {
  if (k.source === 'supplied' && k.display) return k.display         // the brief's figure, verbatim
  if (value == null) return '—'
  switch (k.format) {
    case 'currency': return formatValue(value, { type: 'currency', unit: k.unit })
    case 'percent': return formatValue(value, { type: 'percent' })
    case 'duration-ms': return formatValue(value, { type: 'duration', unit: 'ms' })
    case 'duration-s': return formatValue(value, { type: 'duration', unit: 's' })
    default: return new Intl.NumberFormat(LOCALE, { maximumFractionDigits: 1 }).format(value) + (k.unit ? ` ${k.unit}` : '')
  }
}

// ------------------------------------------------------------------ semantic status tones
export function toneOf(value: CellValue | undefined): Tone {
  const v = String(value ?? '').toLowerCase()
  if (/\b(high|critical|fail\w*|error|late|overdue|blocked|denied|down|degraded|suspended|rejected|breach)\b/.test(v)) return 'bad'
  if (/\b(medium|moderate|pending|review|warn\w*|at risk|delayed|paused|draft|hold|queued|training|staging)\b/.test(v)) return 'warn'
  if (/\b(low|ok|done|deliver\w*|active|complete\w*|paid|ready|approved|on time|healthy|live|running|online|resolved|deployed|serving)\b/.test(v)) return 'good'
  return 'neutral'
}

// ------------------------------------------------------------------ cross-widget filtering
export interface FilterState { values: Record<string, string>; from?: string; to?: string }
export const emptyFilters = (): FilterState => ({ values: {} })

export function applyFilters(ds: Dataset, st: FilterState | undefined, dateField?: string): Dataset['records'] {
  if (!st) return ds.records
  const from = st.from ? Date.parse(st.from) : null
  const to = st.to ? Date.parse(st.to) + 86_399_999 : null       // inclusive end day
  return ds.records.filter((r) => {
    for (const [k, v] of Object.entries(st.values)) if (v && String(r[k]) !== v) return false
    if (dateField && (from != null || to != null)) {
      const t = toTime(r[dateField])
      if (t == null) return false
      if (from != null && t < from) return false
      if (to != null && t > to) return false
    }
    return true
  })
}

export function distinct(ds: Dataset | undefined, field: string): string[] {
  if (!ds) return []
  return [...new Set(ds.records.map((r) => String(r[field] ?? '')).filter(Boolean))].sort((a, b) => a.localeCompare(b))
}

// ------------------------------------------------------------------ aggregation
export interface Point { key: string; label: string; value: number; parts?: Record<string, number> }

// Time buckets follow the data's real span (SENTINEL 2026-12-15: 8 measurements inside one month collapsed
// into a single monthly point): <= ~6 weeks -> day, <= ~6 months -> week ... but month when that already
// gives >= 3 points. All in UTC so server prerender and client agree.
export type Bucket = 'day' | 'week' | 'month'
const DAY = 86_400_000
export function timeBucket(records: Dataset['records'], field: string): Bucket {
  const ts = records.map((r) => toTime(r[field])).filter((t): t is number => t != null)
  if (ts.length < 2) return 'month'
  const months = new Set(ts.map((t) => new Date(t).toISOString().slice(0, 7))).size
  if (months >= 3) return 'month'
  const span = (Math.max(...ts) - Math.min(...ts)) / DAY
  return span <= 45 ? 'day' : 'week'
}
const bucketKey = (t: number, b: Bucket) => {
  if (b === 'month') return new Date(t).toISOString().slice(0, 7)
  if (b === 'week') { const d = new Date(t); const dow = (d.getUTCDay() + 6) % 7; return new Date(t - dow * DAY).toISOString().slice(0, 10) }
  return new Date(t).toISOString().slice(0, 10)
}
const bucketLabel = (k: string, b: Bucket) => b === 'month'
  ? new Date(`${k}-01T00:00:00Z`).toLocaleDateString(LOCALE, { month: 'short', year: '2-digit', timeZone: 'UTC' })
  : (b === 'week' ? 'Wk ' : '') + new Date(`${k}T00:00:00Z`).toLocaleDateString(LOCALE, { month: 'short', day: 'numeric', timeZone: 'UTC' })

export function aggregate(records: Dataset['records'], ds: Dataset, x: string, y: string | undefined, agg: Agg,
  bucket?: Bucket): Point[] {
  const xf = ds.fields.find((f) => f.key === x)
  const b = bucket || (xf?.type === 'date' ? timeBucket(records, x) : 'month')
  const groups = new Map<string, number[]>()
  for (const r of records) {
    let key: string
    if (xf?.type === 'date') {
      const t = toTime(r[x]); if (t == null) continue; key = bucketKey(t, b)
    } else key = String(r[x] ?? '—')
    const arr = groups.get(key) || []
    arr.push(agg === 'count' || !y ? 1 : (toNumber(r[y]) ?? 0))
    groups.set(key, arr)
  }
  const pts = [...groups.entries()].map(([key, vals]) => ({
    key, label: xf?.type === 'date' ? bucketLabel(key, b) : key,
    value: agg === 'avg' ? vals.reduce((a, b) => a + b, 0) / vals.length : vals.reduce((a, b) => a + b, 0),
  }))
  return xf?.type === 'date' ? pts.sort((a, b) => a.key.localeCompare(b.key)) : pts.sort((a, b) => b.value - a.value)
}

/** Aggregate split by a series field: every point carries per-series values in `parts` (missing = 0).
 *  Returns the points and the series names in a fixed order, so colours follow the entity. */
export function aggregateSeries(records: Dataset['records'], ds: Dataset, x: string, y: string | undefined, agg: Agg,
  series: string): { points: Point[]; names: string[] } {
  const names = [...new Set(records.map((r) => String(r[series] ?? '—')))]
  const xf = ds.fields.find((f) => f.key === x)
  const b = xf?.type === 'date' ? timeBucket(records, x) : undefined
  const per = names.map((n) => aggregate(records.filter((r) => String(r[series] ?? '—') === n), ds, x, y, agg, b))
  // fixed, data-independent order (alphabetical) so a series keeps its colour in every chart and filter state
  const order = names.map((_, i) => i).sort((a, b) => names[a].localeCompare(names[b]))
  const base = aggregate(records, ds, x, y, agg, b)
  const points = base.map((p) => ({ ...p, parts: Object.fromEntries(order.map((i) => [names[i], per[i].find((q) => q.key === p.key)?.value ?? 0])) }))
  return { points, names: order.map((i) => names[i]) }
}

export function deriveKpi(k: KpiItem, spec: ApplicationSpec, filtered: (dsId: string) => Dataset['records']): number | null {
  if (k.source === 'supplied') return k.value ?? null
  if (!k.derive) return null
  const ds = spec.datasets.find((d) => d.id === k.derive!.dataset)
  if (!ds) return null
  const w = k.derive.where
  const rows = filtered(ds.id).filter((r) => !w || String(r[w.field]) === w.equals)
  if (k.derive.op === 'count') return rows.length
  const nums = rows.map((r) => toNumber(r[k.derive!.field || ''])).filter((n): n is number => n != null)
  if (!nums.length) return null
  switch (k.derive.op) {
    case 'sum': return nums.reduce((a, b) => a + b, 0)
    case 'avg': return nums.reduce((a, b) => a + b, 0) / nums.length
    case 'min': return Math.min(...nums)
    case 'max': return Math.max(...nums)
  }
  return null
}

// ------------------------------------------------------------------ CSV (RFC 4180 quoting; formula-injection safe)
export function toCsv(fields: FieldDef[], rows: Dataset['records']): string {
  const q = (v: CellValue | undefined) => {
    let s = String(v ?? '')
    if (/^[=+\-@\t\r]/.test(s)) s = `'${s}`            // neutralise spreadsheet formulas
    return /[",\r\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s
  }
  return [fields.map((f) => q(f.label)).join(','), ...rows.map((r) => fields.map((f) => q(r[f.key])).join(','))].join('\r\n')
}

// ------------------------------------------------------------------ adapter contract (future backend)
/** The contract an engineer implements to connect an AUTHORIZED backend later. The default fixture
 *  adapter serves the spec's bundled example data and never sends anything anywhere. */
export interface SubmitResult { ok: boolean; simulated: boolean; message: string }
export interface DataAdapter {
  readonly mode: 'fixture' | 'live'
  load(dataset: Dataset): Promise<Dataset['records']>
  submit(formId: string, values: Record<string, string>): Promise<SubmitResult>
}

export const fixtureAdapter: DataAdapter = {
  mode: 'fixture',
  async load(dataset) { return dataset.records },
  async submit() {
    return { ok: true, simulated: true,
      message: 'Validated locally. Example-data mode: no backend is connected, so nothing was sent or saved.' }
  },
}
