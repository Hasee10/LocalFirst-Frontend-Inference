// AUTHORED BY CLAUDE (Opus 5.5). Shared WebGL host for every scene family (V4).
// One place implements the non-negotiables so each scene only describes geometry:
//  - synchronous WebGL detection + an accessible static fallback
//  - prefers-reduced-motion (autonomous motion off; user-driven pointer/scroll stays)
//  - adaptive quality: low tier on small screens / few cores, runtime DPR drop if FPS < ~40, then
//    on-demand rendering if still < ~20 FPS (measured capability, not user-agent guessing)
//  - offscreen suspension (IntersectionObserver -> frameloop 'never')
//  - scroll progress of the host through the viewport (0..1) in a ref (no React re-renders)
//  - theme colors read from the page's CSS variables, so scenes match the art direction
//  - 'bare' mode: transparent, fills its parent (full-bleed heroes) instead of a boxed card
// R3F disposes geometries/materials it created when the Canvas unmounts (resource cleanup).
import { useEffect, useRef, useState } from 'react'
import type { CSSProperties, ReactNode, MutableRefObject } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import type { SceneLighting, SceneMaterial } from '../types'

export interface SceneTheme { surface: string; ink: string; accent: string }
export interface SceneCtx {
  lowQuality: boolean
  reduce: boolean
  scroll: MutableRefObject<number>
  theme: SceneTheme
}

function detectWebGL(): boolean {
  try {
    const c = document.createElement('canvas')
    return !!(c.getContext('webgl2') || c.getContext('webgl') || c.getContext('experimental-webgl'))
  } catch { return false }
}

/** Adaptive quality: drop the device-pixel-ratio once if the first ~90 frames average below ~40 FPS; if a
 * second window (~60 frames) at DPR 1 is still below ~20 FPS, the device cannot animate this scene
 * smoothly, so switch to on-demand rendering (onLowPower). The scene stays visible and still responds
 * to pointer/scroll, but no longer burns the main thread every frame (protects interaction latency). */
function AdaptiveQuality({ onLowPower }: { onLowPower: () => void }) {
  const setDpr = useThree((s) => s.setDpr)
  const acc = useRef({ n: 0, t: 0, phase: 0 })
  useFrame((_, dt) => {
    const a = acc.current
    if (a.phase > 1) return
    a.n += 1; a.t += dt
    const need = a.phase === 0 ? 90 : 60
    if (a.n < need) return
    const fps = a.n / a.t
    if (a.phase === 0) {
      if (fps < 40) { setDpr(1); a.phase = 1 } else a.phase = 2
    } else {
      if (fps < 20) onLowPower()
      a.phase = 2
    }
    a.n = 0; a.t = 0
  })
  return null
}

/** In on-demand mode, render a frame whenever the visitor moves the pointer or scrolls. */
function DemandDriver({ host }: { host: HTMLElement | null }) {
  const invalidate = useThree((s) => s.invalidate)
  useEffect(() => {
    const kick = () => { for (let i = 0; i < 8; i++) invalidate() }
    host?.addEventListener('pointermove', kick)
    window.addEventListener('scroll', kick, { passive: true })
    kick()
    return () => { host?.removeEventListener('pointermove', kick); window.removeEventListener('scroll', kick) }
  }, [host, invalidate])
  return null
}

export function materialProps(m: SceneMaterial | undefined) {
  switch (m) {
    case 'matte': return { metalness: 0.05, roughness: 0.86 }
    case 'satin': return { metalness: 0.55, roughness: 0.4 }
    case 'ceramic': return { metalness: 0.0, roughness: 0.28 }
    default: return { metalness: 0.9, roughness: 0.22 }
  }
}

export function Lights({ lighting = 'studio', accent }: { lighting?: SceneLighting; accent: string }) {
  if (lighting === 'noir') {
    return (<>
      <ambientLight intensity={0.12} />
      <directionalLight position={[-4, 6, 2]} intensity={2.2} color="#F4F1EA" />
      <pointLight position={[3, -1, 3]} intensity={14} distance={10} color={accent} />
    </>)
  }
  if (lighting === 'dusk') {
    return (<>
      <ambientLight intensity={0.3} color="#FFE7D1" />
      <directionalLight position={[6, 2.5, 4]} intensity={1.6} color="#FFB980" />
      <directionalLight position={[-5, 3, -4]} intensity={0.7} color="#8FB4FF" />
      <pointLight position={[0, 1, 3]} intensity={10} distance={12} color={accent} />
    </>)
  }
  return (<>
    <ambientLight intensity={0.42} />
    <directionalLight position={[4, 5, 3]} intensity={1.35} color="#FFF3E6" />
    <directionalLight position={[-5, -2, -3]} intensity={0.6} color="#9FC6FF" />
    <pointLight position={[0, 0, 3]} intensity={16} distance={12} color={accent} />
  </>)
}

export interface SceneHostProps {
  label: string
  accent: string
  bare?: boolean
  aspect?: string
  camera: { position: [number, number, number]; fov: number }
  children: (ctx: SceneCtx) => ReactNode
}

export function SceneHost({ label, accent, bare = false, aspect = '1 / 1', camera, children }: SceneHostProps) {
  const [webgl] = useState(() => (typeof document !== 'undefined' ? detectWebGL() : true))
  const [active, setActive] = useState(true)
  const [lowPower, setLowPower] = useState(false)
  const hostRef = useRef<HTMLDivElement>(null)
  const scroll = useRef(0)
  const [theme, setTheme] = useState<SceneTheme>({ surface: '#F3F1EB', ink: '#141210', accent })
  const reduce = typeof window !== 'undefined' &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches
  const lowQuality = typeof window !== 'undefined' &&
    (window.innerWidth < 768 || (navigator.hardwareConcurrency || 8) <= 2)

  useEffect(() => {
    const el = hostRef.current
    if (!el) return
    const cs = getComputedStyle(el)
    const v = (n: string, d: string) => cs.getPropertyValue(n).trim() || d
    // Dark bands (ink/panel sections) set --lf-scene-bg/fg so fog + ground match the band, not the page.
    setTheme({ surface: v('--lf-scene-bg', v('--lf-surface-0', '#F3F1EB')),
      ink: v('--lf-scene-fg', v('--lf-ink-0', '#141210')), accent })
    let io: IntersectionObserver | undefined
    if (typeof IntersectionObserver !== 'undefined') {
      io = new IntersectionObserver(([e]) => setActive(e.isIntersecting), { threshold: 0.02 })
      io.observe(el)
    }
    let raf = 0
    const onScroll = () => {
      if (raf) return
      raf = requestAnimationFrame(() => {
        raf = 0
        const r = el.getBoundingClientRect()
        const vh = window.innerHeight || 1
        // 0 when the host's top enters the bottom of the viewport, 1 when its bottom leaves the top.
        scroll.current = Math.min(1, Math.max(0, (vh - r.top) / (vh + r.height)))
      })
    }
    onScroll()
    window.addEventListener('scroll', onScroll, { passive: true })
    return () => { io?.disconnect(); window.removeEventListener('scroll', onScroll); if (raf) cancelAnimationFrame(raf) }
  }, [accent])

  const box: CSSProperties = bare
    ? { position: 'absolute', inset: 0, width: '100%', height: '100%' }
    : {
        width: '100%', aspectRatio: aspect, minHeight: 280, borderRadius: 'var(--lf-radius)', overflow: 'hidden',
        background: 'radial-gradient(120% 120% at 70% 20%, '
          + 'color-mix(in srgb, var(--lf-ink-0) 16%, var(--lf-surface-0)), '
          + 'color-mix(in srgb, var(--lf-ink-0) 70%, var(--lf-surface-0)))',
      }
  if (!webgl) {
    return (
      <div role="img" aria-label={label} style={{ ...box, display: 'grid', placeItems: 'center', padding: 16,
        background: bare ? 'transparent' : box.background }}>
        {!bare && <p style={{ margin: 0, fontFamily: 'var(--lf-text)', color: 'var(--lf-muted)', textAlign: 'center' }}>
          Interactive 3D is unavailable because this browser does not support WebGL.
        </p>}
      </div>
    )
  }
  return (
    <div ref={hostRef} role="img" aria-label={label} style={box} data-lf-scene="" data-lf-lowpower={lowPower ? '' : undefined}>
      <Canvas aria-hidden="true" dpr={lowQuality ? [1, 1.5] : [1, 2]}
        frameloop={!active ? 'never' : lowPower ? 'demand' : 'always'}
        gl={{ antialias: !lowQuality, alpha: true, powerPreference: 'high-performance' }}
        camera={camera} style={{ width: '100%', height: '100%' }}>
        <AdaptiveQuality onLowPower={() => setLowPower(true)} />
        {lowPower && <DemandDriver host={hostRef.current} />}
        {children({ lowQuality, reduce, scroll, theme })}
      </Canvas>
    </div>
  )
}

/** Smoothly follow pointer (-1..1) for parallax; shared by scenes. */
export function usePointerFollow(strength = [0.35, 0.5]) {
  return (state: { pointer: { x: number; y: number } }, obj: { rotation: { x: number; y: number } }, dt: number) => {
    const tx = state.pointer.y * strength[0], ty = state.pointer.x * strength[1]
    obj.rotation.x += (tx - obj.rotation.x) * Math.min(1, dt * 2.5)
    obj.rotation.y += (ty - obj.rotation.y) * Math.min(1, dt * 2.5)
  }
}
