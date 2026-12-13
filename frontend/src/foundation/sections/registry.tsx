// AUTHORED BY CLAUDE (Opus 4.8). The section renderer registry — the extension point for the team.
// Engineers add their own verified section renderers with registerSection(type, Component); the COMPOSE
// validator (slice 5) only permits section types present here, so unreviewed components never render.
import type { ComponentType } from 'react'
import { HeroSection } from './HeroSection'
import { FeatureGrid } from './FeatureGrid'
import { CtaSection } from './CtaSection'
import { Editorial, Showcase, Process, Metrics, SceneSection } from './content'
import { DataTable, FormSection } from './interface'

export type SectionRenderer = ComponentType<{ config: any }>

export const SECTION_RENDERERS: Record<string, SectionRenderer> = {
  'hero': HeroSection as SectionRenderer,
  'feature-grid': FeatureGrid as SectionRenderer,
  'cta': CtaSection as SectionRenderer,
  'editorial': Editorial as SectionRenderer,
  'showcase': Showcase as SectionRenderer,
  'process': Process as SectionRenderer,
  'metrics': Metrics as SectionRenderer,
  'scene': SceneSection as SectionRenderer,
  'data-table': DataTable as SectionRenderer,
  'form': FormSection as SectionRenderer,
}

export function registerSection(type: string, renderer: SectionRenderer): void {
  SECTION_RENDERERS[type] = renderer
}

export function knownSectionTypes(): string[] {
  return Object.keys(SECTION_RENDERERS)
}
