---
name: premium-frontend-design
activation: design, ui, component, layout, polish, premium, visual, styling, css
priority: 1
---
# Premium frontend design

Produce intentional, high-craft UI in React + TypeScript.

**Do**
- Use a consistent spacing scale (4/8px) and a deliberate type scale.
- Restrained, high-contrast palette (WCAG AA). Define colors as tokens/CSS variables.
- Align to a grid; respect vertical rhythm; avoid arbitrary one-off values.
- Prefer composition and reuse over new dependencies.

**Avoid**: inline magic numbers scattered everywhere, clashing fonts, low-contrast text, library bloat.

**Acceptance criteria**
- Spacing/type/color come from a small consistent system.
- Body text contrast ≥ 4.5:1; no horizontal overflow at 375/768/1440.
