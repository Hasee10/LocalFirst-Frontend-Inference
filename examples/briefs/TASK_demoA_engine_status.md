# CREATE demo (Slice 1 / Demo A): EngineStatus

Create `src/EngineStatus.tsx`: a small, self-contained status panel for the local engine.

Requirements:
- `export default function EngineStatus()` with NO props.
- React with `useState`, and Tailwind utility classes only (no inline `style` objects).
- Outermost element fills the viewport: `min-h-screen`, background `#F3F1EB`, text `#101214`.
- Center the content; constrain width (e.g. `max-w-xl mx-auto`); horizontal padding `px-6` (>=16px gutter).
- A small label `LOCAL ENGINE` and a heading `Engineered to run on your machine.`
- One real `<button type="button">` labelled `Show details` / `Hide details` that toggles a details
  region with `useState`. The button MUST set `aria-expanded` and control the region via `aria-controls`.
- The button MUST have a clearly visible keyboard focus style, e.g.
  `focus:outline focus:outline-2 focus:outline-offset-2 focus:outline-[#101214]`.
- When expanded, show exactly these facts as a list (do not invent or add any others):
  - `Model: Qwen 3.5 4B`
  - `Endpoint: 127.0.0.1:11435`
  - `Compute: CPU only`
- Must stack cleanly on mobile with no horizontal overflow at 375 / 768 / 1440 px.

Hard constraints:
- NO inline SVG, icons, `<path>`, images, or data URIs.
- NO animations, gradients, theme toggle, or new dependencies.
- NO invented product claims, model names, metrics, or marketing copy beyond the text above.
- Keep it under 45 lines. Return the complete source of `src/EngineStatus.tsx` only.
