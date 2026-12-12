# TASK: Fix the button color-contrast (WCAG AA) in the Hero

An accessibility scan flagged a **serious color-contrast** violation: the hero button's text does not
meet the WCAG AA ratio of 4.5:1 against its background (the light-mode button background is too light
for white text).

## Requirements
- Edit `src/Hero.tsx` so the button text has **at least 4.5:1** contrast against the button background
  in **both** toggle states.
- Keep the button text white (`#ffffff`). Change the light-mode button background to a darker blue
  such as `#1e40af` (or darker) to reach ≥ 4.5:1. Ensure the dark-mode button also meets ≥ 4.5:1.
- Preserve everything else exactly: layout, headline, tagline, the `useState` toggle behavior, the
  `clamp()` fluid sizing, focus outline. Prop-less default export named `Hero`.

## Output
Return one JSON object with a single write operation for the complete corrected `src/Hero.tsx`.

## Acceptance
- `tsc --noEmit` passes and `vite build` passes.
- Button text contrast ≥ 4.5:1 in both states; the interactive toggle still works.
