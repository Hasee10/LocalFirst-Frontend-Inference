// AUTHORED BY CLAUDE (Opus 4.8). Turns validated palette/type/density into CSS custom properties.
// Fully local: distinctive typography comes from family + fluid scale + tracking (system-font stacks,
// no network font fetch), so the app stays offline and privacy-preserving.
import type { CSSProperties } from 'react'
import type { HeroSpec, DisplayFamily, Palette } from './types'
import type { Density } from './page'

const FONT_STACKS: Record<DisplayFamily, string> = {
  grotesk: "'Segoe UI', system-ui, -apple-system, 'Helvetica Neue', Arial, sans-serif",
  serif: "'Iowan Old Style', 'Palatino Linotype', Palatino, Georgia, 'Times New Roman', serif",
  mono: "'Cascadia Code', 'JetBrains Mono', ui-monospace, 'SFMono-Regular', Consolas, monospace",
}
// Text uses a clean sans for body regardless of display family, so the display face carries identity.
const TEXT_STACK = "system-ui, -apple-system, 'Segoe UI', Roboto, Arial, sans-serif"

const SECTION_GAP: Record<Density, string> = {
  compact: 'clamp(2.5rem, 1.5rem + 4vw, 4.5rem)',
  comfortable: 'clamp(3.5rem, 2rem + 6vw, 7rem)',
  spacious: 'clamp(5rem, 3rem + 8vw, 10rem)',
}

/** CSS variables consumed by every foundation primitive and section. */
export function pageThemeVars(palette: Palette, display: DisplayFamily,
                             density: Density = 'comfortable'): CSSProperties {
  const p = palette
  const vars: Record<string, string> = {
    '--lf-surface': p.surface,
    '--lf-ink': p.ink,
    '--lf-muted': p.muted,
    '--lf-accent': p.accent,
    '--lf-accent-ink': p.accentInk,
    '--lf-panel': p.panel,
    '--lf-panel-ink': p.panelInk,
    // Immutable originals — sections may locally remap --lf-ink/--lf-muted for dark backgrounds, so
    // background colors must reference these (never the remappable vars) to avoid self-reference.
    '--lf-ink-0': p.ink,
    '--lf-surface-0': p.surface,
    '--lf-panel-0': p.panel,
    '--lf-panel-ink-0': p.panelInk,
    '--lf-display': FONT_STACKS[display],
    '--lf-text': TEXT_STACK,
    // Fluid modular scale (~1.25). Display leading is tight; body is relaxed.
    '--lf-step-eyebrow': 'clamp(0.72rem, 0.68rem + 0.2vw, 0.82rem)',
    '--lf-step-lede': 'clamp(1.05rem, 0.98rem + 0.5vw, 1.3rem)',
    '--lf-step-title': 'clamp(2.4rem, 1.6rem + 3.6vw, 5.2rem)',
    '--lf-step-h2': 'clamp(1.6rem, 1.2rem + 1.6vw, 2.6rem)',
    '--lf-gutter': 'clamp(1rem, 0.5rem + 3vw, 4rem)',
    '--lf-stack': 'clamp(1rem, 0.7rem + 1.2vw, 1.75rem)',
    '--lf-section-gap': SECTION_GAP[density],
    '--lf-maxw': '1200px',
  }
  return vars as CSSProperties
}

/** Legacy single-hero path (ComposedHero). */
export function buildThemeVars(spec: HeroSpec): CSSProperties {
  return pageThemeVars(spec.palette, spec.display, 'comfortable')
}
