# TASK: Customize the 3D scene

`src/Scene.tsx` is an existing, WORKING React Three Fiber scene. Make ONE meaningful customization and
return the complete corrected file. Change exactly these two things:

1. Replace the `<icosahedronGeometry args={[1.2, 0]} />` with a torus-knot:
   `<torusKnotGeometry args={[0.9, 0.3, 128, 16]} />`.
2. Change the `<meshStandardMaterial>` `color` to warm orange `"#f59e0b"`.

Keep EVERYTHING else exactly as-is and working: the typed `useRef<THREE.Mesh>`, the `useFrame`
rotation, the reduced-motion guard, ambient + directional lights, `dpr={[1,2]}`, responsive sizing,
and the WebGL-unavailable fallback. Do not add dependencies or change imports.

## Output
Return one JSON object with a single write operation for the complete `src/Scene.tsx`.

## Acceptance
- `tsc --noEmit` and `vite build` pass; the scene still renders animating geometry, stays responsive,
  honors reduced motion, and shows the fallback when WebGL is unavailable.
