// AUTHORED BY CLAUDE (Opus 5.5). The application workspace for an ApplicationSpec.
// Sidebar navigation (collapsible on desktop, a modal drawer on mobile), top header with breadcrumbs,
// page title and contextual actions, a cross-widget filter bar, and the view's widgets.
// Routing: hash routes (#/<view-id>) — real browser history (back/forward), deep links, static hosting
// and prerendering with no server config. The prerender shows the first view; the client then follows
// the URL after hydration (no hydration mismatch).
import { useCallback, useEffect, useId, useMemo, useRef, useState } from 'react'
import type { CSSProperties } from 'react'
import type { ApplicationSpec, AppView, Dataset, FormWidget } from './spec'
import { applyFilters, distinct, emptyFilters, formatValue, type FilterState } from './data'
import { adapter as defaultAdapter } from './adapter'
import type { DataAdapter } from './data'
import { Icon } from './icons'
import { AppForm, Card, ChartCard, DataGrid, Dialog, KpiGrid, type LoadState, type Rows } from './widgets'

const routeOf = (hash: string, spec: ApplicationSpec): string | null => {
  const m = /^#\/([A-Za-z0-9_-]+)/.exec(hash)
  return m && spec.views.some((v) => v.id === m[1]) ? m[1] : null
}
const THEME_KEY = (brand: string) => `lfa-theme:${brand}`

export default function ApplicationView({ spec, adapter = defaultAdapter }: { spec: ApplicationSpec; adapter?: DataAdapter }) {
  const [viewId, setViewId] = useState(spec.views[0]?.id)
  const [mode, setMode] = useState(spec.theme.mode)
  const [collapsed, setCollapsed] = useState(false)
  const [drawer, setDrawer] = useState(false)
  const [dialogForm, setDialogForm] = useState<FormWidget | null>(null)
  const [filters, setFilters] = useState<Record<string, FilterState>>({})
  const [records, setRecords] = useState<Record<string, Rows>>(() => Object.fromEntries(spec.datasets.map((d) => [d.id, d.records])))
  const [load, setLoad] = useState<LoadState>(adapter.mode === 'fixture' ? 'ready' : 'loading')
  const titleRef = useRef<HTMLHeadingElement>(null)
  const navigated = useRef(false)

  // ---- routing (hash) ----
  useEffect(() => {
    const sync = () => {
      const r = routeOf(window.location.hash, spec)
      // Known route -> that view; an unknown "#/..." route -> the first view (never a blank page).
      if (r || window.location.hash.startsWith('#/')) { setViewId(r || spec.views[0]?.id); setDrawer(false) }
    }
    sync()
    window.addEventListener('hashchange', sync)
    return () => window.removeEventListener('hashchange', sync)
  }, [spec])
  const view = spec.views.find((v) => v.id === viewId) || spec.views[0]
  useEffect(() => {
    document.title = `${view.title} · ${spec.brand}`
    if (navigated.current) titleRef.current?.focus()
    navigated.current = true
  }, [view, spec.brand])

  // ---- theme (spec default; the viewer's toggle is remembered per browser when storage is available) ----
  useEffect(() => {
    try { const s = localStorage.getItem(THEME_KEY(spec.brand)); if (s === 'light' || s === 'dark') setMode(s) } catch { /* storage blocked */ }
  }, [spec.brand])
  const toggleMode = () => setMode((m) => {
    const n = m === 'dark' ? 'light' : 'dark'
    try { localStorage.setItem(THEME_KEY(spec.brand), n) } catch { /* storage blocked */ }
    return n
  })

  // ---- data (fixture: synchronous; live adapter: loading / error states) ----
  const reload = useCallback(() => {
    if (adapter.mode === 'fixture') return
    setLoad('loading')
    Promise.all(spec.datasets.map(async (d) => [d.id, await adapter.load(d)] as const))
      .then((pairs) => { setRecords(Object.fromEntries(pairs)); setLoad('ready') })
      .catch(() => setLoad('error'))
  }, [adapter, spec.datasets])
  useEffect(() => { reload() }, [reload])
  const datasets: Dataset[] = useMemo(() => spec.datasets.map((d) => ({ ...d, records: records[d.id] || [] })), [spec.datasets, records])
  const liveSpec = useMemo(() => ({ ...spec, datasets }), [spec, datasets])

  const fs = filters[view.id]
  const rowsOf = useCallback((dsId: string): Rows => {
    const ds = datasets.find((d) => d.id === dsId)
    if (!ds) return []
    return view.filters && view.filters.dataset === dsId ? applyFilters(ds, fs, view.filters.dateField) : ds.records
  }, [datasets, view.filters, fs])

  // Charts pair up two per row on wide screens; an odd last chart takes the full row (no orphan gap).
  const charts = view.widgets.filter((w) => w.kind === 'chart')
  const lastOddChart = charts.length % 2 === 1 ? charts[charts.length - 1].id : null
  const dialogForms = view.widgets.filter((w): w is FormWidget => w.kind === 'form' && w.presentation === 'dialog')
  const vars = {
    '--lfa-accent': spec.theme.accent[mode], '--lfa-accent-ink': spec.theme.accentInk[mode],
  } as CSSProperties

  return (
    <div className="lfa" data-app-shell="" data-mode={mode} data-density={spec.theme.density}
      data-collapsed={collapsed ? '' : undefined} style={vars}>
      <a href="#lfa-main" className="lfa-skip lfa-focus"
        onClick={(e) => { e.preventDefault(); document.getElementById('lfa-main')?.focus() }}>Skip to content</a>
      <aside className="lfa-sidebar" aria-label="Application">
        <div className="lfa-sidebar__inner">
        <Sidebar spec={spec} current={view.id} collapsed={collapsed} />
        <button type="button" className="lfa-collapse lfa-focus" onClick={() => setCollapsed((c) => !c)}
          aria-expanded={!collapsed} aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}>
          <Icon name="collapse" /> <span className="lfa-collapse__t">Collapse</span>
        </button>
        </div>
      </aside>
      <Dialog open={drawer} onClose={() => setDrawer(false)} title={spec.brand} variant="nav">
        <Sidebar spec={spec} current={view.id} collapsed={false} drawer />
      </Dialog>
      <div className="lfa-workspace">
        <header className="lfa-header">
          <button type="button" className="lfa-icon-btn lfa-menu lfa-focus" onClick={() => setDrawer(true)}
            aria-label="Open navigation" aria-haspopup="dialog"><Icon name="menu" /></button>
          <nav aria-label="Breadcrumb" className="lfa-crumbs">
            <ol><li><a href={`#/${spec.views[0].id}`} className="lfa-focus">{spec.brand}</a></li>
              <li aria-current="page">{view.label}</li></ol>
          </nav>
          <div className="lfa-header__end">
            <span className="lfa-tag" title="Bundled example data; no backend is connected">
              {adapter.mode === 'fixture' ? 'Example data' : 'Live data'}</span>
            <button type="button" className="lfa-icon-btn lfa-focus" onClick={toggleMode}
              aria-label={mode === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'}>
              <Icon name={mode === 'dark' ? 'sun' : 'moon'} /></button>
          </div>
        </header>
        <main id="lfa-main" tabIndex={-1} className="lfa-main">
          <div className="lfa-pagehead">
            <div>
              <h1 ref={titleRef} tabIndex={-1} className="lfa-h1">{view.title}</h1>
              {view.description && <p className="lfa-muted">{view.description}</p>}
            </div>
            {dialogForms.length > 0 && (
              <div className="lfa-pagehead__actions">
                {dialogForms.map((f) => (
                  <button key={f.id} type="button" className="lfa-btn lfa-focus" onClick={() => setDialogForm(f)} aria-haspopup="dialog">
                    <Icon name="plus" size={16} /> {f.title}</button>
                ))}
              </div>
            )}
          </div>
          {view.filters && (
            <FilterBar view={view} ds={datasets.find((d) => d.id === view.filters!.dataset)}
              value={fs || emptyFilters()} onChange={(v) => setFilters((all) => ({ ...all, [view.id]: v }))} />
          )}
          <div className="lfa-grid">
            {view.widgets.map((w) => {
              if (w.kind === 'kpis') return <KpiGrid key={w.id} w={w} spec={liveSpec} rowsOf={rowsOf} />
              if (w.kind === 'chart') return <ChartCard key={w.id} w={w} spec={liveSpec} rows={rowsOf(w.dataset)} state={load}
                full={lastOddChart === w.id} />
              if (w.kind === 'table') {
                const ds = datasets.find((d) => d.id === w.dataset)
                return ds ? <DataGrid key={w.id} w={w} ds={ds} rows={rowsOf(w.dataset)} state={load} /> : null
              }
              if (w.kind === 'form' && w.presentation === 'inline') return (
                <Card key={w.id} title={w.title} description={w.description}><AppForm w={w} spec={liveSpec} adapter={adapter} /></Card>)
              return null
            })}
          </div>
        </main>
      </div>
      <Dialog open={!!dialogForm} onClose={() => setDialogForm(null)} title={dialogForm?.title || ''}>
        {dialogForm && <>
          {dialogForm.description && <p className="lfa-muted">{dialogForm.description}</p>}
          <AppForm w={dialogForm} spec={liveSpec} adapter={adapter} onDone={() => setDialogForm(null)} />
        </>}
      </Dialog>
    </div>
  )
}

function Sidebar({ spec, current, collapsed, drawer }: { spec: ApplicationSpec; current: string; collapsed: boolean; drawer?: boolean }) {
  return (
    <>
      {!drawer && (
        <div className="lfa-brand">
          <span className="lfa-brand__mark" aria-hidden="true">{spec.brand.slice(0, 1)}</span>
          <span className="lfa-brand__t"><strong>{spec.brand}</strong>{spec.product && <small>{spec.product}</small>}</span>
        </div>
      )}
      <nav aria-label="Main" className="lfa-nav">
        <ul>
          {spec.views.map((v) => (
            <li key={v.id}>
              <a href={`#/${v.id}`} className="lfa-nav__link lfa-focus" aria-current={v.id === current ? 'page' : undefined}
                title={collapsed ? v.label : undefined}>
                <Icon name={v.icon} /><span className="lfa-nav__t">{v.label}</span>
              </a>
            </li>
          ))}
        </ul>
      </nav>
    </>
  )
}

function FilterBar({ view, ds, value, onChange }: { view: AppView; ds?: Dataset; value: FilterState; onChange: (v: FilterState) => void }) {
  const base = useId()
  if (!ds || !view.filters) return null
  const f = view.filters
  const active = Object.values(value.values).some(Boolean) || !!value.from || !!value.to
  const dateF = f.dateField ? ds.fields.find((x) => x.key === f.dateField) : undefined
  return (
    <section className="lfa-filters" aria-label={`Filters for ${ds.label.toLowerCase()}`}>
      {f.fields.map((k) => {
        const fd = ds.fields.find((x) => x.key === k)
        if (!fd) return null
        return (
          <div key={k} className="lfa-field lfa-field--inline">
            <label htmlFor={`${base}-${k}`}>{fd.label}</label>
            <select id={`${base}-${k}`} className="lfa-input lfa-focus" value={value.values[k] || ''}
              onChange={(e) => onChange({ ...value, values: { ...value.values, [k]: e.target.value } })}>
              <option value="">All</option>
              {distinct(ds, k).map((o) => <option key={o} value={o}>{formatValue(o, fd)}</option>)}
            </select>
          </div>
        )
      })}
      {dateF && <>
        <div className="lfa-field lfa-field--inline">
          <label htmlFor={`${base}-from`}>{dateF.label} from</label>
          <input id={`${base}-from`} type="date" className="lfa-input lfa-focus" value={value.from || ''}
            onChange={(e) => onChange({ ...value, from: e.target.value || undefined })} />
        </div>
        <div className="lfa-field lfa-field--inline">
          <label htmlFor={`${base}-to`}>to</label>
          <input id={`${base}-to`} type="date" className="lfa-input lfa-focus" value={value.to || ''}
            onChange={(e) => onChange({ ...value, to: e.target.value || undefined })} />
        </div>
      </>}
      <button type="button" className="lfa-btn lfa-btn--ghost lfa-focus" disabled={!active} onClick={() => onChange(emptyFilters())}>Clear filters</button>
      <p className="lfa-muted lfa-filters__note">Filters apply to every chart, table and derived figure on this page.</p>
    </section>
  )
}
