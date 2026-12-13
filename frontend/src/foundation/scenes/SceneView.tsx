// AUTHORED BY CLAUDE (Opus 5.5). Single dispatcher from a validated SceneSpec to a scene family, so
// every section renders 3D the same way. Lazy-loaded by sections (keeps three.js out of the critical
// path for pages without 3D, and off the main bundle's first paint).
import { OrbitalScene } from '../OrbitalScene'
import { Scene3D } from '../Scene3D'
import { AssemblyScene } from './AssemblyScene'
import { MonolithScene } from './MonolithScene'
import type { SceneSpec } from '../types'

export default function SceneView({ spec, bare = false }: { spec: SceneSpec; bare?: boolean }) {
  const common = { accent: spec.color, motion: spec.motion, material: spec.material, lighting: spec.lighting,
    framing: spec.framing, bare }
  if (spec.kind === 'assembly') return <AssemblyScene {...common} interaction={spec.interaction} />
  if (spec.kind === 'monolith') return <MonolithScene {...common} interaction={spec.interaction} />
  if (spec.kind === 'orbital') return <OrbitalScene {...common} />
  return <Scene3D geometry={spec.geometry} color={spec.color} wireframe={spec.wireframe} motion={spec.motion} />
}
