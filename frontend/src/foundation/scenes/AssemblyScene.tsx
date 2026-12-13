// AUTHORED BY CLAUDE (Opus 5.5). Scene family 2 — interactive layered / exploded industrial assembly.
// A product is built from stacked functional layers (base chassis, circuit plate with instanced
// components, housing ring, core, pin array, cap). Layers separate ("explode") as the visitor scrolls
// the scene through the viewport and while the pointer hovers it, revealing the internal structure;
// accent edge lines give a precise engineering-drawing read. Idle drift is disabled under
// prefers-reduced-motion; scroll/pointer explode stays because it is user-driven.
import { useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import * as THREE from 'three'
import type { MotionPreset, SceneMaterial, SceneLighting, SceneFraming, SceneInteraction } from '../types'
import { SceneHost, Lights, materialProps, usePointerFollow } from './SceneHost'
import type { SceneCtx } from './SceneHost'

const DRIFT: Record<MotionPreset, number> = { none: 0, calm: 0.12, lively: 0.28 }

function mixHex(a: string, b: string, t: number): string {
  const p = (h: string, i: number) => parseInt(h.slice(1 + i * 2, 3 + i * 2), 16)
  if (!/^#[0-9a-fA-F]{6}$/.test(a) || !/^#[0-9a-fA-F]{6}$/.test(b)) return a
  return '#' + [0, 1, 2].map((i) => Math.round(p(a, i) * t + p(b, i) * (1 - t)).toString(16).padStart(2, '0')).join('')
}

function Edges({ geo, color, opacity = 0.75 }: { geo: THREE.BufferGeometry; color: string; opacity?: number }) {
  const edges = useMemo(() => new THREE.EdgesGeometry(geo, 25), [geo])
  return (
    <lineSegments geometry={edges}>
      <lineBasicMaterial color={color} transparent opacity={opacity} />
    </lineSegments>
  )
}

function Assembly({ ctx, accent, motion, material, interaction }:
  { ctx: SceneCtx; accent: string; motion: MotionPreset; material?: SceneMaterial; interaction: SceneInteraction }) {
  const root = useRef<THREE.Group>(null)
  const layers = useRef<(THREE.Group | null)[]>([])
  const hover = useRef(0)
  const explode = useRef(0)
  const breath = useRef(0)
  const follow = usePointerFollow([0.18, 0.45])
  const mp = materialProps(material)
  // Part colours must contrast with the band the scene sits on (dark OR light): parts tinted with the band
  // colour, or fully metallic with no environment to reflect, vanish on dark bands (KESTREL release gate).
  const body = ctx.theme.ink
  const light = mixHex(ctx.theme.ink, ctx.theme.surface, 0.62)
  const shell = { metalness: Math.min(mp.metalness, 0.45), roughness: Math.max(mp.roughness, 0.35) }
  const chipCount = ctx.lowQuality ? 10 : 22
  const pinCount = ctx.lowQuality ? 16 : 36

  const geos = useMemo(() => ({
    base: new THREE.BoxGeometry(3.2, 0.16, 2.2),
    plate: new THREE.BoxGeometry(2.8, 0.06, 1.9),
    ring: new THREE.CylinderGeometry(1.05, 1.05, 0.34, ctx.lowQuality ? 32 : 64, 1, true),
    core: new THREE.CylinderGeometry(0.62, 0.62, 0.5, ctx.lowQuality ? 24 : 48),
    cap: new THREE.CylinderGeometry(1.12, 1.12, 0.08, ctx.lowQuality ? 32 : 64),
    chip: new THREE.BoxGeometry(1, 1, 1),
    pin: new THREE.CylinderGeometry(1, 1, 1, 8),
  }), [ctx.lowQuality])

  const tmp = useMemo(() => new THREE.Object3D(), [])
  const chipRef = useRef<THREE.InstancedMesh>(null)
  const pinRef = useRef<THREE.InstancedMesh>(null)
  const placed = useRef(false)

  // Deterministic component layout (no randomness across renders).
  const chips = useMemo(() => Array.from({ length: chipCount }, (_, i) => {
    const gx = (i % 6) - 2.5, gz = Math.floor(i / 6) - 1.5
    return { x: gx * 0.42, z: gz * 0.38, w: 0.18 + ((i * 7) % 5) * 0.05, d: 0.14 + ((i * 3) % 4) * 0.05,
             h: 0.05 + ((i * 5) % 3) * 0.03 }
  }), [chipCount])
  const pins = useMemo(() => Array.from({ length: pinCount }, (_, i) => {
    const a = (i / pinCount) * Math.PI * 2
    return { x: Math.cos(a) * 0.85, z: Math.sin(a) * 0.85 }
  }), [pinCount])

  // Rest heights and explode spread per layer (index order = stacking order).
  const REST = [0, 0.11, 0.3, 0.3, 0.6, 0.72]
  const SPREAD = [-0.45, -0.1, 0.2, 0.2, 0.6, 0.95]

  useFrame((state, dt) => {
    if (!placed.current && chipRef.current && pinRef.current) {
      chips.forEach((c, i) => {
        tmp.position.set(c.x, 0.03 + c.h / 2, c.z); tmp.scale.set(c.w, c.h, c.d); tmp.rotation.set(0, 0, 0)
        tmp.updateMatrix(); chipRef.current!.setMatrixAt(i, tmp.matrix)
      })
      pins.forEach((p, i) => {
        tmp.position.set(p.x, 0, p.z); tmp.scale.set(0.025, 0.22, 0.025); tmp.updateMatrix()
        pinRef.current!.setMatrixAt(i, tmp.matrix)
      })
      chipRef.current.instanceMatrix.needsUpdate = true
      pinRef.current.instanceMatrix.needsUpdate = true
      placed.current = true
    }
    const useScroll = interaction !== 'pointer'
    const usePointer = interaction !== 'scroll'
    // Scroll explodes most in the middle of the viewport pass; pointer hover adds separation.
    const s = useScroll ? Math.sin(Math.min(1, ctx.scroll.current * 1.25) * Math.PI) : 0.35
    // Idle "breathing" of the layers (motion allowed only): the exploded structure stays legible as
    // modular even when the visitor is not scrolling. Off under prefers-reduced-motion / motion 'none'.
    breath.current += dt
    const idle = ctx.reduce || motion === 'none' ? 0 : 0.12 * Math.sin(breath.current * 1.3)
    const target = Math.min(1, Math.max(0, Math.max(s, usePointer ? hover.current : 0) + idle))
    explode.current += (target - explode.current) * Math.min(1, dt * 3)
    layers.current.forEach((g, i) => { if (g) g.position.y = REST[i] + SPREAD[i] * explode.current * 1.4 })
    if (root.current) {
      if (usePointer) follow(state, root.current, dt)
      const drift = ctx.reduce ? 0 : DRIFT[motion]
      root.current.rotation.y += drift * dt
    }
  })

  const setL = (i: number) => (g: THREE.Group | null) => { layers.current[i] = g }
  return (
    <group ref={root} rotation={[0.42, -0.6, 0]} position={[0, -0.75, 0]}
      onPointerOver={() => { hover.current = 1 }} onPointerOut={() => { hover.current = 0 }}>
      <group ref={setL(0)}>
        <mesh geometry={geos.base}><meshStandardMaterial color={body} metalness={mp.metalness * 0.6} roughness={Math.min(1, mp.roughness + 0.2)} /></mesh>
        <Edges geo={geos.base} color={accent} />
      </group>
      <group ref={setL(1)}>
        <mesh geometry={geos.plate}><meshStandardMaterial color={accent} metalness={0.2} roughness={0.55} /></mesh>
        <instancedMesh ref={chipRef} args={[geos.chip, undefined, chipCount]}>
          <meshStandardMaterial color={body} metalness={0.4} roughness={0.5} />
        </instancedMesh>
        <Edges geo={geos.plate} color={light} opacity={0.5} />
      </group>
      <group ref={setL(2)}>
        <mesh geometry={geos.ring}><meshStandardMaterial color={light} side={THREE.DoubleSide} {...shell} /></mesh>
      </group>
      <group ref={setL(3)}>
        <mesh geometry={geos.core}><meshStandardMaterial color={accent} {...mp} /></mesh>
        <Edges geo={geos.core} color={light} opacity={0.6} />
      </group>
      <group ref={setL(4)}>
        <instancedMesh ref={pinRef} args={[geos.pin, undefined, pinCount]}>
          <meshStandardMaterial color={light} metalness={0.4} roughness={0.35} />
        </instancedMesh>
      </group>
      <group ref={setL(5)}>
        <mesh geometry={geos.cap}><meshStandardMaterial color={body} {...shell} /></mesh>
        <Edges geo={geos.cap} color={accent} />
      </group>
    </group>
  )
}

export function AssemblyScene({ accent = '#C2692E', motion = 'calm', material, lighting, framing,
  interaction = 'both', bare }:
  { accent?: string; motion?: MotionPreset; material?: SceneMaterial; lighting?: SceneLighting;
    framing?: SceneFraming; interaction?: SceneInteraction; bare?: boolean }) {
  const z = framing === 'wide' ? 8.2 : 6.2
  return (
    <SceneHost label="Interactive exploded view of a layered product assembly" accent={accent} bare={bare}
      aspect="4 / 3" camera={{ position: [0, 1.1, z], fov: 38 }}>
      {(ctx) => (<>
        <Lights lighting={lighting} accent={accent} />
        <Assembly ctx={ctx} accent={accent} motion={motion} material={material} interaction={interaction} />
      </>)}
    </SceneHost>
  )
}
