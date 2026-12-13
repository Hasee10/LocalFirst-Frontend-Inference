// AUTHORED BY CLAUDE (Opus 5.5). Scene family 3 — sculptural / architectural procedural field.
// A deterministic field of instanced columns (heights from smooth value-noise, carved by a radial
// plaza) surrounds a single accent monolith slab. Low architectural camera, slow light sweep, depth fog
// matched to the page surface so the scene dissolves into the layout (no boxed "object in a card").
// Scroll raises the field (construction metaphor); pointer orbits the camera subtly. Reduced-motion
// disables the autonomous light sweep; user-driven scroll/pointer stays.
import { useMemo, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import * as THREE from 'three'
import type { MotionPreset, SceneMaterial, SceneLighting, SceneFraming, SceneInteraction } from '../types'
import { SceneHost, materialProps } from './SceneHost'
import type { SceneCtx } from './SceneHost'

const SWEEP: Record<MotionPreset, number> = { none: 0, calm: 0.12, lively: 0.3 }

function hash(x: number, z: number) {
  const s = Math.sin(x * 127.1 + z * 311.7) * 43758.5453
  return s - Math.floor(s)
}
function noise(x: number, z: number) {       // smooth 2D value noise, deterministic
  const xi = Math.floor(x), zi = Math.floor(z), xf = x - xi, zf = z - zi
  const u = xf * xf * (3 - 2 * xf), v = zf * zf * (3 - 2 * zf)
  const a = hash(xi, zi), b = hash(xi + 1, zi), c = hash(xi, zi + 1), d = hash(xi + 1, zi + 1)
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v
}

function Field({ ctx, accent, motion, material, lighting, interaction }:
  { ctx: SceneCtx; accent: string; motion: MotionPreset; material?: SceneMaterial;
    lighting?: SceneLighting; interaction: SceneInteraction }) {
  const n = ctx.lowQuality ? 11 : 17
  const gap = 0.46
  const inst = useRef<THREE.InstancedMesh>(null)
  const key = useRef<THREE.DirectionalLight>(null)
  const rise = useRef(0.55)
  const tSweep = useRef(0)
  const tmp = useMemo(() => new THREE.Object3D(), [])
  const { camera, scene } = useThree()
  const mp = materialProps(material ?? 'matte')

  const cols = useMemo(() => {
    const out: { x: number; z: number; h: number }[] = []
    for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
      const x = (i - (n - 1) / 2) * gap, z = (j - (n - 1) / 2) * gap
      const r = Math.hypot(x, z)
      if (r < 0.75) continue                       // plaza around the monolith
      const h = 0.15 + Math.pow(noise(i * 0.35, j * 0.35), 2.2) * 2.1 * Math.min(1, (r - 0.6) / 1.6)
      out.push({ x, z, h })
    }
    return out
  }, [n])

  useMemo(() => {
    scene.fog = new THREE.Fog(new THREE.Color(ctx.theme.surface), 6, 15)
  }, [scene, ctx.theme.surface])

  useFrame((state, dt) => {
    const useScroll = interaction !== 'pointer'
    const usePointer = interaction !== 'scroll'
    const target = useScroll ? 0.55 + 0.45 * Math.min(1, ctx.scroll.current * 1.6) : 1
    rise.current += (target - rise.current) * Math.min(1, dt * 2.2)
    const im = inst.current
    if (im) {
      cols.forEach((c, i) => {
        const h = c.h * rise.current
        tmp.position.set(c.x, h / 2, c.z); tmp.scale.set(0.34, h, 0.34); tmp.updateMatrix()
        im.setMatrixAt(i, tmp.matrix)
      })
      im.instanceMatrix.needsUpdate = true
    }
    if (!ctx.reduce) tSweep.current += dt * SWEEP[motion]
    if (key.current) {
      const a = 0.9 + tSweep.current
      key.current.position.set(Math.cos(a) * 6, 5, Math.sin(a) * 6)
    }
    const px = usePointer ? state.pointer.x : 0, py = usePointer ? state.pointer.y : 0
    camera.position.x += (px * 1.4 - camera.position.x) * Math.min(1, dt * 1.8)
    camera.position.y += (1.6 + py * 0.5 - camera.position.y) * Math.min(1, dt * 1.8)
    camera.lookAt(0, 0.9, 0)
  })

  const keyColor = lighting === 'dusk' ? '#FFC79A' : lighting === 'noir' ? '#F2F0EA' : '#FFF6EC'
  return (
    <group>
      <ambientLight intensity={lighting === 'noir' ? 0.18 : 0.45} />
      <hemisphereLight args={[ctx.theme.surface, ctx.theme.ink, 0.35]} />
      <directionalLight ref={key} intensity={lighting === 'noir' ? 2.4 : 1.6} color={keyColor} />
      <pointLight position={[0, 2.2, 1.4]} intensity={9} distance={7} color={accent} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, 0]}>
        <planeGeometry args={[30, 30]} />
        <meshStandardMaterial color={ctx.theme.surface} roughness={0.95} metalness={0} />
      </mesh>
      <instancedMesh ref={inst} args={[undefined, undefined, cols.length]}>
        <boxGeometry args={[1, 1, 1]} />
        <meshStandardMaterial color={ctx.theme.ink} {...mp} />
      </instancedMesh>
      <mesh position={[0, 1.55, 0]}>
        <boxGeometry args={[0.62, 3.1, 0.2]} />
        <meshStandardMaterial color={accent} metalness={0.85} roughness={0.25} />
      </mesh>
    </group>
  )
}

export function MonolithScene({ accent = '#C2692E', motion = 'calm', material, lighting, framing,
  interaction = 'both', bare }:
  { accent?: string; motion?: MotionPreset; material?: SceneMaterial; lighting?: SceneLighting;
    framing?: SceneFraming; interaction?: SceneInteraction; bare?: boolean }) {
  const z = framing === 'close' ? 5.6 : 7.4
  return (
    <SceneHost label="Interactive architectural field of columns around a monolith" accent={accent} bare={bare}
      aspect="4 / 3" camera={{ position: [0, 1.6, z], fov: 40 }}>
      {(ctx) => <Field ctx={ctx} accent={accent} motion={motion} material={material} lighting={lighting}
        interaction={interaction} />}
    </SceneHost>
  )
}
