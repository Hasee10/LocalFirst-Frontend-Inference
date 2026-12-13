# Demo E — targeted refinement with preservation proof (MONOLITH)

1. **Manual change** (by the engineer, in `projects/monolith/page.spec.json`):
   `capabilities.items[0].title = "Experience Design (hand-tuned by engineer)"`. Fingerprints of every
   section and of the global tokens/nav/footer were taken (`before.json`).
2. **Natural-language refinement** of one section: `REFINE_process.md`, section `process`, via
   `forge.ps1 refine monolith projects\monolith\REFINE_process.md process`.
3. **Result** (`run/`, 20261213_210450): 1 inference call, **251 prompt / 102 generated tokens**,
   74.5 s, build + 9 browser gates PASS, persisted after acceptance.

`after_comparison.json`:

| Check | Result |
|---|---|
| Sections changed | `process` only |
| Sections byte-identical | hero, intro, capabilities, selected, cta |
| Global tokens, nav, footer | identical |
| Manual edit | intact ("Experience Design (hand-tuned by engineer)") |
| Composition | `timeline` variant kept (refine does not reshuffle layout unless asked) |

**Quality note:** the model renamed the stages after deliverables (Deconstruct/Architect/Deploy →
Blueprints/Frameworks/Interfaces), but reused the previous descriptions instead of rewriting them. So the
request was only partially applied. That is a limit of the 4B model at this budget, not a preservation
failure. A second, more specific request (or editing the spec by hand) is the remedy.

Lite target for a typical section refinement: ≤300 generated tokens. Measured: 102.
