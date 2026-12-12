---
name: threejs-engineering
activation: three.js, threejs, webgl, 3d, r3f, react-three-fiber, drei, canvas, shader, mesh, scene
priority: 1
---
# Three.js engineering (React Three Fiber)

**Do**
- Use `@react-three/fiber` + `@react-three/drei`. Wrap scenes in `<Canvas>`; cap `dpr={[1, 2]}`.
- Reuse geometries/materials; use instancing for repeated meshes; keep polycount modest.
- Lazy-init heavy scenes; `dispose()` on unmount; avoid per-frame allocations in `useFrame`.
- Provide a **WebGL fallback** (static content) when context is unavailable.
- Respect `prefers-reduced-motion`: pause/slow auto-animation.

**Avoid**: uncapped DPR, giant textures, new objects each frame, blocking the main thread on load.

**Acceptance criteria**
- Scene renders without console errors; fallback path works with WebGL disabled; no runaway memory.
