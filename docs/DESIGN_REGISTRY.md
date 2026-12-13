# LocalForge — DESIGN REGISTRY

The curated set of verified, Claude-authored section renderers the engine composes. Each is
config-driven (meaningful variation, not a rigid template), responsive, accessible (AA), and verified by
the browser gates. Canonical metadata: `frontend/src/foundation/sections/catalog.ts`.

| Type | Use | Key config (varies) | Notes |
|---|---|---|---|
| `hero` | Opening statement + primary CTA | layout (split-right/left/centered), optional orbital 3D scene, optional technical meta panel | single h1; focusable CTA/link |
| `feature-grid` | 3–6 capabilities | columns (2/3), align, items | hairline-ruled, numbered cells |
| `editorial` | Narrative / storytelling | align, 1–3 paragraphs, optional pull-quote | measured prose (≤72ch) |
| `showcase` | Product / use-case rows | alternate (side flip), 2–3 items with tag/title/body | accent gradient media (no external assets) |
| `process` | Steps / architecture | orientation (vertical/horizontal), 3–5 steps | ordered-list semantics |
| `metrics` | Headline numbers | columns (2/3/4), items (value/label) | large tabular figures |
| `cta` | Conversion band | align; pairs with an `ink`/`panel` background (auto-inverts) | one clear action |
| `scene` | A dedicated genuine 3D moment | scene kind (orbital/primitive), motion, caption | decoded-pixel + interaction verified |

Global tokens (set once per page): **palette** (surface/ink/accent — the rest derived for AA),
**display** family (grotesk/serif/mono), **density** (compact/comfortable/spacious). Section
**backgrounds** (surface/tint/panel/ink) locally invert text tokens so dark sections stay legible.

## The advanced 3D scene
`OrbitalScene` — a layered metallic sculpture (faceted core + three tilted rings + instanced orbiting
bodies) with warm-key/cool-rim/accent lighting, pointer parallax (user-initiated; kept under
reduced-motion), autonomous orbit gated by reduced-motion, adaptive quality on mobile, offscreen render
suspension, and a WebGL-unavailable fallback. Verified by decoded-pixel render + animation + pointer
interaction + fallback gates (`frontend/tests/verify3d.mjs`), not "a canvas is mounted".

## Extending the registry (engineers)
1. Author a verified renderer in `frontend/src/foundation/sections/` (responsive, AA, focusable).
2. `registerSection('my-type', MyComponent)` in `registry.tsx` — only registered types render.
3. Add a `catalog.ts` entry (use, characteristics, compatible types, config, responsive, a11y, skills,
   provenance/license, verification).
4. Add the type, its JSON schema, and short design guidance to the COMPOSE planner
   (`agent/localforge/compose_page.py`) so the model can select and configure it.
5. Verify a sample page through the browser gates before relying on it.

## Provenance & licensing
All foundation components are **authored by Claude (Opus 4.8)** and clearly labeled as such in-source —
they are never attributed to the local model. The local model makes the design, composition and copy
decisions via the validated spec. Components are MIT (this project). Do not add third-party or
downloaded components without review; the registry gate prevents unreviewed components from rendering.
