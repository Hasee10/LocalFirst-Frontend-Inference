# DESIGN_STANDARDS.md — the LocalForge quality bar

These are the standards the agent's skills encode and the verification engine checks. The aim is
**premium, original, intentional** frontend — not templated defaults.

## Visual
- Deliberate type scale (one expressive display face + one readable text face); consistent rhythm.
- Restrained, intentional color with sufficient contrast (WCAG AA: 4.5:1 body, 3:1 large text/UI).
- Generous, consistent spacing scale (e.g. 4/8px base). No cramped or arbitrary gaps.
- Motion with purpose: easing, staggering, and state transitions that aid comprehension, never gratuitous.

## Layout & responsiveness
- Must work at **375 / 768 / 1440 px** with **no horizontal overflow** and a sensible 16px side gutter.
- Fluid, content-aware layouts (grid/flex, clamp-based type) over fixed pixel breakpoints where possible.

## 3D / Three.js
- React Three Fiber + Drei. Keep scenes lean (geometry/material reuse, instancing where it helps).
- Respect device limits: cap DPR, lazy-init heavy scenes, dispose on unmount.
- **Graceful WebGL fallback** (static/reduced experience) when context is unavailable.

## Accessibility
- Full keyboard operability; visible focus; logical tab order; semantic HTML and ARIA only where needed.
- Honor `prefers-reduced-motion` (disable/limit non-essential animation).
- Zero serious/critical axe-core violations.

## Performance (measured, not assumed)
- Production build succeeds; no runtime console errors.
- Avoid shipping large redundant UI libraries. Prefer the smallest correct dependency set.

## Correctness
- TypeScript compiles with no errors. Components are self-contained and reuse existing conventions.
