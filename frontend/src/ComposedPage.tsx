// AUTHORED BY CLAUDE (Opus 4.8), NOT the local model. Top-level multi-section page assembler: applies
// the global tokens as CSS variables, renders Nav, each validated Section via the registry, then Footer.
// The local model supplies only the PageSpec (design decisions + copy); this deterministic code renders it.
import { pageThemeVars } from './foundation/theme'
import { Nav } from './foundation/sections/Nav'
import { Footer } from './foundation/sections/Footer'
import { Section } from './foundation/sections/Section'
import { SECTION_RENDERERS } from './foundation/sections/registry'
import type { PageSpec } from './foundation/page'

export default function ComposedPage({ spec }: { spec: PageSpec }) {
  return (
    <div id="top" style={{
      ...pageThemeVars(spec.tokens.palette, spec.tokens.display, spec.tokens.density),
      background: 'var(--lf-surface)', color: 'var(--lf-ink)', minHeight: '100vh',
      fontFamily: 'var(--lf-text)',
    }}>
      <Nav brand={spec.brand} nav={spec.nav} />
      <main>
        {spec.sections.map((s) => {
          const Renderer = SECTION_RENDERERS[s.type]
          if (!Renderer) return null
          return (
            <Section key={s.id} id={s.id} background={s.background}>
              <Renderer config={s.config as any} />
            </Section>
          )
        })}
      </main>
      <Footer brand={spec.brand} footer={spec.footer} />
    </div>
  )
}
