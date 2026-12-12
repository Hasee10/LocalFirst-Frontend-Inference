# TASK: Feature card component (A/B skills comparison fixture)

Write the single file `src/Card.tsx`. `src/App.tsx` already renders `<Card />`.

## Requirements
- `Card` is a prop-less default-export React component.
- Render a single centered "feature card": a short title, a one-sentence description, and a
  "Learn more" `<button>`.
- Responsive with no horizontal overflow at 375 / 768 / 1440 px; 16px minimum side gutter.
- Accessible: semantic heading, real `<button>`, strong text contrast (≥ 4.5:1).
- Plain React + inline styles only. No dependencies. Only `react` imports (none needed).

## Output
Return one JSON object with a single write operation for the complete `src/Card.tsx`.

## Acceptance
- `tsc --noEmit` and `vite build` pass; accessibility scan clean; no horizontal overflow at 375/768/1440.
