// AUTHORED BY CLAUDE (Opus 5.5). Application widgets: KPI grid, chart card, data grid, form, dialog.
// All behaviour is real (filtering, typed sorting, pagination, selection, CSV, validation); the data is
// the spec's EXAMPLE data unless an engineer connects an adapter (src/foundation/app/adapter.ts).
import { useEffect, useId, useMemo, useRef, useState } from 'react'
import type { FormEvent, ReactNode } from 'react'
import type { ApplicationSpec, ChartWidget, Dataset, FormFieldDef, FormWidget, KpiWidget, TableWidget, CellValue } from './spec'
import { aggregate, aggregateSeries, compareBy, timeBucket, deriveKpi, distinct, formatKpi, formatValue, toCsv, toneOf, type DataAdapter } from './data'
import { Chart, Sparkline } from './charts'
import { Icon } from './icons'

export type Rows = Dataset['records']
export type LoadState = 'loading' | 'ready' | 'error'

// ------------------------------------------------------------------ shared bits
export function StatusBadge({ value }: { value: CellValue | undefined }) {
  const tone = toneOf(value)
  return <span className={`lfa-badge lfa-badge--${tone}`}><span className="lfa-badge__dot" aria-hidden="true" />{String(value ?? '—')}</span>
}

export function Card({ title, description, actions, children, span }: {
  title?: string; description?: string; actions?: ReactNode; children: ReactNode; span?: 'full' | 'half' }) {
  const id = useId()
  return (
    <section className={`lfa-card lfa-span-${span || 'full'}`} aria-labelledby={title ? id : undefined}>
      {(title || actions) && (
        <header className="lfa-card__head">
          <div>
            {title && <h2 id={id} className="lfa-h2">{title}</h2>}
            {description && <p className="lfa-muted lfa-card__desc">{description}</p>}
          </div>
          {actions && <div className="lfa-card__actions">{actions}</div>}
        </header>
      )}
      {children}
    </section>
  )
}

export function StateMessage({ state, empty, onRetry }: { state: LoadState; empty?: boolean; onRetry?: () => void }) {
  if (state === 'loading') return <div className="lfa-skeleton" role="status" aria-label="Loading data"><span /><span /><span /></div>
  if (state === 'error') return (
    <div className="lfa-alert lfa-alert--bad" role="alert">Data could not be loaded.
      {onRetry && <button type="button" className="lfa-btn lfa-btn--ghost lfa-focus" onClick={onRetry}>Retry</button>}</div>)
  if (empty) return <p className="lfa-empty" role="status">No records match the current filters.</p>
  return null
}

// ------------------------------------------------------------------ dialog / drawer (native <dialog>)
export function Dialog({ open, onClose, title, variant = 'modal', children }: {
  open: boolean; onClose: () => void; title: string; variant?: 'modal' | 'drawer' | 'nav'; children: ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null)
  const opener = useRef<Element | null>(null)
  const titleId = useId()
  useEffect(() => {
    const d = ref.current
    if (!d) return
    if (open && !d.open) {
      opener.current = document.activeElement
      if (typeof d.showModal === 'function') d.showModal(); else d.setAttribute('open', '')
    } else if (!open && d.open) {
      d.close()
    }
    if (!open && opener.current instanceof HTMLElement) { opener.current.focus(); opener.current = null }
  }, [open])
  return (
    <dialog ref={ref} className={`lfa-dialog lfa-dialog--${variant}`} aria-labelledby={titleId}
      onCancel={(e) => { e.preventDefault(); onClose() }}
      onKeyDown={(e) => {
        // Keep Tab / Shift+Tab inside the modal (native <dialog> lets focus reach the browser chrome).
        if (e.key !== 'Tab' || !ref.current) return
        const f = [...ref.current.querySelectorAll<HTMLElement>('a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])')]
          .filter((el) => el.offsetParent !== null)
        if (!f.length) return
        const first = f[0], last = f[f.length - 1]
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus() }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus() }
      }}
      onClick={(e) => { if (e.target === ref.current) onClose() }}>
      {open && (
        <div className="lfa-dialog__body">
          <header className="lfa-dialog__head">
            <h2 id={titleId} className="lfa-h2">{title}</h2>
            <button type="button" className="lfa-icon-btn lfa-focus" onClick={onClose} aria-label="Close dialog">
              <Icon name="close" /></button>
          </header>
          {children}
        </div>
      )}
    </dialog>
  )
}

// ------------------------------------------------------------------ KPIs
export function KpiGrid({ w, spec, rowsOf }: { w: KpiWidget; spec: ApplicationSpec; rowsOf: (ds: string) => Rows }) {
  const supplied = w.items.some((k) => k.source === 'supplied')
  return (
    <Card title={w.title} description={supplied ? 'Supplied figures are shown exactly as provided and are not affected by filters.' : undefined}>
      <ul className="lfa-kpis">
        {w.items.map((k) => {
          const v = deriveKpi(k, spec, rowsOf)
          const ds = k.derive ? spec.datasets.find((d) => d.id === k.derive!.dataset) : undefined
          const dateF = ds?.fields.find((f) => f.type === 'date')
          let trend: number[] = []
          if (ds && dateF && k.derive) {
            const wh = k.derive.where
            trend = aggregate(rowsOf(ds.id).filter((r) => !wh || String(r[wh.field]) === wh.equals), ds, dateF.key, k.derive.field, k.derive.op === 'count' ? 'count' : k.derive.op === 'avg' ? 'avg' : 'sum').map((p) => p.value)
          }
          const tone = k.tone && k.tone !== 'neutral' ? k.tone : null
          return (
            <li key={k.id} className="lfa-kpi">
              <p className="lfa-kpi__label">{k.label}</p>
              <p className="lfa-kpi__value">{formatKpi(k, v)}</p>
              <div className="lfa-kpi__meta">
                {tone && <span className={`lfa-badge lfa-badge--${tone}`}><span className="lfa-badge__dot" aria-hidden="true" />
                  {tone === 'bad' ? 'Needs attention' : tone === 'warn' ? 'Watch' : 'On track'}</span>}
                <span className="lfa-kpi__src">{k.source === 'supplied' ? 'Supplied figure' : (() => {
                  const wh = k.derive!.where
                  const n = rowsOf(k.derive!.dataset).filter((r) => !wh || String(r[wh.field]) === wh.equals).length
                  return `Derived from ${n} example record${n === 1 ? '' : 's'}${wh ? ` (${wh.equals})` : ''}`
                })()}</span>
                {k.compare && <span className="lfa-kpi__src">{k.compare.label}: {k.compare.display}</span>}
              </div>
              {trend.length > 1 && <Sparkline values={trend} />}
            </li>
          )
        })}
      </ul>
    </Card>
  )
}

// ------------------------------------------------------------------ chart card
export function ChartCard({ w, spec, rows, state, full }: { w: ChartWidget; spec: ApplicationSpec; rows: Rows; state: LoadState; full?: boolean }) {
  const ds = spec.datasets.find((d) => d.id === w.dataset)!
  const yf = w.y ? ds.fields.find((f) => f.key === w.y) : undefined
  const xf = ds.fields.find((f) => f.key === w.x)
  const sf = w.series && w.chart !== 'donut' ? ds.fields.find((f) => f.key === w.series) : undefined
  const { points, names } = useMemo(() => (sf ? aggregateSeries(rows, ds, w.x, w.y, w.agg, sf.key)
    : { points: aggregate(rows, ds, w.x, w.y, w.agg), names: undefined as string[] | undefined }), [rows, ds, w.x, w.y, w.agg, sf])
  const measure = w.agg === 'count' || !yf ? `${ds.label} (count)` : `${yf.label} (${w.agg === 'avg' ? 'average' : 'total'})`
  const splitBy = w.series && w.chart !== 'donut' ? ds.fields.find((f) => f.key === w.series)?.label.toLowerCase() : undefined
  return (
    <Card title={w.title} description={w.description || `${measure} by ${xf?.label.toLowerCase() || w.x}${xf?.type === 'date' ? ` (${timeBucket(rows, w.x)})` : ''}${splitBy ? `, split by ${splitBy}` : ''}`} span={full ? 'full' : 'half'}
      actions={<span className="lfa-tag">Example data</span>}>
      {state !== 'ready' ? <StateMessage state={state} /> :
        <Chart kind={w.chart} points={points} valueField={w.agg === 'count' ? undefined : yf} title={w.title} measureLabel={measure}
          series={names && names.length > 1 ? names : undefined} />}
    </Card>
  )
}

// ------------------------------------------------------------------ data grid
function download(name: string, text: string) {
  const url = URL.createObjectURL(new Blob(['﻿' + text], { type: 'text/csv;charset=utf-8' }))
  const a = document.createElement('a'); a.href = url; a.download = name
  document.body.appendChild(a); a.click(); a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

export function DataGrid({ w, ds, rows, state }: { w: TableWidget; ds: Dataset; rows: Rows; state: LoadState }) {
  const cols = w.columns.map((k) => ds.fields.find((f) => f.key === k)).filter(Boolean) as Dataset['fields']
  const [q, setQ] = useState('')
  const [sort, setSort] = useState<{ key: string; dir: 1 | -1 } | null>(null)
  const [page, setPage] = useState(0)
  const [sel, setSel] = useState<Set<number>>(new Set())
  const [detail, setDetail] = useState<Rows[number] | null>(null)
  const sid = useId()
  // stable identity of a record = its index in the dataset (filters never reorder the source)
  const indexed = useMemo(() => rows.map((r) => ({ r, i: ds.records.indexOf(r) })), [rows, ds.records])
  const shown = useMemo(() => {
    const n = q.trim().toLowerCase()
    let out = n ? indexed.filter(({ r }) => cols.some((c) => formatValue(r[c.key], c).toLowerCase().includes(n) || String(r[c.key] ?? '').toLowerCase().includes(n))) : indexed
    if (sort) {
      const f = ds.fields.find((x) => x.key === sort.key)
      const cmp = compareBy(f)
      out = [...out].sort((a, b) => cmp(a.r[sort.key], b.r[sort.key]) * sort.dir)
    }
    return out
  }, [indexed, q, sort, cols, ds.fields])
  const size = w.pageSize > 0 ? w.pageSize : shown.length || 1
  const pages = Math.max(1, Math.ceil(shown.length / size))
  const pg = Math.min(page, pages - 1)
  const slice = shown.slice(pg * size, pg * size + size)
  useEffect(() => { setPage(0) }, [q, rows])
  const toggleSort = (k: string) => setSort((s) => (s && s.key === k ? { key: k, dir: s.dir === 1 ? -1 : 1 } : { key: k, dir: 1 }))
  const allOnPage = slice.length > 0 && slice.every(({ i }) => sel.has(i))
  const flip = (i: number) => setSel((s) => { const n = new Set(s); n.has(i) ? n.delete(i) : n.add(i); return n })
  const flipPage = () => setSel((s) => { const n = new Set(s); slice.forEach(({ i }) => (allOnPage ? n.delete(i) : n.add(i))); return n })
  const exportRows = () => {
    const chosen = sel.size ? shown.filter(({ i }) => sel.has(i)) : shown
    download(`${ds.id}.csv`, toCsv(cols, chosen.map(({ r }) => r)))
  }
  return (
    <Card title={w.title} description={w.description || ds.note}
      actions={<>
        <span className="lfa-tag">{ds.sample ? 'Example data' : 'Live data'}</span>
        {w.exportCsv && <button type="button" className="lfa-btn lfa-btn--ghost lfa-focus" onClick={exportRows}>
          <Icon name="download" size={16} /> Export CSV{sel.size ? ` (${sel.size})` : ''}</button>}
      </>}>
      <div className="lfa-toolbar">
        {w.search && (
          <div className="lfa-field lfa-field--inline">
            <label htmlFor={sid}>Search</label>
            <input id={sid} type="search" className="lfa-input lfa-focus" value={q} onChange={(e) => setQ(e.target.value)}
              placeholder={`Search ${ds.label.toLowerCase()}`} />
          </div>
        )}
        <p className="lfa-muted lfa-count" role="status" aria-live="polite">
          {shown.length} of {ds.records.length} {ds.entity || 'record'}{ds.records.length === 1 ? '' : 's'}{sel.size ? ` · ${sel.size} selected` : ''}
        </p>
      </div>
      {state !== 'ready' ? <StateMessage state={state} /> : (
        <div className="lfa-table-wrap" role="region" aria-label={`${w.title} table`} tabIndex={0}>
          <table className="lfa-table">
            <caption className="lfa-sr">{w.title}{ds.sample ? ' (example data)' : ''}</caption>
            <thead><tr>
              {w.selectable && <th scope="col" className="lfa-col-check">
                <input type="checkbox" className="lfa-focus" checked={allOnPage} onChange={flipPage} aria-label="Select all rows on this page" /></th>}
              {cols.map((c) => {
                const num = ['number', 'currency', 'percent', 'duration'].includes(c.type)
                return (
                  <th key={c.key} scope="col" className={num ? 'lfa-num' : undefined}
                    aria-sort={sort?.key === c.key ? (sort.dir === 1 ? 'ascending' : 'descending') : 'none'}>
                    <button type="button" className="lfa-th-btn lfa-focus" onClick={() => toggleSort(c.key)}>
                      {c.label}<span aria-hidden="true" className="lfa-sort">{sort?.key === c.key ? (sort.dir === 1 ? '▲' : '▼') : '↕'}</span>
                    </button>
                  </th>
                )
              })}
              {w.detail && <th scope="col"><span className="lfa-sr">Actions</span></th>}
            </tr></thead>
            <tbody>
              {slice.map(({ r, i }) => (
                <tr key={i} aria-selected={w.selectable ? sel.has(i) : undefined}>
                  {w.selectable && <td className="lfa-col-check">
                    <input type="checkbox" className="lfa-focus" checked={sel.has(i)} onChange={() => flip(i)}
                      aria-label={`Select ${String(r[cols[0]?.key] ?? `row ${i + 1}`)}`} /></td>}
                  {cols.map((c, ci) => {
                    const num = ['number', 'currency', 'percent', 'duration'].includes(c.type)
                    const v = c.type === 'status' ? <StatusBadge value={r[c.key]} /> : formatValue(r[c.key], c)
                    return ci === 0 ? <th key={c.key} scope="row" className="lfa-cell-key">{v}</th>
                      : <td key={c.key} className={num ? 'lfa-num' : undefined}>{v}</td>
                  })}
                  {w.detail && <td><button type="button" className="lfa-link lfa-focus" onClick={() => setDetail(r)}
                    aria-label={`View ${String(r[cols[0]?.key] ?? 'record')}`}>View</button></td>}
                </tr>
              ))}
              {shown.length === 0 && (
                <tr><td colSpan={cols.length + (w.selectable ? 1 : 0) + (w.detail ? 1 : 0)} className="lfa-empty-cell">
                  No {ds.label.toLowerCase()} match{q ? ` “${q}”` : ' the current filters'}.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      )}
      {w.pageSize > 0 && pages > 1 && (
        <nav className="lfa-pager" aria-label={`${w.title} pagination`}>
          <button type="button" className="lfa-btn lfa-btn--ghost lfa-focus" disabled={pg === 0} onClick={() => setPage(pg - 1)}>Previous</button>
          <span className="lfa-muted">Page {pg + 1} of {pages}</span>
          <button type="button" className="lfa-btn lfa-btn--ghost lfa-focus" disabled={pg >= pages - 1} onClick={() => setPage(pg + 1)}>Next</button>
        </nav>
      )}
      <Dialog open={!!detail} onClose={() => setDetail(null)} variant="drawer"
        title={detail ? String(detail[cols[0]?.key] ?? ds.entity) : ds.entity}>
        {detail && (
          <dl className="lfa-dl">
            {ds.fields.map((f) => (
              <div key={f.key}><dt>{f.label}</dt><dd className={f.type === 'currency' || f.type === 'number' ? 'lfa-num' : undefined}>
                {f.type === 'status' ? <StatusBadge value={detail[f.key]} /> : formatValue(detail[f.key], f)}</dd></div>
            ))}
            {ds.sample && <p className="lfa-muted">Example record (fictional).</p>}
          </dl>
        )}
      </Dialog>
    </Card>
  )
}

// ------------------------------------------------------------------ forms
export function optionsFor(f: FormFieldDef, spec: ApplicationSpec): string[] {
  if (f.optionsFrom) return distinct(spec.datasets.find((d) => d.id === f.optionsFrom!.dataset), f.optionsFrom.field)
  return f.options || []
}

export function validateField(f: FormFieldDef, raw: string): string | null {
  const v = raw.trim()
  if (!v) return f.required ? `${f.label} is required.` : null
  if (f.type === 'email' && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v)) return 'Enter a valid email address.'
  if (f.type === 'number') {
    const n = Number(v)
    if (Number.isNaN(n)) return `${f.label} must be a number.`
    if (f.min != null && n < f.min) return `${f.label} must be at least ${f.min}.`
    if (f.max != null && n > f.max) return `${f.label} must be at most ${f.max}.`
  }
  if (f.type === 'date' && Number.isNaN(Date.parse(v))) return 'Enter a valid date.'
  return null
}

export function AppForm({ w, spec, adapter, onDone }: { w: FormWidget; spec: ApplicationSpec; adapter: DataAdapter; onDone?: () => void }) {
  const base = useId()
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [status, setStatus] = useState<{ tone: 'good' | 'bad' | 'info'; msg: string } | null>(null)
  const [busy, setBusy] = useState(false)

  async function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const form = e.currentTarget
    const data = new FormData(form)
    const values: Record<string, string> = {}
    const next: Record<string, string> = {}
    for (const f of w.fields) {
      values[f.name] = String(data.get(f.name) ?? '')
      const err = validateField(f, values[f.name])
      if (err) next[f.name] = err
    }
    setErrors(next)
    const bad = w.fields.find((f) => next[f.name])
    if (bad) {
      setStatus({ tone: 'bad', msg: `${Object.keys(next).length} field${Object.keys(next).length > 1 ? 's need' : ' needs'} attention.` })
      ;(form.elements.namedItem(bad.name) as HTMLElement | null)?.focus()
      return
    }
    setBusy(true)
    try {
      const r = await adapter.submit(w.id, values)
      setStatus({ tone: r.ok ? (r.simulated ? 'info' : 'good') : 'bad', msg: r.message })
      if (r.ok) form.reset()
    } catch (err) {
      setStatus({ tone: 'bad', msg: `Submission failed: ${String((err as Error)?.message || err)}` })
    } finally { setBusy(false) }
  }

  return (
    <form noValidate onSubmit={onSubmit} className="lfa-form" aria-describedby={`${base}-mode`}>
      <p id={`${base}-mode`} className="lfa-note">
        {adapter.mode === 'fixture' ? 'Example-data mode: submissions are validated locally and are not sent or saved.' : 'Submissions are sent to the connected backend.'}
      </p>
      <div className="lfa-form__grid">
        {w.fields.map((f) => {
          const id = `${base}-${f.name}`, err = errors[f.name]
          const describedBy = [err ? `${id}-err` : '', f.min != null || f.max != null ? `${id}-hint` : ''].filter(Boolean).join(' ') || undefined
          const common = { id, name: f.name, required: f.required, 'aria-invalid': err ? true : undefined,
            'aria-describedby': describedBy, className: 'lfa-input lfa-focus', placeholder: f.placeholder }
          const opts = optionsFor(f, spec)
          return (
            <div key={f.name} className={`lfa-field${f.type === 'textarea' ? ' lfa-field--wide' : ''}`}>
              <label htmlFor={id}>{f.label}{f.required ? <span className="lfa-req" aria-hidden="true"> *</span> : <span className="lfa-muted"> (optional)</span>}</label>
              {f.type === 'textarea' ? <textarea rows={3} {...common} />
                : f.type === 'select' ? (
                  <select {...common} defaultValue="">
                    <option value="">Select…</option>
                    {opts.map((o) => <option key={o} value={o}>{o}</option>)}
                  </select>)
                : <input type={f.type} min={f.min} max={f.max} step={f.step ?? (f.type === 'number' ? 'any' : undefined)}
                    inputMode={f.type === 'number' ? 'decimal' : undefined} {...common} />}
              {(f.min != null || f.max != null) && <p id={`${id}-hint`} className="lfa-hint">
                {f.min != null && f.max != null ? `Between ${f.min} and ${f.max}.` : f.min != null ? `At least ${f.min}.` : `At most ${f.max}.`}</p>}
              {err && <p id={`${id}-err`} className="lfa-error"><span aria-hidden="true">! </span>{err}</p>}
            </div>
          )
        })}
      </div>
      <div className="lfa-form__foot">
        <button type="submit" className="lfa-btn lfa-focus" disabled={busy}>{busy ? 'Submitting…' : w.submitLabel}</button>
        {onDone && <button type="button" className="lfa-btn lfa-btn--ghost lfa-focus" onClick={onDone}>Close</button>}
        <p role="status" aria-live="polite" className={`lfa-form__status${status ? ` lfa-alert lfa-alert--${status.tone}` : ''}`}>{status?.msg}</p>
      </div>
    </form>
  )
}
