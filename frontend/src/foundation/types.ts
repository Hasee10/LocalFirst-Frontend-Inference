// =============================================================================================
// LocalForge foundation — AUTHORED BY CLAUDE (Opus 4.8), NOT the local model.
// The reusable spec contract the COMPOSE mode fills. The local model emits a HeroSpec (schema-
// constrained + independently validated); deterministic code assembles these verified primitives.
// Clearly attributed per AGENTS.md so it is never misrepresented as local-model-generated.
// =============================================================================================

export type LayoutVariant = 'split-right' | 'split-left' | 'editorial-centered'
export type MotionPreset = 'none' | 'calm' | 'lively'
export type Geometry = 'icosahedron' | 'torusKnot' | 'octahedron' | 'sphere' | 'box'
export type DisplayFamily = 'grotesk' | 'serif' | 'mono'

/** A palette whose pairings are contrast-checked by the assembler (AA) before anything renders. */
export interface Palette {
  surface: string    // page background
  ink: string        // primary text on surface
  muted: string      // secondary text on surface
  accent: string     // CTA / emphasis background
  accentInk: string  // text on accent
  panel: string      // technical-metadata panel background
  panelInk: string   // text on panel
}

export type SceneKind = 'primitive' | 'orbital' | 'assembly' | 'monolith'
export type SceneMaterial = 'metal' | 'satin' | 'matte' | 'ceramic'
export type SceneLighting = 'studio' | 'dusk' | 'noir'
export type SceneFraming = 'close' | 'wide'
export type SceneInteraction = 'pointer' | 'scroll' | 'both'

export interface SceneSpec {
  enabled: boolean
  // 'orbital' = metallic orbital sculpture; 'assembly' = layered/exploded industrial assembly;
  // 'monolith' = procedural architectural field; 'primitive' = single configurable mesh (legacy).
  kind?: SceneKind
  geometry: Geometry               // used by the 'primitive' scene
  color: string
  wireframe?: boolean
  motion: MotionPreset
  material?: SceneMaterial
  lighting?: SceneLighting
  framing?: SceneFraming
  interaction?: SceneInteraction
}

export interface MetaItem { k: string; v: string }

export interface HeroSpec {
  brand: string
  eyebrow: string
  title: string
  lede: string
  cta: { label: string; href: string }
  secondary?: { label: string; href: string }
  meta: { label: string; items: MetaItem[] }
  palette: Palette
  display: DisplayFamily
  layout: LayoutVariant
  motion: MotionPreset
  scene: SceneSpec
}

export const GEOMETRIES: Geometry[] = ['icosahedron', 'torusKnot', 'octahedron', 'sphere', 'box']
export const LAYOUTS: LayoutVariant[] = ['split-right', 'split-left', 'editorial-centered']
export const MOTIONS: MotionPreset[] = ['none', 'calm', 'lively']
export const DISPLAYS: DisplayFamily[] = ['grotesk', 'serif', 'mono']
