# LocalForge — PROMPT PLAYBOOK

How to write briefs that produce distinctive, on-brand sites from the local 4B model.

## A good brief has
- **Brand + one-line what-it-is** and **who it's for**.
- **Tone / identity** words (e.g. "warm industrial", "nocturnal and technical", "editorial and calm").
  These drive the model's color, type and layout choices — the engine is not hardcoded to any look.
- **The sections you want**, loosely (hero, features, metrics, process, editorial, showcase, CTA…).
- **A primary link** (used for CTAs).
- **Facts the model may use** — and an explicit "invent nothing else". The model is grounded; give it
  the real numbers (uptime, scale, certifications) rather than letting it guess.

Keep it to ~6–12 lines. The model plans the page, then writes each section; you refine afterwards.

## Template
```markdown
# BRIEF: <BRAND>

Brand: <BRAND> — <one line on what it is>.
Audience: <who>. Tone: <2–4 identity words>.
Identity: <surface mood, accent direction, type feel>.

Build a complete site with: <hero, ..., CTA>.

Primary link: https://example.com/<brand>

Facts you may use (invent nothing else):
- <fact>
- <fact>
```

## Worked examples (different business categories)
**Industrial hardware** (warm, confident, 3D centerpiece):
> Brand: AURELIS — a premium industrial sensor platform for factory floors. Tone: warm, precise,
> industrial. Build a hero, capabilities, metrics, a 3-step deploy process, a showcase and a CTA.
> Facts: 50,000+ sensors deployed; 99.98% uptime; sub-10 ms telemetry.

**Enterprise data platform** (dark, cool, editorial):
> Brand: HALCYON — enterprise data orchestration for engineering teams. Tone: calm, authoritative.
> Identity: dark nocturnal surface, cool luminous accent, editorial typography. Build a hero, an
> editorial approach section, a capabilities grid, an architecture process, proof metrics, a CTA.
> Facts: 200+ connectors; 12 PB/day; SOC 2 Type II.

**Fintech / trust** (restrained, serif, metrics-forward):
> Brand: MERIDIAN — settlement infrastructure for banks. Tone: trustworthy, understated. Identity:
> ivory surface, deep navy ink, one restrained accent, serif display. Build a hero, metrics, an
> editorial trust section, a process, a CTA. Facts: 99.999% availability; 40+ markets; ISO 27001.

**Developer tool** (energetic, grotesk, showcase-heavy):
> Brand: FORGEKIT — a CLI build system. Tone: fast, technical, playful-but-pro. Build a hero, a
> feature grid, a showcase of use cases, metrics, a CTA. Facts: 3× faster cold builds; 1M+ installs.

## Writing refinement requests
Put the request in a small `.md` file and pass it to `refine`.
- **Deterministic (0 tokens):** "Change the accent to #1F6F5C." · "Make it spacious." · "Use a serif display."
- **Model, one section** (pass the section id): "Rewrite the hero: punchier headline under 7 words and a
  sharper one-sentence lede." · "Make the metrics section lead with the uptime number."

## Tips
- Ask for the identity you want ("dark", "serif", "centered") — the model honours mood strongly.
- Give real facts; the validator and the model both avoid inventing product claims.
- If a section feels generic, refine just that section rather than regenerating the page.
- Two different briefs should give two genuinely different sites (layout, type, color, 3D). If they
  don't, make the identity words more specific.
