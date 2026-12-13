// AUTHORED BY CLAUDE (Opus 4.8). Turns validated palette/type/density into CSS custom properties.
// Fully local: distinctive typography comes from family + fluid scale + tracking (system-font stacks,
// no network font fetch), so the app stays offline and privacy-preserving.
import type { CSSProperties } from 'react'
import type { HeroSpec, DisplayFamily, Palette } from './types'
import type { Density } from './page'
import { directionVars, type Direction } from './directions'

const FONT_STACKS: Record<DisplayFamily, string> = {
  grotesk: "'Segoe UI', system-ui, -apple-system, 'Helvetica Neue', Arial, sans-serif",
  serif: "'Iowan Old Style', 'Palatino Linotype', Palatino, Georgia, 'Times New Roman', serif",
  mono: "'Cascadia Code', 'JetBrains Mono', ui-monospace, 'SFMono-Regular', Consolas, monospace",
}
// Text uses a clean sans for body regardless of display family, so the display face carries identity.
const TEXT_STACK = "system-ui, -apple-system, 'Segoe UI', Roboto, Arial, sans-serif"

const SECTION_GAP: Record<Density, string> = {
  compact: 'clamp(2.25rem, 1.5rem + 3vw, 4rem)',
  comfortable: 'clamp(3rem, 2rem + 4.5vw, 5.5rem)',
  spacious: 'clamp(4.5rem, 3rem + 7vw, 8.5rem)',
}

// Derive an AA-legible accent TEXT color on the surface (the raw accent is tuned for accentInk-on-accent
// fills, not for small text on the light surface). Keeps accent-colored labels/numbers >=4.5:1.
const _srgb = (c: number) => { c /= 255; return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4 }
const _lum = (h: string) => 0.2126 * _srgb(parseInt(h.slice(1, 3), 16)) +
  0.7152 * _srgb(parseInt(h.slice(3, 5), 16)) + 0.0722 * _srgb(parseInt(h.slice(5, 7), 16))
const _contrast = (a: string, b: string) => {
  const l1 = _lum(a), l2 = _lum(b); return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05)
}
const _mix = (a: string, b: string, t: number) => {
  const p = (h: string, i: number) => parseInt(h.slice(1 + i * 2, 3 + i * 2), 16)
  const ch = (i: number) => Math.round(p(a, i) * t + p(b, i) * (1 - t)).toString(16).padStart(2, '0')
  return '#' + ch(0) + ch(1) + ch(2)
}
function accentTextOn(accent: string, surface: string, ink: string): string {
  if (!/^#[0-9a-fA-F]{6}$/.test(accent) || _contrast(accent, surface) >= 4.5) return accent
  for (const t of [0.25, 0.4, 0.55, 0.7, 0.85]) {
    const c = _mix(ink, accent, t)
    if (_contrast(c, surface) >= 4.5) return c
  }
  return ink
}

/** CSS variables consumed by every foundation primitive and section. */
export function pageThemeVars(palette: Palette, display: DisplayFamily,
                             density: Density = 'comfortable', direction?: Direction): CSSProperties {
  const p = palette
  const vars: Record<string, string> = {
    '--lf-surface': p.surface,
    '--lf-ink': p.ink,
    '--lf-muted': p.muted,
    '--lf-accent': p.accent,
    '--lf-accent-ink': p.accentInk,
    '--lf-accent-text': accentTextOn(p.accent, p.surface, p.ink),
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
    '--lf-label': TEXT_STACK,
    '--lf-title-weight': '700',
    '--lf-title-track': '-0.02em',
    '--lf-title-leading': '1.02',
    '--lf-title-case': 'none',
    '--lf-eyebrow-track': '0.22em',
    '--lf-radius': '4px',
    '--lf-btn-radius': '2px',
    '--lf-rule': '1px',
    '--lf-hair': 'color-mix(in srgb, var(--lf-ink) 14%, transparent)',
  }
  // V4: an art direction overrides type pairing, scale, tracking, radius and rules as a coherent system.
  if (direction) Object.assign(vars, directionVars(direction))
  return vars as CSSProperties
}

/** Legacy single-hero path (ComposedHero). */
export function buildThemeVars(spec: HeroSpec): CSSProperties {
  return pageThemeVars(spec.palette, spec.display, 'comfortable')
}
