---
name: animation-motion
activation: animation, motion, transition, animate, easing, stagger, parallax, scroll, reduced-motion
priority: 2
---
# Animation & motion

**Do**
- Motion with intent: reveal hierarchy, guide attention, confirm state. Keep it subtle and fast (150–400ms).
- Prefer transform/opacity (GPU-friendly). Use consistent easing.
- Always honor `prefers-reduced-motion: reduce` — disable or minimize non-essential motion.
- If using a lib, prefer a small one (`motion`/Framer) and only where justified; CSS transitions first.

**Avoid**: animating layout properties (width/top), gratuitous parallax, motion that blocks interaction.

**Acceptance criteria**
- Reduced-motion users get a calm experience; no jank; animations serve comprehension, not decoration.
