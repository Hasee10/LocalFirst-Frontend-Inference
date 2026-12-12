// AUTHORED BY CLAUDE (Opus 4.8). A reference HeroSpec used to verify the foundation independently of
// the model (Slice 3). Palette pairings are AA-safe. The COMPOSE mode (Slice 4) produces specs of this
// exact shape from a local-model design decision; this file is NOT used in the COMPOSE acceptance demo.
import type { HeroSpec } from './types'

export const sampleSpec: HeroSpec = {
  brand: 'LOCALFIRST',
  eyebrow: 'Local inference · zero paid API',
  title: 'Intelligence, engineered on your own machine.',
  lede: 'A disciplined local engine that generates and verifies real frontends — no cloud model, '
    + 'no per-token bill, every build checked in a real browser.',
  cta: { label: 'Read the handover', href: 'https://github.com/Hasee10/LocalFirst-Frontend-Inference' },
  secondary: { label: 'How it works', href: 'https://github.com/Hasee10/LocalFirst-Frontend-Inference#readme' },
  meta: {
    label: 'Local engine / 01',
    items: [
      { k: 'Model', v: 'Qwen 3.5 4B' },
      { k: 'Context', v: '4096 tokens' },
      { k: 'Endpoint', v: '127.0.0.1:11435' },
      { k: 'Compute', v: 'CPU only' },
    ],
  },
  palette: {
    surface: '#F3F1EB', ink: '#141210', muted: '#5A534D',
    accent: '#9A3412', accentInk: '#F7F5EF',
    panel: '#17120E', panelInk: '#ECE4D8',
  },
  display: 'grotesk',
  layout: 'split-right',
  motion: 'calm',
  scene: { enabled: true, geometry: 'octahedron', color: '#C2692E', wireframe: false, motion: 'calm' },
}
