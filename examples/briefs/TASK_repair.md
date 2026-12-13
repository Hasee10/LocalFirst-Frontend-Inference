# TASK: Repair the failing Hero component

`src/Hero.tsx` currently fails to compile (`tsc --noEmit` and `vite build` fail with a TypeScript
error). Diagnose the error from the current file and fix it.

## Requirements
- Return the complete corrected `src/Hero.tsx`.
- Make the **smallest** change needed to resolve the compile error — preserve the existing design,
  layout, text, and the interactive `useState` button behavior.
- Do not add dependencies or change the component's public shape (still a prop-less default export
  named `Hero`).

## Acceptance
- `tsc --noEmit` passes and `vite build` passes.
- The interactive button still toggles visible state.
