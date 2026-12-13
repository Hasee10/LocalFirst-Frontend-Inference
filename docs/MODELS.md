# Models, profiles and micromodels

LocalForge runs one local LLM through an isolated Ollama runtime on `127.0.0.1:11435`. Which model,
and how much it may generate per call, comes from a **profile**. Every profile uses the same project
format, the same planner, the same components and the same verification gates. Changing profile
changes the model and its budgets, nothing else.

## Profiles (`config/profiles.json`)

| | lite (default) | standard | pro |
|---|---|---|---|
| Intended hardware | CPU-only laptop, 8–16 GB RAM | ≥32 GB RAM or a mid-range GPU | dedicated GPU, ≥12 GB VRAM |
| Model | `qwen3.5:4b-q4_K_M` (**validated**) | engineer-configured (none preset) | engineer-configured (none preset) |
| Context | 4096 | 8192 | 16384 |
| Plan / section / refine cap (tokens) | 700 / 450 / 450 | 900 / 600 / 600 | 1200 / 900 / 900 |
| PATCH / CREATE cap | 500 / 1200 | 700 / 2000 | 1200 / 4000 |
| Call budget per page / refine | 24 / 6 | 30 / 8 | 40 / 10 |
| Vision critique | off | advisory | advisory |
| Design candidates | 3 | 3 | 4 |

Standard and Pro ship **without** a model on purpose. The engine refuses to run them until you name an
installed model. It never guesses a tag and never downloads anything.

### Choosing and validating a model

```powershell
.\scripts\forge.ps1 doctor                    # CPU, RAM, GPU/VRAM, disk, installed models, advice
.\scripts\forge.ps1 profile standard -Model <tag-you-installed> -NumCtx 8192
.\scripts\forge.ps1 doctor -Probe             # real checks against that model
```

Resolution order: `-Profile` on the command > `LF_PROFILE` / `LF_MODEL` / `LF_NUM_CTX` environment
variables (process-scoped) > `config/local.json` (per workstation, git-ignored) > the default (`lite`).

### Capability probes (`doctor -Probe`)

Each probe is a small, bounded, real inference call. Results go to `runtime/probes/`.

| Probe | Pass condition |
|---|---|
| availability | the tag is installed in the isolated store |
| structured_output | a JSON-schema constrained response parses and respects an enum |
| stop_reasons | a capped call reports `length`, a short one reports `stop` |
| streaming | NDJSON chunks arrive and the final record carries token counts |
| context_capacity | a code word at the start of a ~70%-of-context prompt is recalled, with the expected prompt tokens |
| image_input | (vision models only) a generated red image is described as red |

A model is **compatible** when availability, structured output, stop reasons and context capacity all
pass. Image input is advisory.

### Actual compatibility results

Only models actually installed on this laptop were tested.

| Model | Context | Probes (availability / structured / stop / streaming / context / image) | Gen speed | Compatible |
|---|---|---|---|---|
| qwen3.5:4b-q4_K_M | 4096 (lite) | 6/6 PASS (context: 2901 prompt tokens, code word recalled) | 6.21 tok/s | yes |
| qwen3.5:4b-q4_K_M | 8192 | 6/6 PASS (context: 5772 prompt tokens, recalled) | 5.16 tok/s | yes |

Evidence: `evidence/demos/G_portability/` (2026-12-13, i5-8350U, CPU only).

Larger models (9B, 14B+) have **not** been validated: this laptop has no GPU and 16 GB RAM, and the
brief forbids downloading large models here. The profile mechanism is ready for them, and they must
pass `doctor -Probe` on the target workstation.

## Specialist micromodels

LocalForge adds a specialist model only where it measurably beats a deterministic method. Decisions
and numbers live in `evidence/V4_REPORT.md`.

| Specialist | Status | Notes |
|---|---|---|
| Semantic retrieval (all-MiniLM-L6-v2, quantized ONNX, 23 MB) | **kept** (default when installed) | vs BM25 on 20 labelled briefs: Recall@5 0.54 vs 0.49, MRR 0.96 vs 0.89, art direction top-1 16/20 vs 12/20; 6 ms/query, +85 MB RAM; BM25 fallback when missing |
| Deterministic visual intelligence | always on | palette AA completion, direction systems, composition rules, scoring (`design_rules.py`) |
| Preference ranking | data collection only | `feedback.jsonl` per project; no model trained until real engineer feedback exists |
| Vision critique (existing qwen3.5 vision) | **not useful at 4B** | found 1 of 9 known defects on controlled web-UI fixtures, ~77 s/image; never a gate; no extra vision model downloaded |

### Optional retrieval model setup (other workstations)

```powershell
python -m pip install onnxruntime tokenizers numpy     # optional dependencies
# download the two pinned files listed in docs/ASSETS.md into:
#   models\micro\all-MiniLM-L6-v2\1110a243fdf4706b3f48f1d95db1a4f5529b4d41\
python benchmark\retrieval_bench.py                    # reproduces the comparison
```
