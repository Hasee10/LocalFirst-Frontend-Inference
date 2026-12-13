// AUTHORED BY CLAUDE (Opus 4.8). A verified, purposeful product-visualization primitive for showcase
// rows — replaces generic gradient placeholders. Three token-colored SVG patterns (a telemetry signal,
// a data bar chart, a pipeline graph), deterministically seeded so each row is stable and distinct, and
// clearly labelled "EXAMPLE DATA". No external assets; brand-flexible via CSS variables. Engineers can
// also supply their own imagery/diagram instead (see ShowcaseItem.image).
// V4 (Opus 5.5): three product-meaningful kinds — 'interface' (an application UI preview: navigation,
// KPI tiles, a chart and table rows), 'architecture' (a layered system diagram with labelled tiers and
// flows) and 'assembly' (an exploded isometric product drawing). All example data, labelled as such.
import type { ReactNode } from 'react'
import type { ShowcaseVisualKind } from '../page'

function seedOf(s: string): () => number {
  let h = 2166136261
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619) }
  return () => { h += 0x6d2b79f5; let t = Math.imul(h ^ (h >>> 15), 1 | h); t ^= t + Math.imul(t ^ (t >>> 7), 61 | t); return ((t ^ (t >>> 14)) >>> 0) / 4294967296 }
}

const Frame = ({ children, wide = false }: { children: ReactNode; wide?: boolean }) => (
  <div style={{
    position: 'relative', width: '100%', aspectRatio: wide ? '21 / 9' : '16 / 10', minHeight: 180,
    borderRadius: 'var(--lf-radius)',
    background: 'color-mix(in srgb, var(--lf-ink-0) 4%, var(--lf-surface-0))',
    border: '1px solid color-mix(in srgb, var(--lf-ink) 12%, transparent)', overflow: 'hidden',
  }}>
    {children}
    <span style={{ position: 'absolute', top: 10, left: 12, fontFamily: 'var(--lf-text)',
      fontSize: '0.62rem', letterSpacing: '0.18em', fontWeight: 700, color: 'var(--lf-muted)' }}>
      EXAMPLE DATA
    </span>
  </div>
)

function Signal({ rnd }: { rnd: () => number }) {
  const n = 26, w = 300, h = 170, pad = 16
  const ys = Array.from({ length: n }, (_, i) =>
    0.5 + 0.32 * Math.sin(i * 0.55 + rnd() * 6) * (0.6 + 0.4 * rnd()))
  const x = (i: number) => pad + (i / (n - 1)) * (w - 2 * pad)
  const y = (v: number) => pad + (1 - v) * (h - 2 * pad)
  const line = ys.map((v, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)} ${y(v).toFixed(1)}`).join(' ')
  const area = `${line} L${x(n - 1)} ${h - pad} L${x(0)} ${h - pad} Z`
  return (
    <svg viewBox={`0 0 ${w} ${h}`} width="100%" height="100%" preserveAspectRatio="none" aria-hidden="true">
      {[0.25, 0.5, 0.75].map((g) => (
        <line key={g} x1={pad} x2={w - pad} y1={pad + g * (h - 2 * pad)} y2={pad + g * (h - 2 * pad)}
          stroke="color-mix(in srgb, var(--lf-ink) 10%, transparent)" strokeWidth="1" />
      ))}
      <path d={area} fill="color-mix(in srgb, var(--lf-accent) 16%, transparent)" />
      <path d={line} fill="none" stroke="var(--lf-accent-text)" strokeWidth="2.2"
        strokeLinejoin="round" strokeLinecap="round" />
    </svg>
  )
}

function Bars({ rnd }: { rnd: () => number }) {
  const n = 9, w = 300, h = 170, pad = 16, bw = (w - 2 * pad) / n
  return (
    <svg viewBox={`0 0 ${w} ${h}`} width="100%" height="100%" preserveAspectRatio="none" aria-hidden="true">
      {Array.from({ length: n }, (_, i) => {
        const bh = (0.25 + 0.7 * rnd()) * (h - 2 * pad)
        return <rect key={i} x={pad + i * bw + bw * 0.18} y={h - pad - bh} width={bw * 0.64} height={bh}
          rx="1.5" fill={i === n - 1 ? 'var(--lf-accent)' : 'color-mix(in srgb, var(--lf-accent) 55%, var(--lf-surface-0))'} />
      })}
    </svg>
  )
}

function Nodes({ rnd }: { rnd: () => number }) {
  const w = 300, h = 170
  const nodes = Array.from({ length: 5 }, (_, i) => ({
    x: 30 + i * ((w - 60) / 4), y: 40 + rnd() * (h - 80),
  }))
  return (
    <svg viewBox={`0 0 ${w} ${h}`} width="100%" height="100%" preserveAspectRatio="none" aria-hidden="true">
      {nodes.slice(1).map((nd, i) => (
        <line key={i} x1={nodes[i].x} y1={nodes[i].y} x2={nd.x} y2={nd.y}
          stroke="color-mix(in srgb, var(--lf-ink) 28%, transparent)" strokeWidth="1.6" />
      ))}
      {nodes.map((nd, i) => (
        <circle key={i} cx={nd.x} cy={nd.y} r={i === 2 ? 9 : 6}
          fill={i === 2 ? 'var(--lf-accent)' : 'var(--lf-accent-text)'} />
      ))}
    </svg>
  )
}

const INK = (pct: number) => `color-mix(in srgb, var(--lf-ink) ${pct}%, transparent)`

function Interface({ rnd, wide }: { rnd: () => number; wide: boolean }) {
  const w = wide ? 420 : 300, h = 180
  const side = 54, top = 22
  const bars = Array.from({ length: 12 }, () => 0.25 + rnd() * 0.7)
  const cw = (w - side - 28) * 0.58
  return (
    <svg viewBox={`0 0 ${w} ${h}`} width="100%" height="100%" aria-hidden="true">
      <rect x="8" y="8" width={w - 16} height={h - 16} rx="4" fill="var(--lf-surface-0)" stroke={INK(14)} />
      <rect x="8" y="8" width={w - 16} height={top - 8} rx="4" fill={INK(6)} />
      {[0, 1, 2].map((i) => <circle key={i} cx={18 + i * 8} cy={15} r={2.2} fill={INK(28)} />)}
      <rect x="8" y={top} width={side - 8} height={h - top - 8} fill={INK(5)} />
      {Array.from({ length: 6 }, (_, i) => (
        <rect key={i} x="16" y={top + 12 + i * 16} width={i === 1 ? 30 : 24} height="5" rx="2"
          fill={i === 1 ? 'var(--lf-accent)' : INK(22)} />
      ))}
      {[0, 1, 2].map((i) => {
        const x = side + 8 + i * ((w - side - 20) / 3)
        return (<g key={i}>
          <rect x={x} y={top + 10} width={(w - side - 36) / 3} height="30" rx="3" fill={INK(5)} stroke={INK(10)} />
          <rect x={x + 7} y={top + 17} width="22" height="4" rx="2" fill={INK(25)} />
          <rect x={x + 7} y={top + 26} width={18 + rnd() * 20} height="7" rx="2" fill="var(--lf-accent-text)" />
        </g>)
      })}
      {bars.map((b, i) => {
        const bw = cw / bars.length
        const bh = b * 54
        return <rect key={i} x={side + 8 + i * bw + 1} y={top + 104 - bh} width={bw - 3} height={bh} rx="1"
          fill={i === bars.length - 1 ? 'var(--lf-accent)' : 'color-mix(in srgb, var(--lf-accent) 45%, var(--lf-surface-0))'} />
      })}
      {Array.from({ length: 5 }, (_, i) => {
        const x = side + 18 + cw, y = top + 50 + i * 12
        return (<g key={i}>
          <rect x={x} y={y} width={w - x - 18} height="8" rx="2" fill={i % 2 ? INK(4) : INK(8)} />
          <circle cx={w - 26} cy={y + 4} r="2.4" fill={i === 2 ? 'var(--lf-accent)' : INK(30)} />
        </g>)
      })}
      {Array.from({ length: 3 }, (_, i) => (
        <rect key={i} x={side + 8} y={top + 114 + i * 11} width={w - side - 26} height="7" rx="2" fill={i % 2 ? INK(4) : INK(8)} />
      ))}
    </svg>
  )
}

function Architecture({ wide }: { wide: boolean }) {
  const w = wide ? 420 : 300, h = 180
  const tiers = ['CLIENT', 'EDGE', 'SERVICES', 'DATA']
  const cols = [3, 2, 4, 2]
  const tierH = 26, gapY = 14, y0 = 30
  return (
    <svg viewBox={`0 0 ${w} ${h}`} width="100%" height="100%" aria-hidden="true">
      {tiers.map((t, ti) => {
        const y = y0 + ti * (tierH + gapY)
        const n = cols[ti]
        const inner = w - 92
        const bw = (inner - (n - 1) * 8) / n
        return (<g key={t}>
          <text x="12" y={y + tierH / 2 + 3} fontSize="7" letterSpacing="1.2" fill="var(--lf-muted)"
            fontFamily="var(--lf-label)">{t}</text>
          {Array.from({ length: n }, (_, i) => {
            const x = 76 + i * (bw + 8)
            const hot = (ti === 2 && i === 1) || (ti === 1 && i === 0)
            return (<g key={i}>
              <rect x={x} y={y} width={bw} height={tierH} rx="3"
                fill={hot ? 'var(--lf-accent)' : 'var(--lf-surface-0)'} stroke={hot ? 'var(--lf-accent)' : INK(26)} />
              {ti < tiers.length - 1 && (
                <line x1={x + bw / 2} y1={y + tierH} x2={x + bw / 2} y2={y + tierH + gapY}
                  stroke={hot ? 'var(--lf-accent-text)' : INK(24)} strokeWidth={hot ? 1.6 : 1}
                  strokeDasharray={hot ? undefined : '2 3'} />
              )}
            </g>)
          })}
        </g>)
      })}
    </svg>
  )
}

function Assembly({ wide }: { wide: boolean }) {
  // Exploded isometric stack: five layers, bottom (largest) to top, each a rhombus with a drop line.
  const w = wide ? 420 : 300, h = 180, cx = w / 2, layers = 5
  return (
    <svg viewBox={`0 0 ${w} ${h}`} width="100%" height="100%" aria-hidden="true">
      {Array.from({ length: layers }, (_, i) => {
        const s = 64 - i * 7, cy = 150 - i * 25
        const pts = [[cx - s * 0.866, cy], [cx, cy - s * 0.5], [cx + s * 0.866, cy], [cx, cy + s * 0.5]]
        const d = pts.map((p, j) => `${j ? 'L' : 'M'}${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join(' ') + 'Z'
        const hot = i === 2
        return (<g key={i}>
          {i > 0 && <line x1={cx} y1={cy + s * 0.5} x2={cx} y2={cy + 25 - 4} stroke={INK(22)} strokeDasharray="2 2" />}
          <path d={d} fill={hot ? 'color-mix(in srgb, var(--lf-accent) 70%, var(--lf-surface-0))' : 'var(--lf-surface-0)'}
            stroke={hot ? 'var(--lf-accent-text)' : INK(40)} strokeWidth="1.1" />
        </g>)
      })}
    </svg>
  )
}

export function ShowcaseVisual({ kind, seed, wide = false }: { kind: ShowcaseVisualKind; seed: string; wide?: boolean }) {
  const rnd = seedOf(seed || kind)
  const body = kind === 'bars' ? <Bars rnd={rnd} />
    : kind === 'nodes' ? <Nodes rnd={rnd} />
    : kind === 'interface' ? <Interface rnd={rnd} wide={wide} />
    : kind === 'architecture' ? <Architecture wide={wide} />
    : kind === 'assembly' ? <Assembly wide={wide} />
    : <Signal rnd={rnd} />
  return <Frame wide={wide}>{body}</Frame>
}
