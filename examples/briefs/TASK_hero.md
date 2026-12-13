# TASK: Responsive hero section with a meaningful interactive element

Write the single file `src/Hero.tsx`. `src/App.tsx` already imports and renders `<Hero />`, so you
only create this one component.

## Requirements
- `src/Hero.tsx` exports a default React function component named `Hero`.
- `Hero` takes **no props** (App renders `<Hero />` with none). Keep ALL state inside the component
  with `useState`. Do not define a props type/interface.
- It must contain:
  - A clear headline and a short supporting sentence.
  - A **meaningful interactive element**: a real `<button>` that, using React `useState`, toggles the
    hero between two visible states (for example two alternating taglines, or a light/dark accent).
    The visible text or color must actually change when the button is clicked.
- Responsive with **no horizontal overflow** at 375 / 768 / 1440 px. Use fluid sizing (`clamp()`) and
  a 16px minimum side gutter. Center the content.
- Accessible: real `<button>` with a clear label, semantic `<h1>`, strong text contrast.
- Plain React + inline styles only. Do **not** add dependencies or import anything except `react`.

## Output
Return one JSON object with a single write operation for `src/Hero.tsx` containing the complete file.

## Acceptance
- `tsc --noEmit` passes and `vite build` passes.
- Clicking the button changes visible state.
- No horizontal overflow at 375 / 768 / 1440.
