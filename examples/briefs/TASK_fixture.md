# TASK: Responsive card gallery (isolated browser-verification fixture)

Write the single file `src/Fixture.tsx`. `src/App.tsx` already renders `<Fixture />`.

## Requirements
- `Fixture` is a prop-less default-export React component.
- Render a gallery of **8 cards**, each with a short title and a one-line description.
- It MUST have **no horizontal overflow** at 375 / 768 / 1440 px. The row/grid of cards must wrap or
  reflow — do not use a fixed-width non-wrapping row wider than the viewport. Prefer CSS grid
  `repeat(auto-fit, minmax(...))` or flex-wrap, with a 16px minimum side gutter.
- Accessible: semantic headings, strong text contrast (≥ 4.5:1), real text (no images needed).
- Plain React + inline styles only. No new dependencies. No `import` except `react` (and none needed).

## Output
Return one JSON object with a single write operation for the complete `src/Fixture.tsx`.

## Acceptance
- `tsc --noEmit` passes, `vite build` passes.
- No horizontal overflow at 375 / 768 / 1440; accessibility scan clean.
