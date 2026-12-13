# Demo A — KESTREL (premium technology: modular robotics)

Brief: `BRIEF.md` (fictional product; written as a prompt, contains no design decisions). Model:
qwen3.5:4b-q4_K_M, Lite profile, CPU. Copy, palette, art direction (the model chose **cinematic**) and
section intents are local-model output. Components and composition rules are the Claude-authored
foundation.

| Stage | Run | Calls | Tokens (prompt/gen) | Time | Result |
|---|---|---|---|---|---|
| Real local inference | `1_real_inference` (20261213_204517) | 7 (plan + 6 sections, no corrective) | 3264 / 1232 | 394.6 s | PASS on the first run: build + all 9 browser gates |
| Final (zero-token replay) | `2_final_replay` (20261213_205503) | 0 new | 0 / 0 | 37.7 s | PASS. Same model output; adds two deterministic fixes found while reviewing this page (quote echo dropped; cinematic hero stays dark on a dark palette) on the patched toolchain |

- Requirements extracted (0 tokens): 6 fixed slots, with an interactive **assembly** 3D hero
  (schema-locked) and the CTA "Request a pilot".
- Retrieval (MiniLM): `dir.technical`, `dir.cinematic`, `scene.assembly`, `show.cinematic`.
- Composition: fullbleed hero (exploded assembly), statement story, cards, cinematic showcase with an
  interface preview, timeline, monumental CTA.
- 3D gates on this page (assembly scene): canvas, decoded-pixel geometry, animation, responsive,
  reduced motion, pointer interaction, WebGL fallback, runtime errors: all pass.
- Screenshots (same accepted build): `2_final_replay/screenshot_{1440,768,375,dark_375}.png`.

**Final accepted build:** `3_final` (20261213_213048). This is the same recorded model output, replayed
at 0 tokens on the final foundation (sentence-aware copy clamp, mobile full-bleed scrim). Its desktop,
tablet, mobile and dark-mobile screenshots come from that one build.
