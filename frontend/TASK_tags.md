# TASK: Single-line category toolbar (isolated overflow fixture)

Write the single file `src/Tags.tsx`. `src/App.tsx` already renders `<Tags />`.

## Requirements
- `Tags` is a prop-less default-export React component.
- Render **14 buttons** in a **single horizontal row** (do NOT wrap them onto multiple lines). Each
  button is labelled with a multi-word category, e.g. "Web Development", "Machine Learning",
  "Cloud Infrastructure", "Data Engineering", "Product Design", "Security", "Mobile Apps", … (invent
  the rest). Give each button comfortable padding so the row is wide.
- The buttons are real `<button>` elements with readable labels and strong contrast.
- Keep the row on one line.
- The PAGE must not have horizontal overflow at 375 / 768 / 1440 px.

## Output
Return one JSON object with a single write operation for the complete `src/Tags.tsx`.

## Acceptance
- `tsc --noEmit` and `vite build` pass.
- No horizontal overflow of the page at 375 / 768 / 1440 px; accessibility scan clean.
