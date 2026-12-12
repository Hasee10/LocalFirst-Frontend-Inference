// AUTHORED BY CLAUDE (Opus 4.8). A sophisticated reusable WebGL centerpiece: a layered metallic orbital
// sculpture (faceted core + three tilted rings + instanced orbiting bodies) lit by a warm key, a cool
// rim and an accent point light for a convincing metallic sheen — no external HDR/assets (stays offline).
// Pointer parallax (user-initiated, kept under reduced-motion); autonomous orbit gated by reduced-motion.
// Adaptive quality (fewer segments/instances + lower dpr on mobile), offscreen render suspension via
// IntersectionObserver, WebGL-unavailable fallback, automatic R3F resource cleanup on unmount.
import { useRef, useState, useMemo, useEffect } from 'react'
import type { CSSProperties } from 'react'
import { Canvas, useFrame } from '@react-three/fiber'
import * as THREE from 'three'
import type { MotionPreset } from './types'

function detectWebGL(): boolean {
  try {
    const c = document.createElement('canvas')
    return !!(c.getContext('webgl') || c.getContext('experimental-webgl'))
  } catch { return false }
}

const SPEED: Record<MotionPreset, number> = { none: 0, calm: 0.18, lively: 0.4 }

function Sculpture({ accent, speed, lowQuality }:
  { accent: string; speed: number; lowQuality: boolean }) {
  const parallax = useRef<THREE.Group>(null)
  const spin = useRef<THREE.Group>(null)
  const inst = useRef<THREE.InstancedMesh>(null)
  const reduce = typeof window !== 'undefined' &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches
  const idle = reduce ? 0 : speed

  const count = lowQuality ? 8 : 16
  const ringSeg = lowQuality ? 48 : 120
  const detail = lowQuality ? 0 : 1
  const tmp = useMemo(() => new THREE.Object3D(), [])
  const orbits = useMemo(() => Array.from({ length: count }, (_, i) => ({
    r: 1.9 + (i % 3) * 0.55, a: (i / count) * Math.PI * 2, s: 0.5 + (i % 4) * 0.22,
    tilt: (i % 3) * 0.5, size: 0.06 + (i % 3) * 0.03,
  })), [count])
  const t = useRef(0)

  useFrame((state, delta) => {
    if (idle > 0) t.current += delta
    // Pointer parallax (always; user-initiated). state.pointer is -1..1.
    const p = parallax.current
    if (p) {
      const tx = state.pointer.y * 0.35, ty = state.pointer.x * 0.5
      p.rotation.x += (tx - p.rotation.x) * Math.min(1, delta * 2.5)
      p.rotation.y += (ty - p.rotation.y) * Math.min(1, delta * 2.5)
    }
    if (spin.current && idle > 0) spin.current.rotation.y = t.current * idle
    const im = inst.current
    if (im) {
      for (let i = 0; i < orbits.length; i++) {
        const o = orbits[i]
        const ang = o.a + t.current * idle * o.s * 2
        tmp.position.set(Math.cos(ang) * o.r, Math.sin(ang) * o.r * 0.42,
          Math.sin(ang + o.tilt) * o.r * 0.5)
        tmp.scale.setScalar(o.size)
        tmp.updateMatrix()
        im.setMatrixAt(i, tmp.matrix)
      }
      im.instanceMatrix.needsUpdate = true
    }
  })

  return (
    <group ref={parallax}>
      <group ref={spin}>
        {/* faceted metallic core */}
        <mesh>
          <icosahedronGeometry args={[1.15, detail]} />
          <meshStandardMaterial color={accent} metalness={0.85} roughness={0.26} flatShading />
        </mesh>
        {/* three tilted orbital rings */}
        {[0, 1, 2].map((i) => (
          <mesh key={i} rotation={[1.1 + i * 0.5, i * 0.7, i * 0.4]}>
            <torusGeometry args={[1.9 + i * 0.5, 0.045 - i * 0.008, 16, ringSeg]} />
            <meshStandardMaterial color={accent} metalness={0.95} roughness={0.18} />
          </mesh>
        ))}
        {/* instanced orbiting bodies */}
        <instancedMesh ref={inst} args={[undefined, undefined, count]}>
          <sphereGeometry args={[1, lowQuality ? 10 : 16, lowQuality ? 10 : 16]} />
          <meshStandardMaterial color="#F3F1EB" metalness={0.5} roughness={0.35} />
        </instancedMesh>
      </group>
    </group>
  )
}

export function OrbitalScene({ accent = '#C2692E', motion = 'calm' }:
  { accent?: string; motion?: MotionPreset }) {
  const [webgl] = useState(() => (typeof document !== 'undefined' ? detectWebGL() : true))
  const [active, setActive] = useState(true)
  const lowQuality = typeof window !== 'undefined' && window.innerWidth < 768
  const hostRef = useRef<HTMLDivElement>(null)

  // Offscreen render suspension: only run the frameloop while the canvas is on screen.
  useEffect(() => {
    const el = hostRef.current
    if (!el || typeof IntersectionObserver === 'undefined') return
    const io = new IntersectionObserver(([e]) => setActive(e.isIntersecting), { threshold: 0.05 })
    io.observe(el)
    return () => io.disconnect()
  }, [])

  const box: CSSProperties = {
    width: '100%', aspectRatio: '1 / 1', minHeight: 280, borderRadius: 4, overflow: 'hidden',
    background: 'radial-gradient(120% 120% at 70% 20%, '
      + 'color-mix(in srgb, var(--lf-ink-0) 18%, var(--lf-surface-0)), '
      + 'color-mix(in srgb, var(--lf-ink-0) 72%, var(--lf-surface-0)))',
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
    <div ref={hostRef} style={box}>
      <Canvas dpr={lowQuality ? [1, 1.5] : [1, 2]} frameloop={active ? 'always' : 'never'}
        camera={{ position: [0, 0.4, 5.2], fov: 42 }} style={{ width: '100%', height: '100%' }}>
        <ambientLight intensity={0.4} />
        <directionalLight position={[4, 5, 3]} intensity={1.35} color="#FFF3E6" />
        <directionalLight position={[-5, -2, -3]} intensity={0.6} color="#9FC6FF" />
        <pointLight position={[0, 0, 3]} intensity={18} distance={12} color={accent} />
        <Sculpture accent={accent} speed={SPEED[motion]} lowQuality={lowQuality} />
      </Canvas>
    </div>
  )
}
