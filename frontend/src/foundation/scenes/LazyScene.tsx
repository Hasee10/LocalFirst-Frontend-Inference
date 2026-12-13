// AUTHORED BY CLAUDE (Opus 5.5; deferral + poster added at the V4 release gate).
// Progressive 3D: the page first shows a lightweight, on-brand SVG poster of the scene (also what the
// prerendered HTML contains). The WebGL chunk (three.js + R3F, ~830 KB) is requested only after the
// window `load` event, at browser idle, and only when the scene is near the viewport, so it never
// competes with first paint or hydration. Save-Data users keep the poster. The poster reserves the exact
// box the scene occupies, so the swap causes no layout shift.
import { lazy, Suspense, useEffect, useRef, useState } from 'react'
import type { CSSProperties } from 'react'
import type { SceneSpec } from '../types'

const SceneView = lazy(() => import('./SceneView'))

function Poster({ spec, bare }: { spec: SceneSpec; bare: boolean }) {
  const a = spec.color
  const line = 'color-mix(in srgb, var(--lf-scene-fg, var(--lf-ink-0)) 30%, transparent)'
  let art
  if (spec.kind === 'assembly') {
    art = (<g>{[0, 1, 2, 3, 4].map((i) => {
      const s = 120 - i * 12, cy = 300 - i * 46
      return <path key={i} d={`M${200 - s * 0.87} ${cy} L200 ${cy - s / 2} L${200 + s * 0.87} ${cy} L200 ${cy + s / 2}Z`}
        fill={i === 2 ? a : 'none'} fillOpacity={i === 2 ? 0.55 : 0} stroke={i === 2 ? a : line} strokeWidth="2" />
    })}</g>)
  } else if (spec.kind === 'monolith') {
    art = (<g>
      {Array.from({ length: 9 }, (_, i) => {
        const h = 40 + ((i * 37) % 90), x = 40 + i * 38
        return i === 4 ? null : <rect key={i} x={x} y={330 - h} width="22" height={h} fill={line} />
      })}
      <rect x="186" y="110" width="30" height="220" fill={a} />
    </g>)
  } else {
    art = (<g fill="none">
      {[0, 1, 2].map((i) => <ellipse key={i} cx="200" cy="200" rx={120 + i * 28} ry={44 + i * 14}
        transform={`rotate(${-18 + i * 24} 200 200)`} stroke={i === 1 ? a : line} strokeWidth="2" />)}
      <polygon points="200,150 243,175 243,225 200,250 157,225 157,175" fill={a} fillOpacity="0.7" />
    </g>)
  }
  const box: CSSProperties = bare
    ? { position: 'absolute', inset: 0, display: 'grid', placeItems: 'center' }
    : { width: '100%', aspectRatio: spec.kind === 'assembly' || spec.kind === 'monolith' ? '4 / 3' : '1 / 1',
        minHeight: 280, borderRadius: 'var(--lf-radius)', display: 'grid', placeItems: 'center', overflow: 'hidden',
        background: 'radial-gradient(120% 120% at 70% 20%, color-mix(in srgb, var(--lf-ink-0) 16%, var(--lf-surface-0)), color-mix(in srgb, var(--lf-ink-0) 70%, var(--lf-surface-0)))' }
  return (
    <div style={box} data-lf-poster="">
      <svg viewBox="0 0 400 400" width={bare ? '72%' : '82%'} style={{ maxHeight: '100%' }} aria-hidden="true">{art}</svg>
    </div>
  )
}

function saveData(): boolean {
  const c = (navigator as Navigator & { connection?: { saveData?: boolean } }).connection
  return !!c?.saveData
}

export function LazyScene({ spec, bare = false }: { spec: SceneSpec; bare?: boolean }) {
  const [mount, setMount] = useState(false)
  const ref = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (saveData()) return
    let io: IntersectionObserver | undefined
    let idle = 0, timer = 0
    const watch = () => {
      const el = ref.current
      if (!el) return
      if (typeof IntersectionObserver === 'undefined') { setMount(true); return }
      io = new IntersectionObserver(([e]) => { if (e.isIntersecting) { setMount(true); io?.disconnect() } },
        { rootMargin: '300px 0px' })
      io.observe(el)
    }
    const whenIdle = () => {
      const w = window as Window & { requestIdleCallback?: (cb: () => void, o?: { timeout: number }) => number }
      if (w.requestIdleCallback) idle = w.requestIdleCallback(watch, { timeout: 2000 })
      else timer = window.setTimeout(watch, 200)
    }
    if (document.readyState === 'complete') whenIdle()
    else window.addEventListener('load', whenIdle, { once: true })
    return () => {
      io?.disconnect(); window.removeEventListener('load', whenIdle)
      const w = window as Window & { cancelIdleCallback?: (id: number) => void }
      if (idle && w.cancelIdleCallback) w.cancelIdleCallback(idle)
      if (timer) clearTimeout(timer)
    }
  }, [])

  const wrap: CSSProperties = bare ? { position: 'absolute', inset: 0 } : { width: '100%' }
  return (
    <div ref={ref} style={wrap}>
      {mount
        ? <Suspense fallback={<Poster spec={spec} bare={bare} />}><SceneView spec={spec} bare={bare} /></Suspense>
        : <Poster spec={spec} bare={bare} />}
    </div>
  )
}
