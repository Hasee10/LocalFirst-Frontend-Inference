---
name: design-intelligence
activation: premium, distinctive, creative, aesthetic, slop, generic, editorial, color system, hierarchy, landing, hero, polish, brand, refine
priority: 1
---
# Design intelligence — escape generic AI aesthetics

Make the design look authored, not auto-generated. Apply alongside typography/responsive/a11y skills.

## Avoid the "AI slop" tells
- Not "Inter for everything." Pick type with a point of view (a distinctive display face + one clean text face).
- No default purple→blue gradients as the whole identity; no gradient where a flat, confident color works.
- No cards-nested-in-cards; no an-icon-tile-above-every-heading; no three-identical-feature-cards filler.
- No gray text on colored backgrounds; no tiny low-contrast captions; no uniform 1rem everything.

## Distinctive creative direction
- Commit to ONE concept (mood/metaphor/energy) and let it drive type, color, motion, and the 3D centerpiece.
- Earn attention in the first 3 seconds with a single strong idea, not a feature list.

## Editorial typography
- Modular scale (~1.2–1.33 ratio); fluid headings via `clamp()`; tight display leading, ~1.5 body.
- Real hierarchy through size/weight/space — never size alone or color alone. Body measure 45–75ch.

## Color system (not random swatches)
- One primary with a tonal ramp, one neutral ramp, one accent used sparingly. Define as CSS variables/tokens.
- Ensure AA contrast for every text/background pair (4.5:1 body, 3:1 large/UI). Test both themes.

## Visual hierarchy & spacing
- One clear focal point per view; deliberate whitespace; consistent 4/8px spacing rhythm; align to a grid.

## Refinement pass (self-critique before done)
- Is the concept legible? Any slop tell above present? Contrast AA? One focal point? Spacing consistent?
  Fix the top 3 issues, then stop.

## Acceptance criteria
- No slop tell from the list above; a stated concept visible across the view; AA contrast; one clear focal point.

_Adapted (original phrasing) from permissively-licensed sources — see skills/SOURCES.md for provenance,
commits, and licenses (impeccable Apache-2.0; vercel web-interface-guidelines / agent-skills /
ui-ux-pro-max MIT)._
