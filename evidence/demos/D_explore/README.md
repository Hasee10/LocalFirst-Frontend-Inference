# Demo D — creative exploration from one content plan (KESTREL)

Command: `forge.ps1 explore kestrel`. Input: KESTREL's accepted page, i.e. the local model's content plan
and copy from Demo A. **Additional inference: 0 calls, 0 tokens.** The whole run, including one build and
9 screenshots, is deterministic.

| # | Direction | Hero | Story | Modules | Showcase | Process | CTA | Heuristic score |
|---|---|---|---|---|---|---|---|---|
| 1 | cinematic (the model's choice) | fullbleed exploded 3D | statement | cards | cinematic | timeline | monumental | 100 |
| 2 | technical | offset + details panel | statement | ruled index | alternating | list | split | 100 |
| 3 | luxe | offset | centered column | cards | staggered gallery | list | monumental | 100 |

Candidates differ in type system (grotesk / mono / light serif), hero composition, section layouts,
rhythm and button shape, not only colour (`compare_1440.png`, and `<N>/screenshot_{375,768,1440}.png`).
All 3 rendered with zero runtime errors and zero horizontal overflow at 3 widths (`shots.json`).

**Ranking limitation:** the deterministic heuristic (contrast, variety, rhythm, CTA position, nav,
paragraph length, scene count) scored all three 100. It filters out broken compositions but does not
rank good ones aesthetically. Ties keep the model's own direction first, and the human decides. That is
why `select`/`reject` record the decision, reason, time to decision and a feature vector
(`feedback_records_example.json`; these two records are mechanism tests by Claude, labelled as such).
No ranking model is trained until real engineer decisions exist.
