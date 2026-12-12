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
  } as CSSProperties,
  ink: {
    background: 'var(--lf-ink-0)',
    ['--lf-ink' as string]: 'var(--lf-surface-0)',
    ['--lf-muted' as string]: 'color-mix(in srgb, var(--lf-surface-0) 72%, var(--lf-ink-0))',
  } as CSSProperties,
}

export function Section({ id, background = 'surface', children }:
  { id: string; background?: SectionBackground; children: ReactNode }) {
  return (
    <section id={id} style={{
      ...BG[background], color: 'var(--lf-ink)',
      paddingBlock: 'var(--lf-section-gap)', paddingInline: 'var(--lf-gutter)',
    }}>
      <div style={{ maxWidth: 'var(--lf-maxw)', margin: '0 auto', width: '100%' }}>{children}</div>
    </section>
  )
}

/** Shared section heading block (eyebrow + title + intro), alignment-aware. */
export function SectionHead({ eyebrow, title, intro, align = 'left' }:
  { eyebrow?: string; title: string; intro?: string; align?: 'left' | 'center' }) {
  return (
    <header style={{
      display: 'flex', flexDirection: 'column', gap: '0.75rem', maxWidth: '54ch',
      marginInline: align === 'center' ? 'auto' : undefined,
      textAlign: align === 'center' ? 'center' : 'left', marginBottom: 'var(--lf-stack)',
    }}>
      {eyebrow && <p style={{
        margin: 0, fontFamily: 'var(--lf-text)', fontSize: 'var(--lf-step-eyebrow)',
        letterSpacing: '0.22em', textTransform: 'uppercase', fontWeight: 600, color: 'var(--lf-muted)',
      }}>{eyebrow}</p>}
      <h2 style={{
        margin: 0, fontFamily: 'var(--lf-display)', fontSize: 'var(--lf-step-h2)', lineHeight: 1.08,
        letterSpacing: '-0.01em', fontWeight: 700, color: 'var(--lf-ink)',
      }}>{title}</h2>
      {intro && <p style={{
        margin: 0, fontFamily: 'var(--lf-text)', fontSize: 'var(--lf-step-lede)', lineHeight: 1.5,
        color: 'var(--lf-muted)',
      }}>{intro}</p>}
    </header>
  )
}
