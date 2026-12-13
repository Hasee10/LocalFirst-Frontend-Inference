// AUTHORED BY CLAUDE (Opus 4.8; V4 refactor by Opus 5.5). The verified metallic orbital sculpture —
// faceted core, three tilted rings, instanced orbiting bodies — now hosted by SceneHost (fallback,
// reduced-motion, adaptive DPR, offscreen suspension, cleanup) and configurable in material, lighting
// and framing. Pointer parallax is user-initiated (kept under reduced-motion); autonomous orbit is not.
import { useRef, useMemo } from 'react'
import { useFrame } from '@react-three/fiber'
import * as THREE from 'three'
import type { MotionPreset, SceneMaterial, SceneLighting, SceneFraming } from './types'
import { SceneHost, Lights, materialProps, usePointerFollow } from './scenes/SceneHost'

const SPEED: Record<MotionPreset, number> = { none: 0, calm: 0.18, lively: 0.4 }

function Sculpture({ accent, speed, lowQuality, material }:
  { accent: string; speed: number; lowQuality: boolean; material?: SceneMaterial }) {
  const parallax = useRef<THREE.Group>(null)
  const spin = useRef<THREE.Group>(null)
  const inst = useRef<THREE.InstancedMesh>(null)
  const follow = usePointerFollow()
  const count = lowQuality ? 8 : 16
  const ringSeg = lowQuality ? 48 : 120
  const detail = lowQuality ? 0 : 1
  const tmp = useMemo(() => new THREE.Object3D(), [])
  const orbits = useMemo(() => Array.from({ length: count }, (_, i) => ({
    r: 1.9 + (i % 3) * 0.55, a: (i / count) * Math.PI * 2, s: 0.5 + (i % 4) * 0.22,
    tilt: (i % 3) * 0.5, size: 0.06 + (i % 3) * 0.03,
  })), [count])
  const t = useRef(0)
  const mp = materialProps(material)

  useFrame((state, delta) => {
    if (speed > 0) t.current += delta
    if (parallax.current) follow(state, parallax.current, delta)
    if (spin.current && speed > 0) spin.current.rotation.y = t.current * speed
    const im = inst.current
    if (im) {
      for (let i = 0; i < orbits.length; i++) {
        const o = orbits[i]
        const ang = o.a + t.current * speed * o.s * 2
        tmp.position.set(Math.cos(ang) * o.r, Math.sin(ang) * o.r * 0.42, Math.sin(ang + o.tilt) * o.r * 0.5)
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
        <mesh>
          <icosahedronGeometry args={[1.15, detail]} />
          <meshStandardMaterial color={accent} metalness={mp.metalness * 0.95} roughness={mp.roughness + 0.04} flatShading />
        </mesh>
        {[0, 1, 2].map((i) => (
          <mesh key={i} rotation={[1.1 + i * 0.5, i * 0.7, i * 0.4]}>
            <torusGeometry args={[1.9 + i * 0.5, 0.045 - i * 0.008, 16, ringSeg]} />
            <meshStandardMaterial color={accent} metalness={mp.metalness} roughness={Math.max(0.1, mp.roughness - 0.04)} />
          </mesh>
        ))}
        <instancedMesh ref={inst} args={[undefined, undefined, count]}>
          <sphereGeometry args={[1, lowQuality ? 10 : 16, lowQuality ? 10 : 16]} />
          <meshStandardMaterial color="#F3F1EB" metalness={0.5} roughness={0.35} />
        </instancedMesh>
      </group>
    </group>
  )
}

export function OrbitalScene({ accent = '#C2692E', motion = 'calm', material, lighting, framing, bare }:
  { accent?: string; motion?: MotionPreset; material?: SceneMaterial; lighting?: SceneLighting;
    framing?: SceneFraming; bare?: boolean }) {
  const z = framing === 'wide' ? 7.2 : 5.2
  return (
    <SceneHost label="Interactive 3D orbital sculpture" accent={accent} bare={bare}
      camera={{ position: [0, 0.4, z], fov: 42 }}>
      {({ lowQuality, reduce }) => (<>
        <Lights lighting={lighting} accent={accent} />
        <Sculpture accent={accent} speed={reduce ? 0 : SPEED[motion]} lowQuality={lowQuality} material={material} />
      </>)}
    </SceneHost>
  )
}
