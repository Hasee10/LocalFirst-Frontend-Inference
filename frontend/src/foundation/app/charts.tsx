// AUTHORED BY CLAUDE (Opus 5.5). Native SVG charts for ApplicationSpec (no chart dependency).
// Line (time series), bar (categories / months), donut (part-to-whole) and a sparkline.
// Accessibility: every data mark is keyboard-focusable with an aria-label; hover OR focus shows a
// tooltip; ≥2 categories get a legend (identity never by colour alone); a "Show data" table view is
// always available. Width is measured (ResizeObserver) so text never scales; SSR renders at 640px.
// Categorical hues come from the validated reference palette (dataviz skill, fixed order, ≤6 + Other).
import { useEffect, useId, useRef, useState } from 'react'
import type { FieldDef } from './spec'
import { formatCompact, formatValue, type Point } from './data'

const H = 220
const PAD = { top: 12, right: 12, bottom: 30, left: 56 }

function useWidth(initial = 640) {
  const ref = useRef<HTMLDivElement>(null)
  const [w, setW] = useState(initial)
  useEffect(() => {
    const el = ref.current
    if (!el || typeof ResizeObserver === 'undefined') return
    const ro = new ResizeObserver((e) => { const cw = Math.floor(e[0].contentRect.width); if (cw > 0) setW(cw) })
    ro.observe(el)
    return () => ro.disconnect()
  }, [])
  return [ref, w] as const
}

/** "Nice" axis ticks (1/2/5 × 10^n) from 0 to ≥ max. */
function ticks(max: number, n = 4, integer = false): number[] {
  if (max <= 0) return [0, 1]
  const raw = max / n
  const mag = 10 ** Math.floor(Math.log10(raw))
  let step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= raw) || raw
  if (integer) step = Math.max(1, Math.ceil(step))          // counts: whole-number ticks only
  const out = []
  for (let v = 0; v <= max + step * 0.001; v += step) out.push(v)
  if (out[out.length - 1] < max) out.push(out[out.length - 1] + step)
  return out
}

interface Tip { x: number; y: number; label: string; value: string }

function Tooltip({ tip }: { tip: Tip | null }) {
  if (!tip) return null
  return (
    <div className="lfa-tip" role="presentation" style={{ left: tip.x, top: tip.y }}>
      <span className="lfa-tip__k">{tip.label}</span><span className="lfa-tip__v">{tip.value}</span>
    </div>
  )
}

export interface ChartProps {
  kind: 'line' | 'bar' | 'donut'
  points: Point[]
  valueField?: FieldDef         // formatting of the measured value (undefined => count)
  title: string
  measureLabel: string          // e.g. "Spend (sum)" — used in labels and the data table
  series?: string[]             // multi-series (line / grouped bar): per-point values in point.parts
}

export function Chart(props: ChartProps) {
  const { kind, points } = props
  const tableId = useId()
  if (!points.length) {
    return <p className="lfa-empty" role="status">No data for the current filters.</p>
  }
  return (
    <div className="lfa-chart">
      {kind === 'donut' ? <Donut {...props} /> : <XY {...props} />}
      <details className="lfa-chart__data">
        <summary className="lfa-focus">Show data</summary>
        <table className="lfa-mini-table" id={tableId}>
          <caption className="lfa-sr">{props.title}</caption>
          <thead><tr><th scope="col">Group</th>
            {props.series && kind !== 'donut' ? props.series.map((n) => <th key={n} scope="col" className="lfa-num">{n}</th>)
              : <th scope="col" className="lfa-num">{props.measureLabel}</th>}</tr></thead>
          <tbody>{points.map((p) => (
            <tr key={p.key}><th scope="row">{p.label}</th>
              {props.series && kind !== 'donut' ? props.series.map((n) => <td key={n} className="lfa-num">{fmt(p.parts?.[n] ?? 0, props.valueField)}</td>)
                : <td className="lfa-num">{fmt(p.value, props.valueField)}</td>}</tr>
          ))}</tbody>
        </table>
      </details>
    </div>
  )
}

const fmt = (v: number, f?: FieldDef) => (f ? formatValue(v, f) : new Intl.NumberFormat('en-US').format(v))

function XY(props: ChartProps) {
  return props.series && props.series.length > 1 ? <MultiXY {...props} series={props.series} /> : <SingleXY {...props} />
}

function SingleXY({ kind, points, valueField, title, measureLabel }: ChartProps) {
  const [ref, w] = useWidth()
  const [tip, setTip] = useState<Tip | null>(null)
  const iw = Math.max(120, w - PAD.left - PAD.right), ih = H - PAD.top - PAD.bottom
  const max = Math.max(...points.map((p) => p.value), 0)
  const tk = ticks(max, 4, !valueField)
  const top = tk[tk.length - 1] || 1
  const y = (v: number) => PAD.top + ih - (v / top) * ih
  const band = iw / points.length
  const xc = (i: number) => PAD.left + band * i + band / 2
  const labelEvery = Math.max(1, Math.ceil(points.length / Math.max(1, Math.floor(iw / 64))))
  // label length follows the space each shown label actually has (~6.5px per char at 11px)
  const maxChars = Math.max(4, Math.floor((band * labelEvery) / 6.8))
  const show = (i: number) => setTip({ x: xc(i), y: y(points[i].value), label: points[i].label, value: fmt(points[i].value, valueField) })
  const barW = Math.min(48, Math.max(6, band * 0.6))
  const path = points.map((p, i) => `${i ? 'L' : 'M'}${xc(i).toFixed(1)},${y(p.value).toFixed(1)}`).join(' ')
  return (
    <div ref={ref} className="lfa-plot" onMouseLeave={() => setTip(null)}>
      <svg width={w} height={H} role="group" aria-label={`${title}: ${kind} chart of ${measureLabel}, ${points.length} points`}>
        {tk.map((t) => (
          <g key={t}>
            <line x1={PAD.left} x2={PAD.left + iw} y1={y(t)} y2={y(t)} className="lfa-gridline" />
            <text x={PAD.left - 8} y={y(t)} dy="0.32em" textAnchor="end" className="lfa-axis">{formatCompact(t, valueField)}</text>
          </g>
        ))}
        <line x1={PAD.left} x2={PAD.left + iw} y1={y(0)} y2={y(0)} className="lfa-baseline" />
        {points.map((p, i) => i % labelEvery === 0 && (
          <text key={p.key} x={xc(i)} y={H - 10} textAnchor="middle" className="lfa-axis">
            {p.label.length > maxChars ? p.label.slice(0, maxChars - 1) + '…' : p.label}
          </text>
        ))}
        {kind === 'line' && <path d={path} className="lfa-line" />}
        {points.map((p, i) => {
          const label = `${p.label}: ${fmt(p.value, valueField)}`
          const common = { tabIndex: 0, role: 'img', 'aria-label': label, className: 'lfa-mark lfa-focus',
            onMouseEnter: () => show(i), onFocus: () => show(i), onBlur: () => setTip(null) }
          if (kind === 'line') {
            return (
              <g key={p.key}>
                <rect x={xc(i) - band / 2} y={PAD.top} width={band} height={ih} fill="transparent" onMouseEnter={() => show(i)} />
                <circle cx={xc(i)} cy={y(p.value)} r={4.5} {...common} />
              </g>
            )
          }
          const h = Math.max(0, y(0) - y(p.value))
          return <path key={p.key} d={roundTop(xc(i) - barW / 2, y(p.value), barW, h, Math.min(4, barW / 2, h))} {...common} />
        })}
      </svg>
      <Tooltip tip={tip} />
    </div>
  )
}

/** Several series: one line each, or grouped bars. Colours follow the series (fixed order), the legend
 *  names every series (identity never by colour alone), each mark is focusable with series + value. */
function MultiXY({ kind, points, valueField, title, measureLabel, series }: ChartProps & { series: string[] }) {
  const [ref, w] = useWidth()
  const [tip, setTip] = useState<Tip | null>(null)
  const S = series.slice(0, 4)
  const iw = Math.max(120, w - PAD.left - PAD.right), ih = H - PAD.top - PAD.bottom
  const max = Math.max(0, ...points.flatMap((p) => S.map((n) => p.parts?.[n] ?? 0)))
  const tk = ticks(max, 4, !valueField)
  const top = tk[tk.length - 1] || 1
  const y = (v: number) => PAD.top + ih - (v / top) * ih
  const band = iw / points.length
  const xc = (i: number) => PAD.left + band * i + band / 2
  const labelEvery = Math.max(1, Math.ceil(points.length / Math.max(1, Math.floor(iw / 64))))
  const maxChars = Math.max(4, Math.floor((band * labelEvery) / 6.8))
  const groupW = Math.min(band * 0.8, 24 * S.length + 4 * (S.length - 1))
  const barW = Math.max(4, (groupW - 2 * (S.length - 1)) / S.length)
  return (
    <div className="lfa-multi">
      <ul className="lfa-legend lfa-legend--row" aria-label={`${title} series`}>
        {S.map((n, si) => <li key={n}><span className={`lfa-swatch lfa-c${si + 1}`} aria-hidden="true" /><span className="lfa-legend__k">{n}</span></li>)}
      </ul>
      <div ref={ref} className="lfa-plot" onMouseLeave={() => setTip(null)}>
        <svg width={w} height={H} role="group" aria-label={`${title}: ${kind} chart of ${measureLabel} by ${S.join(', ')}, ${points.length} points`}>
          {tk.map((t) => (
            <g key={t}>
              <line x1={PAD.left} x2={PAD.left + iw} y1={y(t)} y2={y(t)} className="lfa-gridline" />
              <text x={PAD.left - 8} y={y(t)} dy="0.32em" textAnchor="end" className="lfa-axis">{formatCompact(t, valueField)}</text>
            </g>
          ))}
          <line x1={PAD.left} x2={PAD.left + iw} y1={y(0)} y2={y(0)} className="lfa-baseline" />
          {points.map((p, i) => i % labelEvery === 0 && (
            <text key={p.key} x={xc(i)} y={H - 10} textAnchor="middle" className="lfa-axis">
              {p.label.length > maxChars ? p.label.slice(0, maxChars - 1) + '…' : p.label}
            </text>
          ))}
          {S.map((n, si) => {
            const val = (p: Point) => p.parts?.[n] ?? 0
            const marks = points.map((p, i) => {
              const v = val(p)
              const show = () => setTip({ x: kind === 'line' ? xc(i) : xc(i) - groupW / 2 + si * (barW + 2) + barW / 2, y: y(v), label: `${p.label} · ${n}`, value: fmt(v, valueField) })
              const common = { tabIndex: 0, role: 'img', 'aria-label': `${p.label}, ${n}: ${fmt(v, valueField)}`,
                onMouseEnter: show, onFocus: show, onBlur: () => setTip(null) }
              if (kind === 'line') return <circle key={p.key} cx={xc(i)} cy={y(v)} r={4} className={`lfa-mark lfa-focus lfa-c${si + 1}`} {...common} />
              const x0 = xc(i) - groupW / 2 + si * (barW + 2), h = Math.max(0, y(0) - y(v))
              return <path key={p.key} d={roundTop(x0, y(v), barW, h, Math.min(4, barW / 2, h))} className={`lfa-mark lfa-focus lfa-c${si + 1}`} {...common} />
            })
            return (
              <g key={n}>
                {kind === 'line' && <path d={points.map((p, i) => `${i ? 'L' : 'M'}${xc(i).toFixed(1)},${y(val(p)).toFixed(1)}`).join(' ')}
                  className={`lfa-line lfa-stroke${si + 1}`} />}
                {marks}
              </g>
            )
          })}
        </svg>
        <Tooltip tip={tip} />
      </div>
    </div>
  )
}

/** Bar with 4px rounded data-end, square at the baseline. */
function roundTop(x: number, y: number, w: number, h: number, r: number): string {
  if (h <= 0) return `M${x},${y}h${w}`
  return `M${x},${y + h}V${y + r}Q${x},${y} ${x + r},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + h}Z`
}

const CAT = 6
function fold(points: Point[]): Point[] {
  if (points.length <= CAT) return points
  const head = points.slice(0, CAT - 1)
  const rest = points.slice(CAT - 1).reduce((a, p) => a + p.value, 0)
  return [...head, { key: '__other', label: 'Other', value: rest }]
}

function Donut({ points: raw, valueField, title, measureLabel }: ChartProps) {
  const [tip, setTip] = useState<Tip | null>(null)
  const points = fold(raw)
  const total = points.reduce((a, p) => a + p.value, 0) || 1
  const R = 80, r = 52, C = 100
  let a0 = -Math.PI / 2
  const arcs = points.map((p, i) => {
    const a1 = a0 + (p.value / total) * Math.PI * 2
    const gap = points.length > 1 ? 0.012 : 0
    const d = arc(C, C, R, r, a0 + gap, a1 - gap)
    const mid = (a0 + a1) / 2
    a0 = a1
    return { p, d, i, mid }
  })
  return (
    <div className="lfa-donut" onMouseLeave={() => setTip(null)}>
      <div className="lfa-donut__plot">
        <svg viewBox="0 0 200 200" width="200" height="200" role="group" aria-label={`${title}: donut chart of ${measureLabel}, ${points.length} groups`}>
          {arcs.map(({ p, d, i, mid }) => {
            const pct = ((p.value / total) * 100).toFixed(1)
            const show = () => setTip({ x: C + Math.cos(mid) * 66, y: C + Math.sin(mid) * 66, label: p.label, value: `${fmt(p.value, valueField)} · ${pct}%` })
            return <path key={p.key} d={d} className={`lfa-mark lfa-focus lfa-c${i + 1}`} tabIndex={0} role="img"
              aria-label={`${p.label}: ${fmt(p.value, valueField)} (${pct}%)`}
              onMouseEnter={show} onFocus={show} onBlur={() => setTip(null)} />
          })}
          <text x={C} y={C - 4} textAnchor="middle" className="lfa-donut__total">{formatCompact(total, valueField)}</text>
          <text x={C} y={C + 14} textAnchor="middle" className="lfa-axis">total</text>
        </svg>
        <Tooltip tip={tip} />
      </div>
      <ul className="lfa-legend" aria-label={`${title} legend`}>
        {points.map((p, i) => (
          <li key={p.key}><span className={`lfa-swatch lfa-c${i + 1}`} aria-hidden="true" />
            <span className="lfa-legend__k">{p.label}</span>
            <span className="lfa-legend__v">{((p.value / total) * 100).toFixed(0)}%</span></li>
        ))}
      </ul>
    </div>
  )
}

function arc(cx: number, cy: number, R: number, r: number, a0: number, a1: number): string {
  const large = a1 - a0 > Math.PI ? 1 : 0
  const p = (rad: number, a: number) => `${(cx + Math.cos(a) * rad).toFixed(2)},${(cy + Math.sin(a) * rad).toFixed(2)}`
  if (a1 - a0 >= Math.PI * 2 - 0.001) {               // full ring (single group)
    return `M${p(R, -Math.PI / 2)}A${R},${R} 0 1 1 ${p(R, Math.PI * 1.5 - 0.001)}Z M${p(r, -Math.PI / 2)}A${r},${r} 0 1 0 ${p(r, Math.PI * 1.5 - 0.001)}Z`
  }
  return `M${p(R, a0)}A${R},${R} 0 ${large} 1 ${p(R, a1)}L${p(r, a1)}A${r},${r} 0 ${large} 0 ${p(r, a0)}Z`
}

/** Decorative trend line for KPI cards (aria-hidden; the KPI's own text carries the value). */
export function Sparkline({ values }: { values: number[] }) {
  if (values.length < 2) return null
  const w = 96, h = 28, max = Math.max(...values), min = Math.min(...values)
  const y = (v: number) => h - 3 - ((v - min) / (max - min || 1)) * (h - 6)
  const d = values.map((v, i) => `${i ? 'L' : 'M'}${((i / (values.length - 1)) * (w - 4) + 2).toFixed(1)},${y(v).toFixed(1)}`).join(' ')
  return <svg width={w} height={h} aria-hidden="true" focusable="false" className="lfa-spark"><path d={d} /></svg>
}
