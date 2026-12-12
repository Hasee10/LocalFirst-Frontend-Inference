// =============================================================================================
// LocalForge V3 PageSpec — AUTHORED BY CLAUDE (Opus 4.8), NOT the local model.
// A complete multi-section website is an ordered list of typed, independently-editable SectionSpecs
// plus global design tokens, nav and footer. The local model fills this (schema-constrained + validated
// in slice 5); deterministic code assembles the Claude-authored section renderers (the registry).
// Sections carry their own `id` so one can be regenerated/refined without touching the others.
// =============================================================================================
import type { Palette, DisplayFamily, MotionPreset, SceneSpec, MetaItem } from './types'

export type Density = 'compact' | 'comfortable' | 'spacious'
export type SectionBackground = 'surface' | 'panel' | 'tint' | 'ink'
export type Align = 'left' | 'center'

export interface GlobalTokens {
  palette: Palette
  display: DisplayFamily
  density: Density
}

export interface LinkItem { label: string; href: string }
export interface NavSpec { links: LinkItem[]; cta?: LinkItem }
export interface FooterGroup { title: string; links: LinkItem[] }
export interface FooterSpec { blurb?: string; groups?: FooterGroup[]; copyright?: string }

// ---- per-section configs (each supports meaningful configurable variation, not a rigid template) ----
export interface HeroConfig {
  eyebrow?: string
  title: string
  lede?: string
  cta?: LinkItem
  secondary?: LinkItem
  meta?: { label: string; items: MetaItem[] }
  layout: 'split-right' | 'split-left' | 'editorial-centered'
  motion?: MotionPreset
  scene?: SceneSpec
}
export interface FeatureItem { title: string; body: string }
export interface FeatureGridConfig {
  eyebrow?: string
  title: string
  intro?: string
  columns: 2 | 3
  align: Align
  items: FeatureItem[]
}
export interface CtaConfig {
  title: string
  body?: string
  cta: LinkItem
  align: Align
}

// Section types grow via the registry (slice 3 adds editorial / showcase / process / metrics / 3d).
export type SectionType = 'hero' | 'feature-grid' | 'cta'

export interface Section {
  id: string
  type: SectionType
  background?: SectionBackground
  config: HeroConfig | FeatureGridConfig | CtaConfig | Record<string, unknown>
}

export interface PageSpec {
  brand: string
  tokens: GlobalTokens
  nav: NavSpec
  sections: Section[]
  footer: FooterSpec
}
