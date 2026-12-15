# LocalForge — Prompt playbook

How to write briefs that produce distinctive, correct sites from a small local model.

> **Applications** (dashboards, analytics tools, admin portals) have their own brief rules and examples:
> `docs/APPLICATIONS.md`, `examples/briefs/BRIEF_app_quantix.md`, `examples/briefs/BRIEF_app_sentinel.md`.

## How the engine reads your brief

Before any model call, LocalForge reads the brief deterministically (zero tokens) and pulls out the
**mandatory structure**:

| You write | The engine enforces |
|---|---|
| A numbered list after the word "sections" (`1. Cinematic hero with interactive orbital 3D.`) | Exactly that many sections, in that order, with the inferred section types. The model cannot drop, reorder or retype them. |
| "Create six sections" | The count. If it contradicts the numbered list, the run stops **before** inference with a clear message. |
| "3D", "WebGL", "orbital", "exploded", "sculpture" on a section line | That section must include interactive 3D in the requested family (orbital / assembly / monolith). |
| `Primary CTA: Request a pilot` and `URL: https://…` | The CTA label and link, used in nav, hero and closing section. A missing CTA section is added. |
| `Page type: application`, or words like dashboard / console / admin | An application layout: metrics, data tables, forms. No marketing hero is forced. |

Everything else is creative and is decided by the model: brand voice, palette, art direction, headlines,
copy, which layout fits, scene material and lighting.

**How section lines map to types:** hero → `hero`. Introduction, story, about, manifesto → `editorial`.
Capabilities, features, services, modules → `feature-grid`. Showcase, projects, portfolio, case studies
→ `showcase`. Process, stages, steps, workflow, timeline → `process`. Metrics, KPIs, figures →
`metrics`. Conversion, contact, call to action → `cta`. Table, records, queue → `data-table`. Form,
intake, request → `form`. A line that matches none of these stops the run with a message asking you to
rephrase it.

## A good brief has

- Brand, what it is, and who it is for.
- Art-direction words. They steer the direction (swiss, cinematic, editorial, architectural, luxe,
  technical), so be specific: "Swiss editorial, oversized type" beats "modern".
- The sections, as a numbered list when the structure matters.
- A primary CTA and URL.
- The facts the model may use, and the sentence "Do not invent customers, awards, revenue,
  testimonials or statistics." The model is told never to invent figures; give it real ones if you
  want a metrics section.

Keep it between 10 and 30 lines. Longer briefs cost prompt tokens on every section call.

## Template

```markdown
Brand: <BRAND>
Industry: <one line>
Audience: <who decides>

Create a <kind of site>.

Art direction:
- <direction words: e.g. Swiss editorial / cinematic dark / luxe minimal>
- <type feeling>
- <motion feeling>

Create <N> coherent sections:
1. <Hero, and what visual it needs (e.g. interactive exploded 3D assembly)>
2. <...>
N. Final conversion section.

Include navigation and footer.

Primary CTA: <label>
URL: <https://...>

Facts you may use: <...>. Do not invent customers, awards, revenue, testimonials or statistics.
```

## Twelve practical prompts

Each is a complete brief. Save one as `projects/<name>/BRIEF.md` and run
`.\scripts\forge.ps1 generate projects\<name>\BRIEF.md <name>`.

1. **Hardware launch (cinematic, assembly 3D):**
   Brand KESTREL, modular warehouse picking arm. Dark night-shift atmosphere. Sections:
   1. hero with interactive exploded 3D assembly, 2. product story, 3. core modules, 4. showcase with
   an interface preview of the fleet software, 5. deployment process in three stages, 6. conversion.
   CTA "Request a pilot". *(Full text: `examples/briefs/BRIEF_demoA_kestrel.md`.)*
2. **Architecture studio (Swiss, orbital or monolith 3D):**
   Brand MONOLITH, digital architecture studio. Swiss editorial, oversized architectural typography,
   near-black / ivory / silver. Six sections: cinematic hero with interactive orbital 3D, studio
   introduction, capabilities, selected conceptual projects, three-stage process, conversion.
3. **Developer API (technical):**
   "Brand RELAY, a payments API that routes requests across providers. Technical, mono, data-forward.
   Sections: 1. hero, 2. capabilities, 3. showcase with an architecture diagram of the gateway,
   4. integration process in four steps, 5. conversion. CTA 'Read the docs'."
4. **Luxury hospitality (luxe):**
   "Brand SOLENNE, a twelve-room hotel on a cliff. Luxe minimal, light serif, calm, sunset tones.
   Sections: 1. hero, 2. the house story, 3. rooms showcase, 4. dining editorial, 5. booking
   conversion. No 3D."
5. **Literary foundation (editorial):**
   "Brand THE MARGIN FUND. Editorial magazine feel, serif display, pull quotes. Sections: 1. hero,
   2. mission statement, 3. funded programmes, 4. how grants work in three stages, 5. donate."
6. **Real-estate district (architectural, monolith 3D):**
   "Brand NORTHWARD QUARTER, a mixed-use district. Architectural blueprint direction, uppercase
   display. Sections: 1. hero with an interactive architectural 3D field, 2. vision, 3. buildings
   showcase, 4. construction phases timeline, 5. enquiries."
7. **Cybersecurity platform (technical, metrics from facts):**
   "Brand BASTION. Facts: 24/7 SOC; ISO 27001 certified; 40 detection rules shipped monthly.
   Sections: 1. hero, 2. metrics from the facts above, 3. protection layers with an architecture
   diagram, 4. capabilities, 5. demo request."
8. **Internal operations dashboard (application):**
   `Page type: application`. "HARBORLINE OPS for freight dispatchers: 1. key shift metrics, 2. a
   shipments table with status, origin, destination and ETA, filterable and sortable, 3. a dispatch
   request form." *(Full text: `examples/briefs/BRIEF_demoC_ops.md`.)*
9. **Clinic admin (application, accessibility-first):**
   `Page type: application`. "CLINICA DESK: 1. today's KPIs, 2. appointments table with patient
   initials only, time and status, 3. new-patient intake form. Must meet WCAG AA."
10. **AI research lab (cinematic, orbital 3D):**
    "Brand PARALLAX LAB. Abstract, intelligent, cinematic. Sections: 1. hero with interactive
    orbital 3D, 2. research philosophy, 3. research areas, 4. selected publications showcase,
    5. careers conversion."
11. **Food and wine magazine (editorial):**
    "Brand TERROIR QUARTERLY. Warm, tactile editorial. Sections: 1. hero, 2. this season's story,
    3. featured stories gallery, 4. subscribe."
12. **Smart-home device (cinematic, assembly 3D + interface):**
    "Brand HALO HUB. Sleek consumer hardware. Sections: 1. hero with interactive exploded 3D of the
    device layers, 2. features, 3. app interface showcase, 4. setup in three steps, 5. buy now."

## Exploring alternatives

After a page is accepted, `.\scripts\forge.ps1 explore <name>` renders three compositions of the
**same content** in different art directions, at zero inference cost. Pick one with
`select <name> <N> "why"`. Your reasons are stored locally to improve ranking later.

## Writing refinement requests

Put the request in a small `.md` file inside the project folder and pass it to `refine`.

- **Deterministic, 0 tokens (no section id needed):** "Change the accent to #1F6F5C." ·
  "Make it spacious density." · "Use a serif font."
- **One section, one model call (pass the section id):** "Rewrite the hero: a punchier headline under
  seven words and a sharper one-sentence lede." · "Make the process three stages, not four."

Other sections and your manual edits in `page.spec.json` stay byte-identical.

## Tips

- If a numbered item is rejected as unmappable, rephrase it using the words in the mapping above.
- Be explicit about 3D *per section*: "hero with interactive exploded 3D" is enforced; "3D somewhere"
  is only a hint.
- Real facts make strong metrics sections; without facts, ask for no metrics.
- A section that feels generic is usually cheaper to refine than to regenerate.
