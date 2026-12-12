// AUTHORED BY CLAUDE (Opus 4.8), NOT the local model. Top-level entry for COMPOSE output: applies the
// validated HeroSpec's palette/type as CSS variables, then renders the editorial foundation. The local
// model supplies only the spec (schema-constrained + independently validated); this assembles it.
import { buildThemeVars } from './foundation/theme'
import { SplitHero } from './foundation/SplitHero'
import type { HeroSpec } from './foundation/types'

export default function ComposedHero({ spec }: { spec: HeroSpec }) {
  return (
    <div style={buildThemeVars(spec)}>
      <SplitHero spec={spec} />
    </div>
  )
}
