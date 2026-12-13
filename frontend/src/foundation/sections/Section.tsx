// AUTHORED BY CLAUDE (Opus 4.8). Section wrapper: landmark + id anchor + max-width container + fluid
// vertical rhythm. Background variants locally re-map the ink/muted CSS vars, so a dark ('ink'/'panel')
// section keeps every child primitive legible at AA without each component knowing the background.
import type { CSSProperties, ReactNode } from 'react'
import type { SectionBackground } from '../page'

// Backgrounds reference the immutable -0 originals; dark variants remap --lf-ink/--lf-muted so child
// primitives stay AA-legible without referencing the same var they recolor.
const BG: Record<SectionBackground, CSSProperties> = {
  surface: {},
  tint: { background: 'color-mix(in srgb, var(--lf-ink-0) 5%, var(--lf-surface-0))' } as CSSProperties,
  panel: {
    background: 'var(--lf-panel-0)',
    ['--lf-ink' as string]: 'var(--lf-panel-ink-0)',
    ['--lf-muted' as string]: 'color-mix(in srgb, var(--lf-panel-ink-0) 72%, var(--lf-panel-0))',
    ['--lf-surface' as string]: 'var(--lf-panel-0)',
    ['--lf-scene-bg' as string]: 'var(--lf-panel-0)',
    ['--lf-scene-fg' as string]: 'var(--lf-panel-ink-0)',
  } as CSSProperties,
  ink: {
    background: 'var(--lf-ink-0)',
    ['--lf-ink' as string]: 'var(--lf-surface-0)',
    ['--lf-muted' as string]: 'color-mix(in srgb, var(--lf-surface-0) 72%, var(--lf-ink-0))',
    ['--lf-surface' as string]: 'var(--lf-ink-0)',
    ['--lf-scene-bg' as string]: 'var(--lf-ink-0)',
    ['--lf-scene-fg' as string]: 'var(--lf-surface-0)',
  } as CSSProperties,
}

export function Section({ id, background = 'surface', bleed = false, children }:
  { id: string; background?: SectionBackground; bleed?: boolean; children: ReactNode }) {
  // bleed: edge-to-edge composition (full-bleed hero / scene band); the child manages its own gutters.
  return (
    <section id={id} className={bleed ? 'lf-section lf-section--bleed' : 'lf-section'} style={{
      ...BG[background], color: 'var(--lf-ink)',
      paddingBlock: bleed ? 0 : 'var(--lf-section-gap)', paddingInline: bleed ? 0 : 'var(--lf-gutter)',
    }}>
      {bleed ? children
        : <div style={{ maxWidth: 'var(--lf-maxw)', margin: '0 auto', width: '100%' }}>{children}</div>}
    </section>
  )
}

/** Shared section heading block (eyebrow + title + intro), alignment-aware. */
export function SectionHead({ eyebrow, title, intro, align = 'left' }:
  { eyebrow?: string; title: string; intro?: string; align?: 'left' | 'center' }) {
  return (
    <header className="lf-head" style={{
      marginInline: align === 'center' ? 'auto' : undefined,
      textAlign: align === 'center' ? 'center' : 'left',
    }}>
      {eyebrow && <p className="lf-eyebrow">{eyebrow}</p>}
      {title && <h2 className="lf-h2">{title}</h2>}
      {intro && <p className="lf-lede">{intro}</p>}
    </header>
  )
}
