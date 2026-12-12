// Seed so the app builds before any V3 COMPOSE run. `forge preview <project>` (slice 6) OVERWRITES this
// locally with the active project's PageSpec; the committed default is this Claude-authored sample.
// Generated client PageSpecs live under projects/ (git-ignored). Do not hand-edit for a real project.
import type { PageSpec } from '../foundation/page'

export const pageSpec: PageSpec = {
  brand: 'LOCALFORGE',
  tokens: {
    palette: {
      surface: '#F3F1EB', ink: '#141210', muted: '#5A534D',
      accent: '#9A3412', accentInk: '#F7F5EF', panel: '#17120E', panelInk: '#ECE4D8',
    },
    display: 'grotesk',
    density: 'comfortable',
  },
  nav: {
    links: [
      { label: 'Product', href: '#product' },
      { label: 'Capabilities', href: '#capabilities' },
      { label: 'Docs', href: 'https://github.com/Hasee10/LocalFirst-Frontend-Inference#readme' },
    ],
    cta: { label: 'Get started', href: 'https://github.com/Hasee10/LocalFirst-Frontend-Inference' },
  },
  sections: [
    {
      id: 'product', type: 'hero',
      config: {
        eyebrow: 'Local inference · zero paid API',
        title: 'Ship professional frontends from one local model.',
        lede: 'Describe the site you want. LocalForge plans it, generates each section, verifies it in a '
          + 'real browser, and exports production source — no cloud model, no per-token bill.',
        cta: { label: 'Read the handover', href: 'https://github.com/Hasee10/LocalFirst-Frontend-Inference' },
        secondary: { label: 'How it works', href: '#capabilities' },
        meta: { label: 'Local engine / 01', items: [
          { k: 'Model', v: 'Qwen 3.5 4B' }, { k: 'Context', v: '4096 tokens' },
          { k: 'Endpoint', v: '127.0.0.1:11435' }, { k: 'Compute', v: 'CPU only' },
        ] },
        layout: 'split-right', motion: 'calm',
        scene: { enabled: true, geometry: 'octahedron', color: '#C2692E', wireframe: false, motion: 'calm' },
      },
    },
    {
      id: 'capabilities', type: 'feature-grid', background: 'tint',
      config: {
        eyebrow: 'Capabilities', title: 'Three ways to generate, one way to verify.',
        intro: 'COMPOSE plans and assembles whole pages; PATCH makes targeted edits; CREATE writes novel '
          + 'components. Every result passes the same build and browser gates.',
        columns: 3, align: 'left', items: [
          { title: 'COMPOSE', body: 'The model emits a validated design spec; deterministic code assembles '
            + 'verified section primitives with AA contrast guaranteed.' },
          { title: 'PATCH', body: 'Targeted exact-match edits to one file — cheap, deterministic, and safe '
            + 'against ambiguous or overlapping changes.' },
          { title: 'CREATE', body: 'Raw single-file generation for genuinely novel components, with '
            + 'boilerplate blocked and truncation rejected.' },
        ],
      },
    },
    {
      id: 'start', type: 'cta', background: 'ink',
      config: {
        title: 'Generate your first site in minutes.', align: 'left',
        body: 'One command, on your machine, with no ongoing AI cost.',
        cta: { label: 'Open the repository', href: 'https://github.com/Hasee10/LocalFirst-Frontend-Inference' },
      },
    },
  ],
  footer: {
    blurb: 'A fully local frontend engineering engine. Zero paid inference, no cloud fallback.',
    groups: [
      { title: 'Project', links: [
        { label: 'Repository', href: 'https://github.com/Hasee10/LocalFirst-Frontend-Inference' },
        { label: 'Handover', href: 'https://github.com/Hasee10/LocalFirst-Frontend-Inference/blob/main/evidence/HANDOVER.md' },
      ] },
      { title: 'Engine', links: [
        { label: 'Architecture', href: 'https://github.com/Hasee10/LocalFirst-Frontend-Inference/blob/main/ARCHITECTURE.md' },
        { label: 'Status', href: 'https://github.com/Hasee10/LocalFirst-Frontend-Inference/blob/main/STATUS.md' },
      ] },
    ],
    copyright: '© 2026 LocalForge. Built and verified locally.',
  },
}
