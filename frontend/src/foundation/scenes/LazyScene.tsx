// AUTHORED BY CLAUDE (Opus 5.5). Code-split 3D: three.js + R3F load in their own chunk after first
// paint. The placeholder reserves the exact box the scene will occupy, so loading causes no layout shift.
import { lazy, Suspense } from 'react'
import type { CSSProperties } from 'react'
import type { SceneSpec } from '../types'

const SceneView = lazy(() => import('./SceneView'))

export function LazyScene({ spec, bare = false }: { spec: SceneSpec; bare?: boolean }) {
  const aspect = spec.kind === 'assembly' || spec.kind === 'monolith' ? '4 / 3' : '1 / 1'
  const ph: CSSProperties = bare
    ? { position: 'absolute', inset: 0 }
    : { width: '100%', aspectRatio: aspect, minHeight: 280, borderRadius: 'var(--lf-radius)',
        background: 'color-mix(in srgb, var(--lf-ink-0) 40%, var(--lf-surface-0))' }
  return (
    <Suspense fallback={<div aria-hidden="true" style={ph} />}>
      <SceneView spec={spec} bare={bare} />
    </Suspense>
  )
}
