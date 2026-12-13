// =============================================================================================
// LocalForge V3/V4 PageSpec — AUTHORED BY CLAUDE (Opus 4.8 / 5.5), NOT the local model.
// A complete multi-section website is an ordered list of typed, independently-editable SectionSpecs
// plus global design tokens, nav and footer. The local model fills this (schema-constrained + validated
// in slice 5); deterministic code assembles the Claude-authored section renderers (the registry).
// Sections carry their own `id` so one can be regenerated/refined without touching the others.
// =============================================================================================
import type { Palette, DisplayFamily, MotionPreset, SceneSpec, MetaItem } from './types'
import type { Direction } from './directions'
export type { Direction } from './directions'
export type { SceneSpec } from './types'

export type Density = 'compact' | 'comfortable' | 'spacious'
export type SectionBackground = 'surface' | 'panel' | 'tint' | 'ink'
export type Align = 'left' | 'center'

export interface GlobalTokens {
  palette: Palette
  display: DisplayFamily
  density: Density
  direction?: Direction     // V4 art-direction system (fonts, scale, radius, compositions)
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
  // V4 adds full-bleed cinematic, monumental (oversized type + inset scene) and asymmetric offset.
  layout: 'split-right' | 'split-left' | 'editorial-centered' | 'fullbleed' | 'monumental' | 'offset'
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
  variant?: 'cards' | 'bento' | 'index'
}
export interface CtaConfig {
  title: string
  body?: string
  cta: LinkItem
  align: Align
  variant?: 'banner' | 'split' | 'monumental'
}

export interface EditorialConfig {
  kicker?: string
  title: string
  body: string[]          // one or more paragraphs
  pullquote?: string
  align: Align
  variant?: 'column' | 'statement'
}

export type ShowcaseVisualKind = 'signal' | 'bars' | 'nodes' | 'interface' | 'architecture' | 'assembly'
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
  variant?: 'alternating' | 'cinematic' | 'gallery'
}

export interface ProcessStep { title: string; body: string }
export interface ProcessConfig {
  eyebrow?: string
  title: string
  orientation: 'vertical' | 'horizontal'
  steps: ProcessStep[]
  variant?: 'list' | 'timeline'
}

export interface MetricItem { value: string; label: string }
export interface MetricsConfig {
  eyebrow?: string
  title?: string
  columns: 2 | 3 | 4
  items: MetricItem[]
  variant?: 'row' | 'ruled'
  exampleData?: boolean   // application pages: figures are illustrative, rendered with a label
}

export interface SceneSectionConfig {
  eyebrow?: string
  title?: string
  caption?: string
  scene: SceneSpec
  variant?: 'framed' | 'fullbleed'
}

// ---- V4 functional interface sections (interactive; data is EXAMPLE data unless an engineer wires an API) ----
export interface DataColumn { key: string; label: string; kind?: 'text' | 'number' | 'status' }
export interface DataTableConfig {
  eyebrow?: string
  title: string
  intro?: string
  columns: DataColumn[]
  rows: Record<string, string>[]
  searchable: boolean
  exampleData: boolean     // true => rendered with an explicit EXAMPLE DATA label
}
export interface FormField {
  name: string
  label: string
  type: 'text' | 'email' | 'number' | 'select' | 'textarea'
  required?: boolean
  options?: string[]
  placeholder?: string
}
export interface FormConfig {
  eyebrow?: string
  title: string
  intro?: string
  fields: FormField[]
  submitLabel: string
  // No backend is connected by default: submit validates locally and says so. Engineers set `action`.
  action?: string
}

export type SectionType =
  | 'hero' | 'feature-grid' | 'cta' | 'editorial' | 'showcase' | 'process' | 'metrics' | 'scene'
  | 'data-table' | 'form'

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
