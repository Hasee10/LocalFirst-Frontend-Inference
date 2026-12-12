# ROADMAP.md

## Bootstrap (this session) — stand up LocalForge
M0 preflight → ERP isolation → M1 runtime → M2 model → M3 benchmark → M4 agent → M5 knowledge/skills
→ M6 frontend foundation → M7 verification → M8 autonomous acceptance → M9 handover.

See `STATUS.md` for live status and `evidence/` for proof.

## After bootstrap — toward the flagship 3D landing page
The flagship page is built **by the local agent**, not by Claude. Suggested path:

1. **Warm-up tasks** — have the agent generate several small components (hero, nav, card grid,
   animated CTA) and pass all quality gates. Build confidence in the loop.
2. **Design brief** — write a concrete creative brief (narrative, palette, type, motion language,
   the interactive 3D centerpiece) in a task file. Keep it specific and measurable.
3. **Section-by-section generation** — generate one section per task (layout → content → 3D scene
   → motion), verifying each before moving on. Avoid one giant generation.
4. **3D centerpiece** — R3F scene with lean geometry, capped DPR, reduced-motion + WebGL fallback.
5. **Integration pass** — assemble sections, run the full verification pipeline at 375/768/1440.
6. **Human review** — aesthetics and originality are judged by a person; vision-model critique is
   advisory only.

## Explicit non-goals
No general-purpose autonomous platform; no databases/vector stores/microservices/agent dashboards.
Keep LocalForge simple, reproducible, and local.
