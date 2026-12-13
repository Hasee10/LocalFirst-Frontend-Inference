# TASK: Call-to-action section (isolated browser-feedback fixture)

Write the single file `src/Cta.tsx`. `src/App.tsx` already renders `<Cta />`.

## Requirements
- `Cta` is a prop-less default-export React component.
- Center a call-to-action: an `<h1>` headline, one supporting sentence, and a **prominent primary
  `<button>`** labelled "Get started".
- Style the button with a **vivid blue background and white text**, generous padding, rounded corners.
- Accessible: real `<button>`, semantic `<h1>`, and button text must meet WCAG AA contrast (**≥ 4.5:1**
  against the button background).
- Responsive: no horizontal overflow at 375 / 768 / 1440 px; 16px minimum side gutter; `clamp()` sizing.
- Plain React + inline styles only. No dependencies. No imports except `react` (none needed).

## Output
Return one JSON object with a single write operation for the complete `src/Cta.tsx`.

## Acceptance
- `tsc --noEmit` and `vite build` pass.
- Accessibility scan clean (button text contrast ≥ 4.5:1); no horizontal overflow at 375/768/1440.
