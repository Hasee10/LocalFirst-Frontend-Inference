// AUTHORED BY CLAUDE (Opus 4.8/5.5), NOT the local model. A neutral sample PageSpec so a fresh clone
// builds before any generation. scripts/ensure-generated.mjs seeds src/generated/pageSpec.ts from this;
// real project PageSpecs live ONLY under projects/<name>/ (git-ignored) and the ignored src/generated/.
import type { PageSpec } from '../foundation/page'

export const samplePage: PageSpec = {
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
        scene: { enabled: true, kind: 'orbital', geometry: 'octahedron', color: '#C2692E',
          wireframe: false, motion: 'calm' },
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
      id: 'metrics', type: 'metrics',
      config: {
        eyebrow: 'Measured', title: 'Efficiency you can verify.', columns: 4,
        items: [
          { value: '~300', label: 'tokens / page section' },
          { value: '0', label: 'paid API calls' },
          { value: '9/9', label: 'browser gates' },
          { value: '4B', label: 'local model params' },
        ],
      },
    },
    {
      id: 'approach', type: 'editorial', background: 'tint',
      config: {
        kicker: 'Why local', title: 'A design engine that stays on your machine.', align: 'left',
        pullquote: 'The model proposes; deterministic code disposes — and a real browser is the judge.',
        body: [
          'LocalForge keeps the creative work with a small local model and the correctness work in '
          + 'deterministic code. The model interprets a brief and makes design decisions; the engine '
          + 'validates them, completes the palette for AA contrast, and assembles verified components.',
          'Nothing leaves the machine, there is no per-token bill, and the exported source builds with '
          + 'no AI runtime at all.',
        ],
      },
    },
    {
      id: 'process', type: 'process',
      config: {
        eyebrow: 'How it runs', title: 'From brief to verified site.', orientation: 'horizontal',
        steps: [
          { title: 'Plan', body: 'The model drafts a compact page plan: tokens, sections, order.' },
          { title: 'Generate', body: 'Each section spec is generated independently, within budget.' },
          { title: 'Assemble', body: 'Deterministic code renders verified, accessible components.' },
          { title: 'Verify', body: 'A real browser checks a11y, overflow, motion and 3D before accept.' },
        ],
      },
    },
    {
      id: 'showcase', type: 'showcase',
      config: {
        eyebrow: 'In practice', title: 'Different briefs, genuinely different sites.', alternate: true,
        items: [
          { tag: 'Industrial', title: 'Editorial product launches', body: 'Warm surfaces, confident '
            + 'display type and a sculptural 3D centerpiece for hardware and platform brands.' },
          { tag: 'Enterprise', title: 'Technical architecture stories', body: 'Dense, instrument-panel '
            + 'layouts with process diagrams and metrics for developer and infrastructure products.' },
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
