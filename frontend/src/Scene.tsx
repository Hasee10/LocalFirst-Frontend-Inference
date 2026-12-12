// =============================================================================================
// LocalForge 3D REFERENCE FOUNDATION — AUTHORED BY CLAUDE (Opus 4.8), NOT the local model.
// A compact, correct, verified React Three Fiber baseline. The local agent CUSTOMIZES this file;
// it is clearly labeled here and in evidence/HANDOVER.md so it is never misrepresented as
// local-model-generated. Demonstrates: typed ref, correctly-placed useFrame, procedural geometry,
// lighting + material, responsive sizing, reduced-motion handling, and a WebGL-unavailable fallback.
// A verified local-agent customization (torus knot + orange) is in evidence/agent_runs/20261212_193118.
// =============================================================================================
import { useRef, useState } from 'react'
import { Canvas, useFrame } from '@react-three/fiber'
import * as THREE from 'three'

function detectWebGL(): boolean {
  try {
    const c = document.createElement('canvas')
    return !!(c.getContext('webgl') || c.getContext('experimental-webgl'))
  } catch {
    return false
  }
}

function SpinningMesh() {
  const ref = useRef<THREE.Mesh>(null)
  const reduce = typeof window !== 'undefined' &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches
  useFrame((_, delta) => {
    if (ref.current && !reduce) {
      ref.current.rotation.x += delta * 0.4
      ref.current.rotation.y += delta * 0.6
    }
  })
  return (
    <mesh ref={ref}>
      <icosahedronGeometry args={[1.2, 0]} />
      <meshStandardMaterial color="#6ea8fe" roughness={0.35} metalness={0.2} flatShading />
    </mesh>
  )
}

export default function Scene() {
  // Detect synchronously on first render so a blocked/unsupported WebGL context never mounts the
  // Canvas (which would log a WebGLRenderer error before a post-mount effect could fall back).
  const [webgl] = useState(() => (typeof document !== 'undefined' ? detectWebGL() : true))

  if (!webgl) {
    return (
      <main style={{ minHeight: '100vh', display: 'grid', placeItems: 'center', padding: 16,
        background: '#0b1020', color: '#e2e8f0', fontFamily: 'system-ui, sans-serif' }}>
        <p>Interactive 3D is unavailable because your browser does not support WebGL.</p>
      </main>
    )
  }
  return (
    <main style={{ width: '100%', height: '100vh', margin: 0, background: '#0b1020' }}>
      <Canvas dpr={[1, 2]} camera={{ position: [0, 0, 4] }} style={{ width: '100%', height: '100%' }}>
        <ambientLight intensity={0.6} />
        <directionalLight position={[3, 3, 3]} intensity={1.2} />
        <SpinningMesh />
      </Canvas>
    </main>
  )
}
