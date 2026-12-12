---
name: accessibility
activation: accessibility, a11y, aria, keyboard, focus, contrast, screen reader, axe, wcag, semantic
priority: 1
---
# Accessibility

**Do**
- Semantic HTML first (`button`, `nav`, `main`, headings in order). ARIA only to fill real gaps.
- Full keyboard operability: logical tab order, visible focus ring, no keyboard traps.
- Contrast WCAG AA (4.5:1 body, 3:1 large/UI). Don't rely on color alone.
- Label controls; `alt` for meaningful images; respect `prefers-reduced-motion`.

**Avoid**: `div` buttons without roles/handlers, removing focus outlines, icon-only controls with no label.

**Acceptance criteria**
- axe-core: 0 serious/critical violations; every interactive element reachable and operable by keyboard.
