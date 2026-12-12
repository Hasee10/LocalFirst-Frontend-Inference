// AUTHORED BY CLAUDE (Opus 4.8). The design-registry metadata for every section renderer: what it is,
// when to use it, how it varies, accessibility + responsive guarantees, and provenance. DESIGN_REGISTRY.md
// is generated from this, and the COMPOSE planner is told which section types exist. Engineers extend the
// registry by adding a renderer (registerSection) and an entry here.
import type { SectionType } from '../page'

export interface RegistryEntry {
  id: SectionType | string
  use: string
  characteristics: string
  compatibleWith: string[]           // section ids that pair well before/after
  config: string                     // one-line config summary
  responsive: string
  accessibility: string
  skills: string[]                   // design-skill tags that inform this section
  provenance: string                 // authorship + license
  verification: string               // how it's verified
}

export const CATALOG: RegistryEntry[] = [
  {
    id: 'hero', use: 'Opening statement with a single strong idea and primary CTA.',
    characteristics: 'Editorial split (left/right) or centered; optional WebGL scene + technical meta panel.',
    compatibleWith: ['feature-grid', 'metrics', 'editorial', 'showcase'],
    config: 'eyebrow,title,lede,cta,secondary,meta,layout,motion,scene',
    responsive: 'Columns stack under 768px; fluid display type via clamp().',
    accessibility: 'Single h1; CTA/link are real focusable elements with a visible ring.',
    skills: ['creative-direction', 'typography-composition', 'threejs-engineering'],
    provenance: 'Claude (Opus 4.8); MIT (project).', verification: 'browser gates + decoded-pixel 3D.',
  },
  {
    id: 'feature-grid', use: 'Scannable capabilities / features (3–6).',
    characteristics: 'Hairline-ruled cells, numbered, 2 or 3 columns, left/center aligned.',
    compatibleWith: ['hero', 'process', 'cta'], config: 'eyebrow,title,intro,columns,align,items[]',
    responsive: 'auto-fit minmax grid; single column on narrow screens.',
    accessibility: 'List semantics; h2 head + h3 per item; AA text on surface/tint.',
    skills: ['responsive-layouts', 'visual-critique'], provenance: 'Claude (Opus 4.8); MIT.',
    verification: 'browser gates (contrast, overflow, keyboard).',
  },
  {
    id: 'editorial', use: 'Narrative / storytelling with an optional pull-quote.',
    characteristics: 'Measure-constrained prose, accent-ruled pullquote, left or centered.',
    compatibleWith: ['hero', 'showcase', 'metrics'], config: 'kicker,title,body[],pullquote,align',
    responsive: 'Single measured column (<=72ch); fluid quote size.',
    accessibility: 'blockquote semantics; AA body; no color-only hierarchy.',
    skills: ['typography-composition', 'creative-direction'], provenance: 'Claude (Opus 4.8); MIT.',
    verification: 'browser gates.',
  },
  {
    id: 'showcase', use: 'Product / capability showcase as alternating media+text rows.',
    characteristics: 'Optional side alternation; accent gradient media block (no external assets).',
    compatibleWith: ['hero', 'editorial', 'cta'], config: 'eyebrow,title,alternate,items[{tag,title,body}]',
    responsive: 'Rows stack; media block keeps aspect on mobile.',
    accessibility: 'article per row; decorative media aria-hidden; AA text.',
    skills: ['visual-critique', 'responsive-layouts'], provenance: 'Claude (Opus 4.8); MIT.',
    verification: 'browser gates.',
  },
  {
    id: 'process', use: 'Process or architecture steps.',
    characteristics: 'Numbered steps; vertical (ruled) or horizontal (auto-fit) orientation.',
    compatibleWith: ['feature-grid', 'metrics', 'cta'], config: 'eyebrow,title,orientation,steps[]',
    responsive: 'Horizontal collapses to stacked cards on narrow screens.',
    accessibility: 'Ordered list semantics; h3 per step; AA text.',
    skills: ['responsive-layouts'], provenance: 'Claude (Opus 4.8); MIT.', verification: 'browser gates.',
  },
  {
    id: 'metrics', use: 'Headline statistics / proof points.',
    characteristics: 'Large tabular-figure numbers over labels; 2–4 columns.',
    compatibleWith: ['hero', 'editorial', 'cta'], config: 'eyebrow,title,columns,items[{value,label}]',
    responsive: 'auto-fit grid; numbers scale with clamp().',
    accessibility: 'Description-list semantics (value as dd, label as dt); AA text.',
    skills: ['visual-critique'], provenance: 'Claude (Opus 4.8); MIT.', verification: 'browser gates.',
  },
  {
    id: 'scene', use: 'A dedicated genuine 3D moment (full-width).',
    characteristics: 'Layered metallic orbital sculpture or a configurable primitive; captioned, centered.',
    compatibleWith: ['hero', 'editorial', 'metrics', 'cta'], config: 'eyebrow,title,caption,scene{kind,color,motion}',
    responsive: 'Square canvas scales to container; adaptive quality on mobile.',
    accessibility: 'Decorative canvas; pointer parallax is user-initiated; reduced-motion stills the orbit; WebGL fallback text.',
    skills: ['threejs-engineering', 'animation-motion'], provenance: 'Claude (Opus 4.8); MIT.',
    verification: 'decoded-pixel render + animation + pointer-interaction + fallback gates (verify3d).',
  },
  {
    id: 'cta', use: 'Conversion band — one clear action.',
    characteristics: 'Row or centered; strong on an ink/panel background (tokens auto-invert).',
    compatibleWith: ['feature-grid', 'process', 'showcase', 'metrics'], config: 'title,body,cta,align',
    responsive: 'Stacks under the breakpoint; CTA stays reachable.',
    accessibility: 'h2 + real link; AA on inverted background.',
    skills: ['creative-direction'], provenance: 'Claude (Opus 4.8); MIT.', verification: 'browser gates.',
  },
]

export const CATALOG_BY_ID: Record<string, RegistryEntry> =
  Object.fromEntries(CATALOG.map((e) => [e.id, e]))
