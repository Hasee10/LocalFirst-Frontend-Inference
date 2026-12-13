// =============================================================================================
// LocalForge V3 PageSpec — AUTHORED BY CLAUDE (Opus 4.8), NOT the local model.
// A complete multi-section website is an ordered list of typed, independently-editable SectionSpecs
// plus global design tokens, nav and footer. The local model fills this (schema-constrained + validated
// in slice 5); deterministic code assembles the Claude-authored section renderers (the registry).
// Sections carry their own `id` so one can be regenerated/refined without touching the others.
// =============================================================================================
import type { Palette, DisplayFamily, MotionPreset, SceneSpec, MetaItem } from './types'
export type { SceneSpec } from './types'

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

export interface EditorialConfig {
  kicker?: string
  title: string
  body: string[]          // one or more paragraphs
  pullquote?: string
  align: Align
}

export type ShowcaseVisualKind = 'signal' | 'bars' | 'nodes'
export interface ShowcaseItem {
  tag?: string
  title: string
  body: string
  visual?: ShowcaseVisualKind   // which verified example-data visual to render (default cycles)
  image?: string                // OR an engineer-supplied image URL/path (overrides visual)
  imageAlt?: string
}
export interface ShowcaseConfig {
  eyebrow?: string
  title?: string
  alternate: boolean       // alternate the visual side row-to-row
  items: ShowcaseItem[]
}

export interface ProcessStep { title: string; body: string }
export interface ProcessConfig {
  eyebrow?: string
  title: string
  orientation: 'vertical' | 'horizontal'
  steps: ProcessStep[]
}

export interface MetricItem { value: string; label: string }
export interface MetricsConfig {
  eyebrow?: string
  title?: string
  columns: 2 | 3 | 4
  items: MetricItem[]
}

export interface SceneSectionConfig {
  eyebrow?: string
  title?: string
  caption?: string
  scene: SceneSpec
}

export type SectionType =
  | 'hero' | 'feature-grid' | 'cta' | 'editorial' | 'showcase' | 'process' | 'metrics' | 'scene'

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
