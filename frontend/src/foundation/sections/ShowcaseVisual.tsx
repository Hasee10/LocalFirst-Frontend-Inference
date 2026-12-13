// AUTHORED BY CLAUDE (Opus 4.8). A verified, purposeful product-visualization primitive for showcase
// rows — replaces generic gradient placeholders. Three token-colored SVG patterns (a telemetry signal,
// a data bar chart, a pipeline graph), deterministically seeded so each row is stable and distinct, and
// clearly labelled "EXAMPLE DATA". No external assets; brand-flexible via CSS variables. Engineers can
// also supply their own imagery/diagram instead (see ShowcaseItem.image).
import type { ReactNode } from 'react'
import type { ShowcaseVisualKind } from '../page'

function seedOf(s: string): () => number {
  let h = 2166136261
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619) }
  return () => { h += 0x6d2b79f5; let t = Math.imul(h ^ (h >>> 15), 1 | h); t ^= t + Math.imul(t ^ (t >>> 7), 61 | t); return ((t ^ (t >>> 14)) >>> 0) / 4294967296 }
}

const Frame = ({ children }: { children: ReactNode }) => (
  <div style={{
    position: 'relative', width: '100%', aspectRatio: '16 / 10', minHeight: 180, borderRadius: 4,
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

export function ShowcaseVisual({ kind, seed }: { kind: ShowcaseVisualKind; seed: string }) {
  const rnd = seedOf(seed || kind)
  return <Frame>{kind === 'bars' ? <Bars rnd={rnd} /> : kind === 'nodes' ? <Nodes rnd={rnd} /> : <Signal rnd={rnd} />}</Frame>
}
