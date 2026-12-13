# LocalForge — Design registry (V4)

The registry is the verified vocabulary the engine composes from. Everything here is Claude-authored,
labelled as such in source, config-driven, responsive, keyboard-accessible, and checked by the browser
gates. The local model never writes this code; it chooses **which** capabilities to use and writes the
content. Machine-readable descriptions for retrieval live in `knowledge/design_registry.json`.

## 1. Art directions (one enum the model picks per site)

A direction is a complete visual system: type pairing, scale, tracking, case, radius, rules, button
style and default compositions (`frontend/src/foundation/directions.ts`, `agent/localforge/design_rules.py`).

| Direction | Display / text type | Character | Default hero | Typical variants |
|---|---|---|---|---|
| `swiss` | Archivo 800 / Inter | strict grid, oversized flush-left headlines, hairline rules, square | monumental | index list, statement, timeline, split CTA |
| `cinematic` | Space Grotesk / Inter | dark band hero, full-bleed 3D, pill buttons | fullbleed | bento, cinematic showcase, monumental CTA |
| `editorial` | Fraunces / Inter | magazine, serif authority, pull quotes | offset | index list, alternating showcase |
| `architectural` | Archivo uppercase / Inter + JetBrains Mono labels | visible 12-column construction grid, outline buttons | monumental | gallery, timeline, ruled metrics |
| `luxe` | Instrument Serif / Inter | light serif, calm space, outline pills | editorial-centered | cards, cinematic showcase |
| `technical` | JetBrains Mono / Inter | data-forward panels | split-right | bento, gallery, timeline |

All six fonts are self-hosted (SIL OFL 1.1; `docs/ASSETS.md`). The composer keeps the model's own hero
layout when it fits the direction; otherwise it picks the direction's preferred one. Every decision is
logged in the run report (`design.variants`).

## 2. Section types and compositions

| Type | Compositions (`variant` / `layout`) | Chosen when |
|---|---|---|
| `hero` | `fullbleed` (scene as backdrop, type over scrim, ruled facts row) · `monumental` (full-width headline, 5/7 row with inset scene) · `offset` (7/5 asymmetric, scene drops and overlaps) · `split-right` · `split-left` · `editorial-centered` | `fullbleed` only with an enabled scene |
| `feature-grid` | `bento` (accent lead tile 2×2, varied cells) · `index` (ruled list: numeral, title, description) · `cards` | `bento` needs 4–6 items |
| `editorial` | `statement` (oversized sentence left, narrative + quote right) · `column` | — |
| `showcase` | `alternating` · `cinematic` (21:9 lead visual + caption grid) · `gallery` (2–3 staggered tiles) | `cinematic` needs ≥2 items |
| `process` | `timeline` (connected nodes; horizontal ≥900 px, vertical below) · `list` | — |
| `metrics` | `ruled` (oversized figures between rules) · `row` | only real figures from the brief |
| `cta` | `split` · `monumental` · `banner` | always closes on a dark band |
| `scene` | `fullbleed` (edge-to-edge band, caption overlay) · `framed` | — |
| `data-table` | sortable columns, filter box with live result count, status pills, horizontal scroll region | application pages; rows are labelled **Example data** |
| `form` | labelled fields, required markers, client-side validation, focus to first error, honest "nothing was sent" status | application pages; set `action` to connect a backend |

Backgrounds follow a rhythm: no two identical tinted or dark bands touch. Dark bands remap text tokens
so every child stays AA-legible.

## 3. Scene families (3D)

Every scene runs inside `SceneHost` (`frontend/src/foundation/scenes/SceneHost.tsx`), which provides the
WebGL fallback, reduced-motion behaviour, adaptive quality (low tier on small screens, plus a runtime DPR
drop below ~40 FPS), offscreen suspension, scroll progress, theme-matched colours, and cleanup on
unmount. three.js loads in its own lazy chunk, so pages show content before 3D arrives.

| Family | What it is | Interaction | Fits |
|---|---|---|---|
| `orbital` | faceted metallic core, three tilted rings, instanced orbiting bodies | pointer parallax | platforms, AI, networks, data |
| `assembly` | layered product (chassis, circuit plate with components, housing, core, pins, cap) with accent edge lines | explodes on scroll and hover; pointer tilt | hardware, devices, robotics, manufacturing |
| `monolith` | procedural field of instanced columns around an accent slab, fog into the page surface | field rises on scroll; pointer orbits camera; light sweep | architecture, studios, real estate, sculpture |

Configurable per scene: `material` (metal / satin / matte / ceramic), `lighting` (studio / dusk / noir),
`framing` (close / wide), `interaction` (pointer / scroll / both), `motion` (none / calm / lively). A
section that the brief says must have 3D is schema-locked to the requested family.

## 4. Product visuals (showcase)

`interface` (application window with nav, KPI tiles, chart and table), `architecture` (labelled
client / edge / services / data tiers with highlighted flows), `assembly` (exploded isometric layers),
`signal`, `bars` and `nodes`. All are inline SVG coloured by the active tokens and labelled
**EXAMPLE DATA**. An engineer-supplied `image` replaces the visual for any item.

## 5. Motion

`<Reveal>` (`foundation/motion.tsx`) fades and rises each block once as it enters view, staggered by
index. It uses transform and opacity only, so there is no layout shift. It is active only when JS runs
and the user has not asked for reduced motion; printing reveals everything. Buttons have an arrow
nudge on hover and focus, bento tiles highlight their border, and links thicken their underline. 3D
motion follows the scene rules above.

## 6. Extending

See `docs/ENGINEER_GUIDE.md` → "Extending the registry". The short version: component, `registry.tsx`
entry, planner schema and validator, composer rules, retrieval description, fixture, gates.

## Provenance

Foundation components: authored by Claude (Opus 4.8 for V3, Opus 5.5 for V4), MIT (this project). Fonts:
OFL 1.1. No third-party component code, no external assets. The registry gate means only registered
types render.
