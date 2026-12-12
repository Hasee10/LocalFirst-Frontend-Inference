# Skill sources & provenance

LocalForge skills are **original, concise operational instructions**. Design *principles* (facts/ideas)
are not copyrightable; where we drew on the repositories below we wrote our own phrasing and preserve
attribution and license notices here, as their permissive licenses require.

## Upstream repositories inspected (M10.1, 2026-12-12)
All were fetched and checked for availability, license, and relevant content via WebFetch (repository
pages + GitHub API for commit SHAs). Their skill/instruction **files were NOT imported or executed**;
only high-value design *knowledge* was adapted into original skills.

| Repository | Pinned commit | License | Reuse status |
|-----------|---------------|---------|--------------|
| pbakaus/impeccable | `d5d8b7526ed8818e8715ae446ed60dc3d949c900` | Apache-2.0 | Adaptation permitted w/ attribution + NOTICE. Adapted: "AI slop" anti-patterns, typeset/layout/color critique ideas → `design-intelligence.md`. |
| vercel-labs/web-interface-guidelines | `434b7f91364665f2f733b310ec54809bf8f37937` | MIT | Adaptation permitted w/ attribution. Informed: interactions, animation (reduced-motion, compositor props), layout, forms, design (contrast/radii) → reinforced existing `accessibility`, `animation-motion`, `responsive-layouts`, `design-intelligence`. |
| vercel-labs/agent-skills | `18e8440f8e9eebe072fe1617bf19af957e942a97` | MIT | Adaptation permitted w/ attribution. Informed: web-design-guidelines (a11y/perf/ux), react-best-practices, composition-patterns → reinforced `performance-optimization`, `component-reuse`, `accessibility`. |
| nextlevelbuilder/ui-ux-pro-max-skill | `24355cfcc5296872bd9ebda9fe523f8b92230075` | MIT | Adaptation permitted w/ attribution. Informed: color-system / font-pairing / UX-guideline approach → `design-intelligence` color-system + typography sections. |
| anthropics/skills | `c82f95bc9d46711013adb11f692bcd915f559ce0` | Apache-2.0 (many skills; see repo THIRD_PARTY_NOTICES) | Reference only; no content copied. |

## Licensing findings
- **No GPL/copyleft or no-redistribution licenses** encountered. impeccable + anthropics/skills are
  Apache-2.0; the three Vercel/ui-ux repos are MIT. Both permit reuse and adaptation **with attribution
  and preservation of license/NOTICE**. We satisfy this by: (a) not redistributing their files verbatim,
  (b) authoring original phrasing, (c) attributing here and in `design-intelligence.md`.
- If a future maintainer wants to **redistribute verbatim** any Apache-2.0 file, include that repo's
  `LICENSE` and `NOTICE` alongside it; for MIT, include the MIT `LICENSE` text with copyright line.

## Honesty note
These five repositories were genuinely fetched and their READMEs/metadata reviewed this session. We did
**not** download, execute, or import their skill files or install scripts. No claim is made of a
line-by-line audit of every file in each repository.
