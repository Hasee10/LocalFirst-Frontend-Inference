# LocalFirst V4 — Adaptive design intelligence: final report

Session date: 2026-12-13. Baseline: `a89be8c` (81 tests). Hardware: HP EliteBook 840 G5, i5-8350U
(4C/8T), 16 GB RAM, CPU-only, Windows 11. Model: `qwen3.5:4b-q4_K_M` on the isolated Ollama runtime
(127.0.0.1:11435). All demonstration content is local-model output; Claude authored the reusable engine
and foundation only (labelled in source). Every number below was measured in this session; anything not
measured is marked as such.

---

## 1. Root causes of the remaining visual-quality limits

| Limitation (V3) | Root cause | V4 change |
|---|---|---|
| Every site looked like the same template (HALCYON, AURELIS) | One fixed layout per section type, system fonts, one boxed 3D sculpture. The model could only change colours and copy. | Six art-direction systems (fonts, scale, case, radius, rules, buttons) chosen by the model. 3–6 compositions per section type picked deterministically per direction and content shape. Three scene families. |
| 3D read as an "object in a card" | The scene always rendered inside a rounded gradient box | Full-bleed hero and scene band with a transparent canvas, fog/ground matched to the band, scrims for legibility |
| Weak typographic identity | System font stacks only | Self-hosted OFL families (Archivo, Fraunces, Instrument Serif, Space Grotesk, JetBrains Mono, Inter) with per-direction scale and tracking |
| Showcase visuals were decorative | Three abstract charts | Interface preview, architecture diagram, exploded assembly (all labelled example data) |
| Empty navigation, generic footer | Nav only when the model supplied labels | Labels derived from section ids when absent; footer groups from nav |
| Planning failures discarded whole runs (MONOLITH) | Mandatory structure was only *asked for* in the prompt | Structure extracted from the brief and enforced by the schema (§2) |
| Model copy artefacts (identifier titles, token dumps, quote echoes, mid-sentence cuts) | No semantic cleanup after validation | Deterministic, logged cleanup at 0 tokens |

What remains: the 4B model's copy is competent but generic, it under-applies refinement requests
(Demo E), and it cannot critique screenshots (§4). Composition variety now comes from the engine, not
the model's taste. **No independent human visual review has been done; no rubric score is claimed.**

## 2. Architectural changes (all on `main`)

- **Requirement-driven planning** (`requirements.py`, `compose_page.py`). The brief is analysed before
  inference: page kind, numbered sections, count, per-section 3D, CTA. Conflicts stop at 0 tokens. The
  plan schema enforces structure: fixed slots with single-value type enums, a required hero object, or
  application lists. Enforcement was probed on Ollama 0.40.16 (`demos/monolith_fix/`). Recoverable
  defects are normalized and logged; requested 3D is schema-locked per section.
- **Deterministic visual intelligence** (`design_rules.py`): direction → compositions, background
  rhythm (relative to palette lightness), scene staging, candidate generation, heuristic score.
- **V4 foundation** (Claude-authored): `directions.ts`, `scenes/` (SceneHost + orbital / assembly /
  monolith, lazy-loaded), new hero and section variants, `motion.tsx` (reveal), `interface.tsx`
  (data table, form), new visuals.
- **Profiles + doctor** (`profiles.py`, `doctor.py`, `config/profiles.json`) with real capability probes.
- **Retrieval** (`retrieval.py`, `knowledge/design_registry.json`): MiniLM ONNX with BM25 fallback,
  ≤600 chars of guidance in the plan prompt.
- **CLI**: `explore`, `select`, `reject`, `adopt`, `status`, `profile`, `doctor -Probe`, `replay`
  (zero-token re-validation of a recorded run), `-Profile`. Streaming progress.
- **Safety fixes found during the session**: (a) rollback restored and deleted the *whole* workspace, and
  destroyed a file created mid-run; it now restores only files the run wrote (regression test).
  (b) Hand edits to the generated spec are protected. (c) Exports strip other projects' candidates.
- **Confidentiality**: private work only under git-ignored `projects/`; demo briefs moved to
  `examples/briefs`; generated spec untracked; `publish_demo.py` allowlist; tests against the real ignore
  rules.
- **Verifier**: scrolls pages before screenshots and axe, so revealed content is actually checked (it
  previously checked less than it appeared to); `interface.mjs`; `perf.mjs`.

## 3. Hardware profiles and compatibility (actual results)

See §G. Only `qwen3.5:4b-q4_K_M` is installed; standard/pro have **no** validated model on this laptop.

| Model | Context | availability | structured | stop reasons | streaming | context capacity | image | Gen tok/s | Compatible |
|---|---|---|---|---|---|---|---|---|---|
| qwen3.5:4b-q4_K_M (lite) | 4096 | PASS | PASS | PASS (length/stop) | PASS (19 chunks) | PASS (2901 prompt tok, recalled, 22 tok/s prompt eval) | PASS | 6.21 | **yes** |
| same model, standard-style context | 8192 | PASS | PASS | PASS | PASS | PASS (5772 prompt tok, recalled) | PASS | 5.16 | **yes** (8192 was "NOT validated" in V3) |

Profile mechanism (`demos/G_portability/profile_mechanism.txt`): an unconfigured `standard` profile
refuses to run instead of guessing; selecting an uninstalled model (`qwen3.5:9b`) is refused and nothing
is downloaded; process-scoped `LF_NUM_CTX` / `LF_PROFILE` overrides resolve correctly. Hardware report:
i5-8350U, 15.8 GB RAM, Intel UHD 620 (integrated; the Parsec virtual adapter is correctly not counted),
recommended profile **lite**. Larger models: **not validated** (not available on this hardware).
The first probe run reported a context FAIL caused by miscalibrated filler in the probe itself (2186 <
2293 target tokens, word recalled). The probe was fixed and re-run; both runs are kept in evidence.

## 4. Micromodel benchmarks

**B1 Retrieval** (`benchmark/retrieval_bench.py`, 20 briefs, 54 registry entries; labels written by
Claude before any method ran: evidence, not independent ground truth):

| | Recall@5 | nDCG@5 | MRR | Recall@8 | Direction top-1 | Scene family top-1 | Latency | Extra RAM | Load |
|---|---|---|---|---|---|---|---|---|---|
| keyword (V3 method) | 0.433 | 0.501 | 0.771 | 0.510 | 11/20 | 6/10 | 0.05 ms | 0.2 MB | 0 s |
| BM25 | 0.490 | 0.585 | 0.892 | 0.577 | 12/20 | 6/10 | 0.09 ms | 0.1 MB | 0 s |
| **MiniLM (q-uint8 AVX2 ONNX)** | **0.540** | **0.635** | **0.963** | **0.655** | **16/20** | **8/10** | 6.0 ms | 85 MB | 1.0 s |

Paired Recall@5, MiniLM vs BM25: 9 wins / 5 losses / 6 ties. **Kept** as the default retriever (BM25
fallback; engine works without it). Disk: 23.5 MB (budget 500 MB). Not tested: BGE-small (not
needed after MiniLM met the bar). Downstream: in Demos A/C the retrieved ids matched the
brief (cinematic + assembly; data-table + interface), and the model chose those directions. That is
consistent, not a controlled A/B.

**B2 Deterministic visual intelligence**: always on (palette AA completion, direction systems,
composition rules, rhythm, copy cleanup). It is proved by tests (`test_v4.py`, `test_planning.py`) and by
the demos' logged decisions.

**B3 Preference intelligence**: `feedback.jsonl` per project with features, score, failed checks,
verification result, reason, and time to decision. **No ranker trained** (no real engineer data).

**B4 Vision** (`benchmark/vision_bench.py`, 10 browser-rendered web-UI fixtures, schema-constrained):
qwen3.5 4B found **1 of 9** known defects (overlap), 0 correct top-1, 5 false claims, and mostly empty
answers. It took 77 s per image. **Not useful**: vision critique stays off on Lite and is never a gate. No
extra vision model was downloaded.

## 5. Evidence that retained specialists help

- MiniLM: +5.0 pt Recall@5, +5.0 pt nDCG@5, +7.1 pt MRR, +4 directions and +2 scene families correct at
  top-1 vs BM25 (§4).
- Requirement extraction + schema slots: MONOLITH's real rerun produced a correct 6-section plan on the
  first call with 0 normalizations (V3: ERROR). The replay of the failed V3 plan recovers with 2 logged
  normalizations and no extra call (`test_monolith_replay_*`).
- Deterministic cleanup: MONOLITH 3 token-dump meta items + 1 identifier title; KESTREL and MONOLITH
  quote echoes, all at 0 tokens and logged.

## 6. Websites (screenshots: desktop / tablet / mobile / dark-mobile from the same accepted build)

| Demo | Folder | Direction (model) | Notes |
|---|---|---|---|
| A — premium technology | `demos/A_kestrel/2_final_replay/` | cinematic | full-bleed exploded assembly 3D, interface showcase, timeline |
| B — architectural studio | `demos/B_monolith/4_final_replay/` | swiss | monumental type, orbital 3D, ruled index, statement editorial |
| C — functional interface | `demos/C_harborline/2_final_replay/` | technical | sortable/filterable table, validated form, example-data labels |
| D — exploration | `demos/D_explore/` | cinematic / technical / luxe | 3 candidates of A's content, 0 tokens |

A and B differ in direction, typography, hero composition, scene family, palette and section layouts.

## 7. Inference efficiency (actual, Lite profile)

| Run | Calls | Prompt tok | Generated tok | Wall time | Target |
|---|---|---|---|---|---|
| MONOLITH V3 (failed) | 1 | 469 | 450 | 117 s | — |
| MONOLITH rerun, 6 sections | 7 | 3490 | 1319 | 608.7 s | ≤2000 gen ✓ |
| KESTREL, 6 sections | 7 | 3264 | 1232 | 394.6 s | ≤2000 gen ✓ |
| HARBORLINE, 3 sections | 4 | 1450 | 1140 | 290.5 s | — |
| Section refine (Demo E) | 1 | 251 | 102 | 74.5 s | ≤300 gen ✓ |
| Explore (3 candidates) | 0 | 0 | 0 | build + shots | 0 ✓ |
| Replay (re-validate recorded run) | 0 | 0 | 0 | 35–40 s | 0 ✓ |
| Deterministic edits | 0 | 0 | 0 | — | 0 ✓ |

No corrective retries were used in any demo (`-MaxRepairs 0`). Hard call budgets: 24/page, 6/refine.
Simple PATCH (target ≤400) was not re-measured this session; V2 measured 133 tokens.

## 8. Browser performance (lab, this laptop, headless Edge, software WebGL)

Profiles: desktop 1440×900 unthrottled. Mobile 375×812 with 150 ms RTT and 1.6 Mbps down, at CPU 4×
throttle (low-end emulation applied to an already low-end laptop CPU) and at 1× (network only).
Headless Edge uses software WebGL (no GPU). `frontend/tests/perf.mjs`; raw: `benchmarks/perf/`.

| Site | Profile | FCP ms | LCP ms | CLS | Long tasks ms | Max interaction ms (lab INP proxy) | JS transferred | FPS scene in view / away | Errors | Overflow |
|---|---|---|---|---|---|---|---|---|---|---|
| A KESTREL (3D) | desktop (cpu 1x) | 744 | 744 | 0.0001 | 750 | 64 | 1003 KB | 60 / 60 | 0 | no |
| A KESTREL (3D) | mobile (cpu 4x) | 12132 | 12132 | 0.0001 | 12351 | 376 | 1003 KB | 2 / 46 | 0 | no |
| B MONOLITH (3D) | desktop (cpu 1x) | 636 | 1468 | 0.0002 | 684 | 64 | 1003 KB | 60 / 60 | 0 | no |
| B MONOLITH (3D) | mobile (cpu 4x) | 10972 | 10972 | 0.0008 | 7989 | 432 | 1003 KB | 5 / 59 | 0 | no |
| C HARBORLINE (no 3D) | desktop (cpu 1x) | 616 | 616 | 0.0106 | 0 | 72 | 191 KB | 60 / 60 | 0 | no |
| C HARBORLINE (no 3D) | mobile (cpu 4x) | 10672 | 10672 | 0.0002 | 4765 | 1672 | 191 KB | 48 / 60 | 0 | no |
| A KESTREL (3D) | mobile network-only (cpu 1x) | 1480 | 1480 | 0.0001 | 575 | 64 | 1003 KB | 60 / 60 | 0 | no |
| C HARBORLINE (no 3D) | mobile network-only (cpu 1x) | 1500 | 1500 | 0.0008 | 190 | 64 | 191 KB | 60 / 60 | 0 | no |

Findings:
- **Desktop and network-throttled mobile meet the targets**: LCP 0.6–1.5 s (≤2.5 s), CLS ≤ 0.011
  (≤0.1), worst lab interaction 64–72 ms (≤200 ms), 60 FPS, zero errors, zero overflow.
- **4× CPU low-end emulation fails LCP (10.7–12.1 s) and interaction latency (376–1672 ms).** The
  bottleneck is client-side rendering: React must download and execute before first paint, and 3D adds
  main-thread work. three.js is already split into a lazy 830 KB chunk (the main bundle is 191 KB).
  Recommended next step, **not implemented**: prerender (SSG) the static page so first paint needs no JS.
- 3D: adaptive quality dropped the canvas to DPR 1 under load. Offscreen suspension is proven: with the
  scene scrolled away FPS recovers from 2–5 to 46–59 under 4× throttle. Smooth 60 FPS on capable hardware
  is shown on this laptop's unthrottled desktop profile, even with software WebGL.
- These are lab numbers from one machine; they do **not** establish field Core Web Vitals.

## 9. Regression and safety

Python: **152/152** model-free tests pass (baseline 81). Frontend `tsc` clean. Browser gates (9) pass on every accepted demo and on three
foundation fixtures. The 3D gates (8) pass on the assembly scene. `interface.mjs`: 7/7.
New regression coverage: confidentiality (real ignore rules), project isolation, export isolation,
manual-edit preservation (spec and generated file), transactional persistence, failed-plan / failed-build
rollback, concurrent human work preserved, workspace boundaries (existing), requirement conflicts, plan
replay.

## 10. Remaining security risks

- Application-level path enforcement, **not** an OS sandbox; generated code is untrusted until reviewed.
- Pre-V4 fictional demo briefs/specs remain in public git history (no rewrite by policy; no client data).
- Committer identity and local paths are visible in public evidence.
- npm audit: **0** vulnerabilities after upgrades (`security/npm_audit_v4.txt`); dependency risk changes
  over time; re-audit before releases.
- The optional MiniLM ONNX model is loaded by onnxruntime from `models/micro` (hash-pinned, Apache-2.0).

## 11. Acceptance matrix

| Item | Result | Evidence |
|---|---|---|
| MONOLITH preserved before changes | ✅ | `projects/monolith/preserved/` (private), `demos/B_monolith/1_original_failure` |
| MONOLITH root cause fixed, replay without extra call, real rerun | ✅ (rerun found a 2nd, rendering defect; fixed; accepted via 0-token replay) | `demos/B_monolith/`, `test_planning.py` |
| Phase A profiles, probes, doctor, manual override, no auto-download | ✅ (lite validated; standard/pro unvalidated: no hardware) | `demos/G_portability/`, `test_profiles.py` |
| B1 retrieval benchmark (≥20 briefs) and decision | ✅ MiniLM kept | `benchmarks/retrieval_bench.json` |
| B2 deterministic visual intelligence | ✅ | `design_rules.py`, tests |
| B3 preference collection, no fabricated training | ✅ | `preferences.py`, `demos/D_explore/` |
| B4 vision benchmark before any new model | ✅ (not useful: 1/9; no new model) | `benchmarks/vision_bench.json` |
| C1–C5 composition, typography/assets, 2 new 3D families, motion, visuals | ✅ implemented + gate-verified | foundation, `docs/DESIGN_REGISTRY.md`, `docs/ASSETS.md` |
| D candidate exploration at 0 extra tokens | ✅ (heuristic ranking does not discriminate) | `demos/D_explore/` |
| E efficiency targets (≤2000 page, ≤300 refine, 0 deterministic) | ✅ 1232–1319 / 102 / 0 | §7 |
| F performance benchmark | ⚠ desktop + network-throttled mobile pass; 4× CPU emulation fails LCP/INP | §8 |
| F dependency vulnerabilities | ✅ 5 → 0 | `security/npm_audit_v4.txt` |
| G CLI + docs | ✅ | `scripts/forge.ps1`, `docs/` |
| Confidentiality isolation + tests | ✅ | `test_confidentiality.py`, `docs/SECURITY.md` |
| Demo A premium technology | ✅ real inference, first run | `demos/A_kestrel/` |
| Demo B distinct professional site | ✅ (via 0-token replay of real inference) | `demos/B_monolith/` |
| Demo C functional interface | ✅ (real behaviour, mock data, labelled) | `demos/C_harborline/` |
| Demo D creative exploration | ✅ 0 extra tokens | `demos/D_explore/` |
| Demo E targeted refinement + preservation | ✅ (model applied the request partially) | `demos/E_refine/` |
| Demo F independent export with runtime stopped | ✅ | `demos/F_export/` |
| Demo G model portability (available models only) | ✅ | `demos/G_portability/` |
| 85/100 independent human visual review | ⬜ **not done**; no score claimed | — |
| Fresh-workstation validation / three-engineer pilot | ⬜ not done | — |
| ERP unchanged | ✅ | §16 |

## 12. Three-engineer onboarding

1. Each engineer: independent install per `docs/QUICKSTART.md` (Node, Python, Git, the isolated runtime,
   the model, `npm ci`), then `forge.ps1 doctor`.
2. Stronger workstation: install a model into the isolated runtime, `forge.ps1 profile standard -Model
   <tag>`, `forge.ps1 doctor -Probe` must report `compatible=True`.
3. Read `docs/PROMPT_PLAYBOOK.md`, generate one of its 12 prompts, explore, select, refine, export.
4. Contribute components via `docs/ENGINEER_GUIDE.md` → Extending the registry (fixture + gates).
5. Pilot: each engineer records select/reject reasons; review `feedback.jsonl` after the pilot before
   considering a trained ranker.

## 13. Independent offline operation (after Claude is closed)

`docs/QUICKSTART.md` → "Offline check after setup". Demo F (§11) executed the export half of that
procedure in this session.

## 14. Known limitations and unimplemented features

- No independent human visual review, fresh-workstation pilot, or three-engineer pilot yet. **Not
  enterprise-ready** by the brief's own criteria.
- Standard/pro profiles are unvalidated (no larger model on this hardware).
- Vision critique: not useful at 4B (§4).
- The heuristic candidate score does not discriminate between good candidates (all scored 100 in Demo D).
- Application pages: single-page layouts only (metrics / table / form / text); no routing, auth or
  persistence.
- The 4B model under-applies refinement requests (Demo E kept old descriptions).
- Scroll-driven 3D is implemented (assembly explode, monolith rise); the 3D gate verifies render,
  animation and pointer interaction, but not scroll response specifically.
- `catalog.ts` (V3 section metadata) is not updated for V4 variants; `knowledge/design_registry.json`
  is the current description.
- PATCH/CREATE token efficiency was not re-measured this session.

## 15. Git

Single repository, single branch `main`, no force-push, no history rewrite, no new branches or
worktrees. Session commits: `0ad56ab` → `ae00b8e` → `eaa0fee` → `4cf4743` → `dc42b35` → `c930360`
→ c930360 → the commit adding this report (its SHA and sync status are printed by
`git log -1 && git status -sb`; verified equal to `origin/main` at hand-off). Excluded from git:
weights, runtime, `node_modules`, caches, `projects/` (private), `exports/`, raw run logs, and the
MiniLM model files.

## 16. ERP preservation

Read-only re-check at 2026-12-13T21:51 (`evidence/erp_check_v4.json`): manifests SHA-256
`D84267E5DF12E19A` / `2FCBA4E039B23928` / `0BFD9B30A103A15F`, **identical** to the pre-baseline. Blobs: 14
files. The size reads 5.909 GB (decimal) = 5.503 GiB, identical to the baseline's 5.503 figure. Global
`OLLAMA_*` user/machine variables are identical to the baseline. Shared runtime `D:\Ollama` is still
0.40.16. No process is listening on the ERP port 11434. No git command was run inside the ERP folder,
and nothing was written there.

---

# Release gate addendum (2026-12-13, after `1439821`)

## R1. Low-end mobile performance: methodology, bottleneck, fix

**Benchmark validity.** The profile was unchanged: 375x812, CPU throttled 4x through CDP, 150 ms RTT,
1.6 Mbps. Two checks were added, without changing any threshold:
- A static control page with no JS paints at **600 ms** under the identical profile, so the environment
  can paint quickly.
- This host's Lighthouse-style CPU benchmark index is ~3,700–3,980 unthrottled and **~350 at 4x**
  (`benchmarks/perf_after/host_benchmark_index.jsonl`). Lighthouse documents its default 4x multiplier
  as calibrated for a high-end desktop host, so on this laptop the profile emulates a considerably weaker
  device than Lighthouse's default mobile run. The thresholds stay as defined; results below are
  reported against them unchanged.

**Bottleneck (`frontend/tests/perf_diag.mjs`).** HTML, CSS and JS had all arrived by ~0.9 s, but the page
was client-rendered: `#root` stayed empty until the bundle downloaded, executed and React rendered, so
nothing painted for 6–12 s. Bisection after the fix showed that the remaining cost is the emulated CPU's
style, layout and paint of a normal-sized page. A tiny body with the same CSS paints at 1.0 s, the full
page without CSS at 2.8 s, the full page at ~4.5 s. No single CSS feature dominates: backdrop-filter,
text-wrap, @font-face count and content-visibility were each tested; system fonts saved ~0.5 s.

**Changes (no framework migration):**
1. **Build-time prerender + hydration.** `frontend/src/entry-server.tsx` + `frontend/scripts/prerender.mjs`
   render the active PageSpec into `dist/index.html` (plus title, description, and preloads of the two
   basic-Latin faces the direction uses). `main.tsx` hydrates; candidate previews render client-side.
2. **No reveal flash.** Content in the first viewport is marked shown in a layout effect before the
   motion hide rule applies, so prerendered text never disappears during hydration.
3. **Deferred WebGL with poster.** three.js loads after `window.load`, at idle, near the viewport, behind
   an on-brand SVG poster of the same size (no layout shift). Save-Data keeps the poster.
4. **Measured-capability 3D.** DPR drops below ~40 FPS; on-demand rendering applies if still below ~20 FPS
   (pointer/scroll still update the scene). Offscreen suspension is unchanged.
5. Table filtering uses `useDeferredValue` (keeps typing responsive on long tables; no measurable gain here).
6. Font preload bug fixed (it initially preloaded `latin-ext` faces, ~100 KB wasted).

**Before/after**, same accepted specs, zero new inference; every clean run shown:

| Site | Profile | LCP before | LCP after (each clean run) | LCP median after | Max interaction before | after (runs) | CLS before / after (worst) | FPS in view before / after |
|---|---|---|---|---|---|---|---|---|
| KESTREL | desktop (no throttle) | 744 ms | 620 / 612 ms | **616 ms** | 64 ms | 56 / 48 ms | 0.0001 / 0 | 60 / 60 / 60 |
| KESTREL | mobile 4x CPU + 1.6 Mbps | 12132 ms | 4112 / 4688 ms | **4400 ms** | 376 ms | 112 / 168 ms | 0.0001 / 0 | 2 / 4 / 10 |
| MONOLITH | desktop (no throttle) | 1468 ms | 656 / 608 ms | **632 ms** | 64 ms | 56 / 72 ms | 0.0002 / 0 | 60 / 60 / 60 |
| MONOLITH | mobile 4x CPU + 1.6 Mbps | 10972 ms | 3968 / 5404 ms | **4686 ms** | 432 ms | 168 / 192 ms | 0.0008 / 0 | 5 / 14 / 8 |
| HARBORLINE | desktop (no throttle) | 616 ms | 756 / 524 / 668 ms | **668 ms** | 72 ms | 136 / 88 / 80 ms | 0.0106 / 0 | 60 / 60 / 60 / 60 |
| HARBORLINE | mobile 4x CPU + 1.6 Mbps | 10672 ms | 9488 / 7276 / 3444 ms | **7276 ms** | 1672 ms | 672 / 968 / 1656 ms | 0.0002 / 0.0068 | 48 / 59 / 60 / 55 |
| KESTREL | mobile network-only (1x CPU) | - | 1040 ms | **1040 ms** | - | 64 ms | - / 0 | - |
| MONOLITH | mobile network-only (1x CPU) | - | 1196 ms | **1196 ms** | - | 64 ms | - / 0 | - |
| HARBORLINE | mobile network-only (1x CPU) | - | 884 ms | **884 ms** | - | 40 ms | - / 0 | - |

HARBORLINE on the 4x profile is unstable even when run alone. Across all 8 clean samples on the final
code (3 benchmark runs above, 2 further benchmark runs and 3 timeline runs) LCP ranges 3.4–9.5 s,
median **5.0 s**. In every case LCP equals first paint, so this is paint-scheduling variance in throttled
headless Edge, not a late element.

**Verdict:**
- **Improved.** Low-end LCP fell 53–64% (from ~10.7–12.1 s to medians of ~4.4–5.0 s). KESTREL and MONOLITH
  interaction latency now meets ≤200 ms on the 4x profile (112–192 ms). CLS is 0 to 0.007 everywhere.
  Desktop LCP is 0.6–0.8 s, and network-only mobile LCP is 0.9–1.2 s. One small regression, within target: HARBORLINE desktop interaction is 80–136 ms (72 ms before), consistent with hydration work that the CSR build did not do.
- **Still failing:** LCP ≤ 2.5 s on the 4x profile (all three sites), and HARBORLINE interaction on the
  4x profile (672–1656 ms: focusing the filter input costs ~290 ms alone on the emulated CPU). Smooth
  3D on that profile is also not achieved (4–14 FPS); on-demand mode protects interactivity instead.
- No functionality was removed. 9 browser gates pass on all three builds; the 3D gates pass (8/8,
  `verify3d` now waits for the deferred canvas and still requires real rendering); interface checks pass
  (7/7).
- Found along the way: on the dark band the assembly scene's ring, pins and cap were nearly invisible
  (band-coloured or fully metallic without an environment). Fixed, plus a subtle idle "breathing" of the
  layers, which is off under reduced motion. The animation gate prompted the inspection; its threshold
  was not changed.

## R2. Reproducible engineer installation

`scripts/setup.py` (wrapper `setup.ps1`) is idempotent, resumable, and explicit about every download. It:
- reuses an existing Ollama binary (`--ollama-bin`, recorded in the ignored `config/local.json`) or copies
  a runtime;
- copies the model with per-blob SHA-256 verification, or pulls it only with `--pull-model`;
- runs `npm ci`, checks for Edge (`--install-chromium` otherwise), and optionally installs MiniLM
  project-locally (`runtime/pylib`, pinned, hash-checked);
- sets the profile and runs doctor. Global Ollama settings are never touched.

`stop-runtime.ps1` now stops only the PID this install started, and only if it listens on 11435, so a
shared binary (e.g. the ERP runtime) is never matched. The isolated fresh-clone test and the defect it
found are in `install_test/README.md`. That test is **not** a second workstation.

## R3. Final verification

| Check | Result |
|---|---|
| Regression tests | **160/160** (152 + 8 setup tests); 160/160 also inside the fresh clone |
| Export without AI | KESTREL (3D) export: build + 9 browser gates + 3D gates PASS with the runtime down; fresh-install HARBORLINE-style export: PASS |
| Dependency security | `npm audit`: 0 vulnerabilities (`security/npm_audit_release.txt`) |
| Confidentiality | test suite passes against real ignore rules; the fresh clone's `git status` stays clean after setup + generation |
| Accepted projects / manual edits | MONOLITH spec byte-identical to the Demo E accepted spec (manual edit + refined process intact); KESTREL and HARBORLINE specs untouched except zero-token replays |
| ERP | re-verified read-only (`erp_check_release.json`): manifests, 14 blobs / 5,909,097,435 bytes, global env identical; nothing on 11434 |
| Git | main only, no force-push |

## R4. Remaining release blockers

1. **Independent three-engineer pilot** (including at least one real second workstation) has not
   happened. Enterprise readiness is **not** claimed.
2. Independent human visual review (85/100 rubric): not done; no score claimed.
3. Low-end mobile (4x profile): LCP ~4.4–5.0 s median vs the 2.5 s target; HARBORLINE interaction still
   above 200 ms; 3D below 30 FPS. Next options (not implemented): reduce main-thread rendering cost
   further (smaller DOM per section, fewer layers of colour-mix and filters on low-end), or serve a
   lighter variant to devices that report low capability.
4. Standard/pro profiles: no larger model validated (no suitable hardware here).
