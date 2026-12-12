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

## React Three Fiber in TypeScript — CRITICAL conventions (get these right or tsc fails)
- Inside `<Canvas>`, use **lowercase intrinsic elements**, NOT imported three.js classes:
  `<mesh>`, `<icosahedronGeometry args={[1, 0]} />`, `<meshStandardMaterial color="#888" />`,
  `<ambientLight />`, `<directionalLight position={[2, 2, 2]} />`. Never `<Mesh>` / `<IcosahedronGeometry>`.
- Do **not** import geometry/material/mesh from `three` or `@react-three/drei` to use as JSX tags.
  Use `import * as THREE from 'three'` only for TYPES.
- Type refs: `const ref = useRef<THREE.Mesh>(null)`, then guard `if (ref.current) ref.current.rotation.y += 0.01`.
- `useFrame` and `Canvas` come from `@react-three/fiber`. Exactly one default export per file.
- Generic pattern:
  `<Canvas dpr={[1,2]}><ambientLight/><directionalLight position={[2,2,2]}/><mesh ref={ref}><icosahedronGeometry args={[1,0]}/><meshStandardMaterial color="#6ea8fe"/></mesh></Canvas>`

**Acceptance criteria**
- Scene renders without console errors; fallback path works with WebGL disabled; no runaway memory.
