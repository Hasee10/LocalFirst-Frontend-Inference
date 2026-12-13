// AUTHORED BY CLAUDE (Opus 5.5). Functional interface sections (V4, Demo C).
// REAL interactivity, EXAMPLE data: the data table filters, sorts and announces results; the form
// validates in the browser and reports honestly that no backend is connected (engineers wire `action`
// or replace onSubmit with their API call — see docs/ENGINEER_GUIDE.md "Backend integration").
import { useDeferredValue, useId, useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import { SectionHead } from './Section'
import type { DataTableConfig, FormConfig, DataColumn } from '../page'

const num = (v: string) => { const n = parseFloat(String(v).replace(/[^0-9.-]/g, '')); return Number.isNaN(n) ? null : n }

function StatusPill({ value }: { value: string }) {
  const v = value.toLowerCase()
  const tone = /(fail|late|block|error|overdue|critical|denied)/.test(v) ? 'bad'
    : /(ok|done|deliver|active|complete|paid|ready|approved|on time|healthy)/.test(v) ? 'good' : 'neutral'
  return <span className={`lf-pill lf-pill--${tone}`}>{value}</span>
}

export function DataTable({ config }: { config: DataTableConfig }) {
  const cfg = config
  const [q, setQ] = useState('')
  const [sort, setSort] = useState<{ key: string; dir: 1 | -1 } | null>(null)
  const searchId = useId()
  // Typing stays responsive on slow devices: the input updates immediately, filtering runs deferred.
  const dq = useDeferredValue(q)
  const rows = useMemo(() => {
    const needle = dq.trim().toLowerCase()
    let r = cfg.rows.filter((row) => !needle || Object.values(row).some((v) => String(v).toLowerCase().includes(needle)))
    if (sort) {
      const col = cfg.columns.find((c) => c.key === sort.key)
      r = [...r].sort((a, b) => {
        const av = a[sort.key] ?? '', bv = b[sort.key] ?? ''
        if (col?.kind === 'number') return ((num(av) ?? 0) - (num(bv) ?? 0)) * sort.dir
        return String(av).localeCompare(String(bv)) * sort.dir
      })
    }
    return r
  }, [cfg.rows, cfg.columns, dq, sort])
  const toggle = (c: DataColumn) => setSort((s) => (s && s.key === c.key ? { key: c.key, dir: s.dir === 1 ? -1 : 1 } : { key: c.key, dir: 1 }))
  const ariaSort = (c: DataColumn) => (sort?.key === c.key ? (sort.dir === 1 ? 'ascending' : 'descending') : 'none')

  return (
    <div className="lf-stack">
      <SectionHead eyebrow={cfg.eyebrow} title={cfg.title} intro={cfg.intro} />
      <div className="lf-table-bar">
        {cfg.searchable && (
          <label htmlFor={searchId} className="lf-field lf-field--inline">
            <span>Filter</span>
            <input id={searchId} type="search" value={q} onChange={(e) => setQ(e.target.value)}
              placeholder="Type to filter rows" className="lf-input lf-focus" />
          </label>
        )}
        {cfg.exampleData && <span className="lf-tag">Example data</span>}
        <span role="status" aria-live="polite" className="lf-body" style={{ marginLeft: 'auto' }}>
          {rows.length} of {cfg.rows.length} rows
        </span>
      </div>
      <div className="lf-table-wrap" role="region" aria-label={`${cfg.title} table`} tabIndex={0}>
        <table className="lf-table">
          <thead>
            <tr>
              {cfg.columns.map((c) => (
                <th key={c.key} scope="col" aria-sort={ariaSort(c)}
                  style={{ textAlign: c.kind === 'number' ? 'right' : 'left' }}>
                  <button type="button" className="lf-th-btn lf-focus" onClick={() => toggle(c)}>
                    {c.label}<span aria-hidden="true">{sort?.key === c.key ? (sort.dir === 1 ? ' ↑' : ' ↓') : ' ↕'}</span>
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row, i) => (
              <tr key={i}>
                {cfg.columns.map((c) => (
                  <td key={c.key} style={{ textAlign: c.kind === 'number' ? 'right' : 'left',
                    fontVariantNumeric: c.kind === 'number' ? 'tabular-nums' : undefined }}>
                    {c.kind === 'status' ? <StatusPill value={row[c.key] ?? ''} /> : row[c.key]}
                  </td>
                ))}
              </tr>
            ))}
            {rows.length === 0 && (
              <tr><td colSpan={cfg.columns.length} className="lf-body">No rows match “{q}”.</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export function FormSection({ config }: { config: FormConfig }) {
  const cfg = config
  const base = useId()
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [sent, setSent] = useState<string | null>(null)

  function onSubmit(e: FormEvent<HTMLFormElement>) {
    const form = e.currentTarget
    const data = new FormData(form)
    const next: Record<string, string> = {}
    for (const f of cfg.fields) {
      const v = String(data.get(f.name) ?? '').trim()
      if (f.required && !v) next[f.name] = `${f.label} is required.`
      else if (v && f.type === 'email' && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v)) next[f.name] = 'Enter a valid email address.'
      else if (v && f.type === 'number' && Number.isNaN(Number(v))) next[f.name] = 'Enter a number.'
    }
    setErrors(next)
    if (Object.keys(next).length) {
      e.preventDefault()
      const first = cfg.fields.find((f) => next[f.name])
      if (first) (form.elements.namedItem(first.name) as HTMLElement | null)?.focus()
      setSent(null)
      return
    }
    if (!cfg.action) {
      e.preventDefault()
      setSent('Validated locally. No backend is connected yet, so nothing was sent.')
    }
  }

  return (
    <div className="lf-form-grid">
      <SectionHead eyebrow={cfg.eyebrow} title={cfg.title} intro={cfg.intro} />
      <form noValidate onSubmit={onSubmit} action={cfg.action} method={cfg.action ? 'post' : undefined}
        className="lf-form" aria-describedby={`${base}-status`}>
        {cfg.fields.map((f) => {
          const id = `${base}-${f.name}`, err = errors[f.name]
          const common = { id, name: f.name, required: f.required, 'aria-invalid': err ? true : undefined,
            'aria-describedby': err ? `${id}-err` : undefined, className: 'lf-input lf-focus', placeholder: f.placeholder }
          return (
            <div key={f.name} className="lf-field">
              <label htmlFor={id}>{f.label}{f.required && <span aria-hidden="true"> *</span>}</label>
              {f.type === 'textarea' ? <textarea rows={4} {...common} />
                : f.type === 'select' ? (
                  <select {...common} defaultValue="">
                    <option value="" disabled>Select…</option>
                    {(f.options || []).map((o) => <option key={o} value={o}>{o}</option>)}
                  </select>)
                : <input type={f.type} inputMode={f.type === 'number' ? 'decimal' : undefined} {...common} />}
              {err && <p id={`${id}-err`} className="lf-error">{err}</p>}
            </div>
          )
        })}
        <div style={{ display: 'flex', gap: '1rem', alignItems: 'center', flexWrap: 'wrap' }}>
          <button type="submit" className="lf-btn lf-focus">{cfg.submitLabel}</button>
          <p id={`${base}-status`} role="status" aria-live="polite" className="lf-body" style={{ margin: 0 }}>{sent}</p>
        </div>
      </form>
    </div>
  )
}
