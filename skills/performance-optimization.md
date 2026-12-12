---
name: performance-optimization
activation: performance, perf, bundle, lazy, load, optimize, fps, memory, lighthouse, speed
priority: 2
---
# Performance optimization (measured)

**Do**
- Measure before optimizing. Keep the dependency set minimal; avoid large redundant UI libs.
- Code-split heavy/3D sections (`React.lazy`, dynamic import). Defer offscreen work.
- Optimize media (right size, modern formats). Avoid layout shift (reserve space).
- For 3D: cap DPR, throttle `useFrame` work, dispose resources.

**Avoid**: premature caching/memoization, adding libraries for one helper, shipping unused code.

**Acceptance criteria**
- Production build succeeds; no runtime console errors; no obvious main-thread stalls on load.
