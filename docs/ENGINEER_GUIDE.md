# LocalForge — Engineer guide

For the frontend engineers who run the engine day to day. Everything goes through one script,
`.\scripts\forge.ps1`. You do not need to know Python, Ollama or inference parameters.

## Applications (dashboards, analytics, admin portals)
Application briefs (`Page type: application`, or dashboard / console / admin / portal wording) produce an
**ApplicationSpec** rendered by `src/foundation/app`. Workflow, brief rules, refinement costs, the backend
adapter and extension points: **`docs/APPLICATIONS.md`**. Widget ids for `refine` are listed by `forge.ps1 status`.

## Mental model

- **The brief fixes the structure; the model makes the creative decisions.** Numbered sections, counts,
  required 3D and the CTA are read from the brief deterministically and enforced. The local model
  chooses the voice, palette, art direction, headlines and copy. It never writes JSX, CSS or Three.js.
- **Deterministic code composes the page.** It validates every model response, completes the palette
  so contrast meets WCAG AA, picks section layouts that suit the art direction and the content
  (`agent/localforge/design_rules.py`), and assembles the Claude-authored components (the *registry*).
- **A real browser is the judge.** Nothing is accepted unless it builds and passes the browser gates
  (axe accessibility, keyboard focus, responsive overflow, reduced motion, WebGL fallback, runtime
  errors, dark scheme). A failed run restores the previous files and leaves the project untouched.
- **Projects are private.** Each project lives in `projects/<name>/` (git-ignored): brief, accepted
  `page.spec.json`, candidates, feedback, history. The shared app previews the **active** project.
  **Export** produces a standalone app that builds without any AI runtime.

## Commands

| Command | What it does | Inference |
|---|---|---|
| `doctor [-Probe]` | Hardware, toolchain, installed models, profile advice. `-Probe` runs real capability checks on the model. | probe only |
| `profile [lite\|standard\|pro] [-Model tag] [-NumCtx N]` | Show or set this workstation's model profile. | none |
| `new NAME` | Create a project (refuses to overwrite). | none |
| `generate BRIEF.md PROJECT` | Plan and generate a complete site. | 1 plan + 1 per section |
| `preview PROJECT` | Make a project active and browser-verify it. | none |
| `refine PROJECT REQUEST.md [SECTION]` | Change one section, or a deterministic global edit. | 0 or 1 call |
| `explore PROJECT [-Candidates N]` | Alternative compositions of the accepted content, with screenshots and a ranking. | none |
| `select PROJECT N [REASON]` / `reject …` | Accept or reject a candidate; the decision is logged locally. | none |
| `adopt PROJECT` | Import hand edits made in `src/generated/pageSpec.ts` into the project. | none |
| `export PROJECT OUTDIR` | Standalone buildable copy. | none |
| `status [PROJECT]` / `list` | Profile, active project, page summary, recent history. | none |
| `start` / `stop` / `verify` | Runtime control; re-verify the current app. | none |

Common options: `-NoBrowser` (build only), `-Profile NAME` (one run), `-MaxRepairs 0|1`,
`-Corrective` (allow one logged corrective retry per call), `-Force` (overwrite hand edits).

Advanced single-file modes are also available: `compose BRIEF.md`, `patch src/File.tsx TASK.md` and
`create src/File.tsx TASK.md`.

## A typical session

```powershell
.\scripts\forge.ps1 new storefront
# write projects\storefront\BRIEF.md (see docs/PROMPT_PLAYBOOK.md)
.\scripts\forge.ps1 generate projects\storefront\BRIEF.md storefront
.\scripts\forge.ps1 explore storefront            # 3 compositions, 0 tokens, screenshots
.\scripts\forge.ps1 select storefront 2 "stronger hierarchy"
.\scripts\forge.ps1 preview storefront            # builds + verifies the selected design
.\scripts\forge.ps1 refine storefront projects\storefront\REFINE_hero.md hero
.\scripts\forge.ps1 export storefront D:\handoff\storefront
```

Screenshots from `preview` land in `evidence\verify\<timestamp>\`. Candidate screenshots land in
`projects\<name>\candidates\<N>\`. Both locations are git-ignored.

## What a run costs (Lite profile, this laptop)

The current laptop is an i5-8350U CPU with no GPU, running qwen3.5 4B at about 5–6 generated tokens/s.

- Full six-section site: 7 calls. See `evidence/` reports for measured tokens and durations per demo.
- One-section refine: 1 call. A deterministic refine (colour, density, font) costs 0 calls.
- Explore, select, preview, export: 0 calls.
- A hard call budget applies to every run (24 per page, 6 per refine on Lite). There are no hidden
  retries. `-MaxRepairs 0` (the default) means no corrective inference at all.

## What is preserved

- **Refine** rewrites only the named section. All other sections in `page.spec.json` stay identical,
  including any you edited by hand.
- **Manual edits to `page.spec.json`** are the supported way to hand-tune content. The engine reads
  that file. It never regenerates sections you did not name.
- **Manual edits to `src/generated/pageSpec.ts`** are detected. `generate`, `refine` and `preview`
  refuse to overwrite them until you run `adopt PROJECT` (imports them into `page.spec.json`) or pass
  `-Force` (discards them).
- **Component source** under `frontend/src/foundation/` is never written by generation. The model's
  only write target in page mode is `src/generated/pageSpec.ts`.
- **Failed runs** restore the pre-run files from a snapshot (not git), and the project's spec and
  history are saved only after the build and browser gates pass.

## Extending the registry (new sections, scenes, visuals)

1. **Write the component** in `frontend/src/foundation/sections/` (or `scenes/` for 3D). Use the CSS
   variables (`--lf-ink`, `--lf-accent`, `--lf-display`, …) so it follows every art direction. Wrap
   children in `<Reveal>` for motion, and give 3D a `SceneHost` so fallback, reduced motion,
   offscreen suspension and cleanup come for free.
2. **Register it**: `SECTION_RENDERERS['my-type'] = MyComponent` in `sections/registry.tsx`. Only
   registered types ever render.
3. **Teach the planner**: add the type to `agent/localforge/requirements.py` (type lists and the
   line rules that map brief wording to it), give it a schema + validator in `compose_page.py`
   (`section_schema` / `validate_section`), and add guidance to `SECTION_GUIDANCE`.
4. **Let the composer place it**: add variant preferences per direction in `design_rules.RULES`.
5. **Describe it for retrieval**: add an entry to `knowledge/design_registry.json`.
6. **Prove it**: add a case to `agent/tests/fixtures_foundation.py`, run the Python tests, then render
   the fixture through `scripts/verify-frontend.ps1`. All gates must pass at 375, 768 and 1440 px.

Keep components presentational and data-driven. If a component needs data from an API, see below.

## Backend integration

Generated sites are static React apps; data in the spec is content or clearly labelled example data.
To connect a real API:

- **Tables:** replace the `rows` prop with data you fetch. The simplest route is a wrapper in your
  exported app: `const rows = useFetchedRows(); <DataTable config={{...cfg, rows, exampleData: false}} />`.
  The sorting, filtering and status pills keep working.
- **Forms:** set `action` in the form section's spec to your endpoint (the form then POSTs natively
  after client-side validation), or replace `onSubmit` in `sections/interface.tsx` in your export with
  your API client. Until then the form says plainly that nothing was sent.
- Do this in the **exported** copy (or in a component you own). The engine never rewrites exports.
- Never put secrets in the frontend. Call your backend, and let it hold credentials.

## Builds are prerendered

`npm run build` now also renders the active page to static HTML (`frontend/scripts/prerender.mjs`), and
the browser hydrates it. Content is readable before JavaScript runs, and 3D loads later behind a poster.
If you add a section component, keep its first render deterministic, with no `window`/`document` access
during render (use effects). A hydration mismatch shows up as a console error, which fails the browser
gates.

## Models and profiles

`lite` is the default (validated on this laptop). On a stronger workstation:

```powershell
# install a larger local model into the isolated runtime yourself, then:
.\scripts\forge.ps1 profile standard -Model <installed-tag> -NumCtx 8192
.\scripts\forge.ps1 doctor -Probe        # must report compatible=True before you rely on it
```

Nothing downloads automatically. See `docs/MODELS.md` for the profiles, the probes and the optional
retrieval micromodel.

## Concurrency and limits

- One generation at a time per machine. CPU inference serves one model and one request.
- The shared app previews one project at a time; `preview` switches it. Project specs never overwrite
  each other.
- For a team, use independent installs, one per engineer. This laptop is not validated for three
  concurrent users.
