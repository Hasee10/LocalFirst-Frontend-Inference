// AUTHORED BY CLAUDE (Opus 4.8). Configurable R3F scene built on the verified src/Scene.tsx patterns:
// synchronous WebGL detection (no post-mount flash), typed ref, reduced-motion-aware useFrame, and a
// WebGL-unavailable fallback. Geometry / color / wireframe / motion come from the validated spec, so
// the local model configures a real WebGL centerpiece without writing any Three.js code.
import { useRef, useState } from 'react'
import type { CSSProperties } from 'react'
import { Canvas, useFrame } from '@react-three/fiber'
import * as THREE from 'three'
import type { Geometry, MotionPreset } from './types'

function detectWebGL(): boolean {
  try {
    const c = document.createElement('canvas')
    return !!(c.getContext('webgl') || c.getContext('experimental-webgl'))
  } catch { return false }
}

const SPEED: Record<MotionPreset, number> = { none: 0, calm: 0.25, lively: 0.7 }

function GeometryMesh({ geometry, color, wireframe, motion }:
  { geometry: Geometry; color: string; wireframe: boolean; motion: MotionPreset }) {
  const ref = useRef<THREE.Mesh>(null)
  const reduce = typeof window !== 'undefined' &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches
  const speed = reduce ? 0 : SPEED[motion]
  useFrame((_, delta) => {
    if (ref.current && speed > 0) {
      ref.current.rotation.x += delta * speed * 0.6
      ref.current.rotation.y += delta * speed
    }
  })
  return (
    <mesh ref={ref}>
      {geometry === 'torusKnot' && <torusKnotGeometry args={[0.9, 0.3, 128, 16]} />}
      {geometry === 'octahedron' && <octahedronGeometry args={[1.4, 0]} />}
      {geometry === 'sphere' && <sphereGeometry args={[1.3, 48, 48]} />}
      {geometry === 'box' && <boxGeometry args={[1.5, 1.5, 1.5]} />}
      {geometry === 'icosahedron' && <icosahedronGeometry args={[1.3, 0]} />}
      <meshStandardMaterial color={color} roughness={0.35} metalness={0.25}
        wireframe={wireframe} flatShading />
    </mesh>
  )
}

export function Scene3D({ geometry, color, wireframe = false, motion }:
  { geometry: Geometry; color: string; wireframe?: boolean; motion: MotionPreset }) {
  const [webgl] = useState(() => (typeof document !== 'undefined' ? detectWebGL() : true))
  const box: CSSProperties = {
    width: '100%', aspectRatio: '1 / 1', minHeight: 260, borderRadius: 4,
    background: 'color-mix(in srgb, var(--lf-ink) 8%, var(--lf-surface))',
  }
  if (!webgl) {
    return (
      <div style={{ ...box, display: 'grid', placeItems: 'center', padding: 16 }}>
        <p style={{ margin: 0, fontFamily: 'var(--lf-text)', color: 'var(--lf-muted)', textAlign: 'center' }}>
          Interactive 3D is unavailable because this browser does not support WebGL.
        </p>
      </div>
    )
  }
  return (
    <div style={box}>
      <Canvas dpr={[1, 2]} camera={{ position: [0, 0, 4] }} style={{ width: '100%', height: '100%' }}>
        <ambientLight intensity={0.6} />
        <directionalLight position={[3, 3, 3]} intensity={1.2} />
        <GeometryMesh geometry={geometry} color={color} wireframe={wireframe} motion={motion} />
      </Canvas>
    </div>
  )
}
