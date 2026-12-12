# TASK: Compact interactive 3D scene (React Three Fiber)

Write the single file `src/Scene.tsx`. `src/App.tsx` already renders `<Scene />`.
Keep it COMPACT (it must fit a small context budget) but complete.

## Requirements
- Prop-less default export named `Scene`. Use the already-installed `@react-three/fiber` (and
  `@react-three/drei` if helpful). Do NOT add dependencies.
- Render a real WebGL scene with **procedural geometry** (e.g. an icosahedron, torus knot, or box) —
  a mesh built from a three.js geometry, with a **material** and **lighting** (ambient + one directional
  or point light).
- **Continuous rotation** of the mesh via `useFrame` (rotate on every frame).
- **Responsive sizing:** the `<Canvas>` fills its container (width 100%, height 100vh or a fixed vh);
  cap device pixel ratio with `dpr={[1, 2]}`. No horizontal overflow at 375/768/1440.
- **Reduced motion:** if `window.matchMedia('(prefers-reduced-motion: reduce)').matches`, do NOT animate
  (render the mesh static).
- **WebGL-unavailable fallback:** before rendering the Canvas, detect WebGL support (try to get a
  `webgl` context from a throwaway canvas); if unavailable, render a plain `<div>` with a short text
  message instead of the Canvas (no crash).
- Resource cleanup is handled by R3F on unmount; do not leak timers/listeners you add.

## Output
Return one JSON object with a single write operation for the complete `src/Scene.tsx`.

## Acceptance
- `tsc --noEmit` and `vite build` pass.
- A sized WebGL canvas renders animating geometry (frames change over time).
- No horizontal overflow at 375/768/1440; reduced-motion renders without errors; WebGL-disabled shows
  the fallback text.
