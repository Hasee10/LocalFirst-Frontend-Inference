// AUTHORED BY CLAUDE (Opus 4.8). Turns a validated HeroSpec palette/type into CSS custom properties.
// Fully local: distinctive typography comes from family + fluid scale + tracking (system-font stacks,
// no network font fetch), so the app stays offline and privacy-preserving.
import type { CSSProperties } from 'react'
import type { HeroSpec, DisplayFamily } from './types'

const FONT_STACKS: Record<DisplayFamily, string> = {
  grotesk: "'Segoe UI', system-ui, -apple-system, 'Helvetica Neue', Arial, sans-serif",
  serif: "'Iowan Old Style', 'Palatino Linotype', Palatino, Georgia, 'Times New Roman', serif",
  mono: "'Cascadia Code', 'JetBrains Mono', ui-monospace, 'SFMono-Regular', Consolas, monospace",
}

// Text uses a clean sans for body regardless of display family, so the display face carries identity.
const TEXT_STACK = "system-ui, -apple-system, 'Segoe UI', Roboto, Arial, sans-serif"

/** CSS variables applied to the hero root. Consumed by every foundation primitive. */
export function buildThemeVars(spec: HeroSpec): CSSProperties {
  const p = spec.palette
  const vars: Record<string, string> = {
    '--lf-surface': p.surface,
    '--lf-ink': p.ink,
    '--lf-muted': p.muted,
    '--lf-accent': p.accent,
    '--lf-accent-ink': p.accentInk,
    '--lf-panel': p.panel,
    '--lf-panel-ink': p.panelInk,
    '--lf-display': FONT_STACKS[spec.display],
    '--lf-text': TEXT_STACK,
    // Fluid modular scale (~1.25). Display leading is tight; body is relaxed.
    '--lf-step-eyebrow': 'clamp(0.72rem, 0.68rem + 0.2vw, 0.82rem)',
    '--lf-step-lede': 'clamp(1.05rem, 0.98rem + 0.5vw, 1.3rem)',
    '--lf-step-title': 'clamp(2.4rem, 1.6rem + 3.6vw, 5.2rem)',
    '--lf-gutter': 'clamp(1rem, 0.5rem + 3vw, 4rem)',
    '--lf-stack': 'clamp(1rem, 0.7rem + 1.2vw, 1.75rem)',
  }
  return vars as CSSProperties
}
