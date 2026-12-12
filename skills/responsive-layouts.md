---
name: responsive-layouts
activation: responsive, mobile, breakpoint, grid, flex, layout, 375, 768, 1440, overflow
priority: 1
---
# Responsive layouts

**Do**
- Design mobile-first. Verify at **375 / 768 / 1440 px**.
- Prefer fluid techniques: CSS grid `auto-fit/minmax`, flexbox, `clamp()` — fewer hard breakpoints.
- 16px minimum side gutter; ensure `scrollWidth <= clientWidth` (no horizontal overflow).
- Images/media: `max-width:100%`, intrinsic sizing to avoid layout shift.

**Avoid**: fixed widths wider than the viewport, absolute positioning that breaks on small screens.

**Acceptance criteria**
- No horizontal overflow at 375/768/1440; content remains legible and tappable on mobile.
