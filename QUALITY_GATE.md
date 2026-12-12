# QUALITY_GATE.md — verification gates (M7)

Every generated frontend task must pass these gates. Gates are run by the harness (CLI) and the
browser verifier (Playwright + axe-core). Results are saved as evidence; nothing is marked PASS
without a real run.

| # | Gate | How checked | Pass condition |
|---|------|-------------|----------------|
| 1 | Production build | `vite build` | exit 0 |
| 2 | TypeScript correctness | `tsc --noEmit` | exit 0, 0 errors |
| 3 | Browser runtime errors | Playwright: collect `console` + `pageerror` | none (error level) |
| 4 | Horizontal overflow | Playwright: `scrollWidth <= clientWidth` at each width | true at 375/768/1440 |
| 5 | Responsive layout | screenshots at 375/768/1440 | captured; no overflow |
| 6 | Keyboard interaction | Playwright: Tab reaches interactive els; focus visible | reachable + visible |
| 7 | Accessibility | axe-core scan | 0 serious/critical violations |
| 8 | Reduced motion | emulate `prefers-reduced-motion: reduce` | no large motion; no errors |
| 9 | WebGL fallback | force-disable WebGL where scene present | fallback renders, no crash |

## Repair policy
- Max **3** automatic repair attempts per task.
- If a repair fails or **introduces a regression**, stop, preserve evidence, roll back to the last
  good checkpoint, and report the limiting factor. Do not keep patching blindly.

## Vision critique (advisory only)
A local vision-model pass may critique screenshots **if** benchmark results show usable vision
performance. Its output is advisory — never treated as objective proof of aesthetic quality.
