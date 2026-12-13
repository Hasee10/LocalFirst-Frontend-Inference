// AUTHORED BY CLAUDE (Opus 4.8; V4 by Opus 5.5), NOT the local model. Top-level page assembler: applies
// the global tokens + art direction as CSS variables, renders Nav, each validated Section via the
// registry (full-bleed where the composition needs it), then Footer. The local model supplies only the
// PageSpec (design decisions + copy); this deterministic code renders it.
import { pageThemeVars } from './foundation/theme'
import { Nav } from './foundation/sections/Nav'
import { Footer } from './foundation/sections/Footer'
import { Section } from './foundation/sections/Section'
import { SECTION_RENDERERS } from './foundation/sections/registry'
import type { PageSpec, Section as SectionSpec } from './foundation/page'

function isBleed(s: SectionSpec): boolean {
  const c = s.config as { layout?: string; variant?: string }
  return (s.type === 'hero' && c.layout === 'fullbleed') || (s.type === 'scene' && c.variant === 'fullbleed')
}

export default function ComposedPage({ spec }: { spec: PageSpec }) {
  const direction = spec.tokens.direction
  return (
    <div id="top" data-direction={direction || 'default'} style={{
      ...pageThemeVars(spec.tokens.palette, spec.tokens.display, spec.tokens.density, direction),
      background: 'var(--lf-surface)', color: 'var(--lf-ink)', minHeight: '100vh',
      fontFamily: 'var(--lf-text)',
    }}>
      <a href="#main" className="lf-skip lf-focus">Skip to content</a>
      <Nav brand={spec.brand} nav={spec.nav} />
      <main id="main">
        {spec.sections.map((s) => {
          const Renderer = SECTION_RENDERERS[s.type]
          if (!Renderer) return null
          return (
            <Section key={s.id} id={s.id} background={s.background} bleed={isBleed(s)}>
              <Renderer config={s.config as any} />
            </Section>
          )
        })}
      </main>
      <Footer brand={spec.brand} footer={spec.footer} />
    </div>
  )
}
