// =============================================================================================
// AUTHORED BY CLAUDE (Opus 5.5), NOT the local model. Art-direction systems (V4).
// A direction is a complete, coherent visual SYSTEM — type pairing, scale, tracking, case, radius,
// rule weight, button shape and default compositions — selected by ONE enum the local model chooses.
// Directions change structure and typography, not just colors, so two briefs that pick different
// directions produce visibly different sites. Fonts are self-hosted (@fontsource, SIL OFL 1.1; see
// docs/ASSETS.md) — no CDN requests; every stack falls back to local system faces.
// =============================================================================================

export type Direction = 'swiss' | 'cinematic' | 'editorial' | 'architectural' | 'luxe' | 'technical'
export const DIRECTION_NAMES: Direction[] = ['swiss', 'cinematic', 'editorial', 'architectural', 'luxe', 'technical']

const SANS_FALLBACK = "system-ui, -apple-system, 'Segoe UI', Roboto, Arial, sans-serif"
const SERIF_FALLBACK = "'Iowan Old Style', 'Palatino Linotype', Georgia, serif"
const MONO_FALLBACK = "ui-monospace, 'Cascadia Code', Consolas, monospace"

export const FONTS = {
  inter: `'Inter Variable', ${SANS_FALLBACK}`,
  archivo: `'Archivo Variable', 'Arial Narrow', ${SANS_FALLBACK}`,
  fraunces: `'Fraunces Variable', ${SERIF_FALLBACK}`,
  instrument: `'Instrument Serif', ${SERIF_FALLBACK}`,
  grotesk: `'Space Grotesk Variable', ${SANS_FALLBACK}`,
  mono: `'JetBrains Mono Variable', ${MONO_FALLBACK}`,
}

export interface DirectionSystem {
  label: string
  display: string            // display face (headlines)
  text: string               // body face
  label_font: string         // eyebrows / meta / labels
  titleScale: string         // hero title clamp()
  h2Scale: string
  titleWeight: number
  titleTracking: string
  titleLeading: number
  titleCase: 'none' | 'uppercase'
  eyebrowTracking: string
  radius: string             // surfaces
  buttonRadius: string
  buttonStyle: 'solid' | 'outline'
  rule: string               // hairline weight
  maxw: string
}

export const DIRECTIONS: Record<Direction, DirectionSystem> = {
  // Swiss / International: grotesque, flush-left, strict hierarchy, hairline rules, zero radius.
  swiss: {
    label: 'Swiss editorial', display: FONTS.archivo, text: FONTS.inter, label_font: FONTS.inter,
    titleScale: 'clamp(3rem, 1.4rem + 7.2vw, 8.75rem)', h2Scale: 'clamp(2rem, 1.3rem + 2.8vw, 3.75rem)',
    titleWeight: 800, titleTracking: '-0.045em', titleLeading: 0.9, titleCase: 'none',
    eyebrowTracking: '0.14em', radius: '0px', buttonRadius: '0px', buttonStyle: 'solid', rule: '1px',
    maxw: '1320px',
  },
  // Cinematic: dark-first, full-bleed imagery, wide grotesk, generous scale, soft radius.
  cinematic: {
    label: 'Cinematic', display: FONTS.grotesk, text: FONTS.inter, label_font: FONTS.grotesk,
    titleScale: 'clamp(2.8rem, 1.2rem + 6.4vw, 7.5rem)', h2Scale: 'clamp(1.9rem, 1.2rem + 2.6vw, 3.4rem)',
    titleWeight: 600, titleTracking: '-0.035em', titleLeading: 0.95, titleCase: 'none',
    eyebrowTracking: '0.24em', radius: '10px', buttonRadius: '999px', buttonStyle: 'solid', rule: '1px',
    maxw: '1280px',
  },
  // Editorial magazine: optical serif display, asymmetric columns, pull quotes.
  editorial: {
    label: 'Editorial', display: FONTS.fraunces, text: FONTS.inter, label_font: FONTS.inter,
    titleScale: 'clamp(2.8rem, 1.4rem + 5.6vw, 7rem)', h2Scale: 'clamp(1.9rem, 1.3rem + 2.4vw, 3.3rem)',
    titleWeight: 560, titleTracking: '-0.025em', titleLeading: 0.98, titleCase: 'none',
    eyebrowTracking: '0.2em', radius: '2px', buttonRadius: '2px', buttonStyle: 'solid', rule: '1px',
    maxw: '1240px',
  },
  // Architectural: condensed heavy uppercase display + mono labels, visible grid, blueprint markers.
  architectural: {
    label: 'Architectural', display: FONTS.archivo, text: FONTS.inter, label_font: FONTS.mono,
    titleScale: 'clamp(2.6rem, 1rem + 6.6vw, 8rem)', h2Scale: 'clamp(1.8rem, 1.1rem + 2.6vw, 3.4rem)',
    titleWeight: 750, titleTracking: '-0.02em', titleLeading: 0.92, titleCase: 'uppercase',
    eyebrowTracking: '0.08em', radius: '0px', buttonRadius: '0px', buttonStyle: 'outline', rule: '1px',
    maxw: '1360px',
  },
  // Luxe minimal: light high-contrast serif, vast calm space, pill actions, thin rules.
  luxe: {
    label: 'Luxe minimal', display: FONTS.instrument, text: FONTS.inter, label_font: FONTS.inter,
    titleScale: 'clamp(3rem, 1.4rem + 6.8vw, 8.4rem)', h2Scale: 'clamp(2.1rem, 1.4rem + 2.8vw, 3.9rem)',
    titleWeight: 400, titleTracking: '-0.02em', titleLeading: 0.95, titleCase: 'none',
    eyebrowTracking: '0.32em', radius: '4px', buttonRadius: '999px', buttonStyle: 'outline', rule: '1px',
    maxw: '1200px',
  },
  // Technical: mono display, tight panels, bento grids, data-forward.
  technical: {
    label: 'Technical', display: FONTS.mono, text: FONTS.inter, label_font: FONTS.mono,
    titleScale: 'clamp(2.3rem, 1.1rem + 4.8vw, 5.8rem)', h2Scale: 'clamp(1.6rem, 1.1rem + 2vw, 2.8rem)',
    titleWeight: 650, titleTracking: '-0.04em', titleLeading: 1.0, titleCase: 'none',
    eyebrowTracking: '0.06em', radius: '6px', buttonRadius: '4px', buttonStyle: 'solid', rule: '1px',
    maxw: '1280px',
  },
}

export function directionVars(d: Direction): Record<string, string> {
  const s = DIRECTIONS[d] || DIRECTIONS.swiss
  return {
    '--lf-display': s.display,
    '--lf-text': s.text,
    '--lf-label': s.label_font,
    '--lf-step-title': s.titleScale,
    '--lf-step-h2': s.h2Scale,
    '--lf-title-weight': String(s.titleWeight),
    '--lf-title-track': s.titleTracking,
    '--lf-title-leading': String(s.titleLeading),
    '--lf-title-case': s.titleCase,
    '--lf-eyebrow-track': s.eyebrowTracking,
    '--lf-radius': s.radius,
    '--lf-btn-radius': s.buttonRadius,
    '--lf-rule': s.rule,
    '--lf-maxw': s.maxw,
  }
}
