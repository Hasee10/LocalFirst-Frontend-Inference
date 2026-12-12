# Generation Engine V2 — Root-Cause Diagnosis

_Evidence-backed. Baseline inspected: `main` @ 3abf958. Three independent failed Hero.tsx runs._

## 1. What actually failed (primary evidence)

| Attempt | Runner | Mode | p/g tok | Elapsed | Outcome | Evidence |
|---|---|---|---|---|---|---|
| 1 | run_task.py | JSON-wrapped | 3105/2800 | 793.6 s | truncation → JSONDecodeError | `agent_runs/20261212_195656` |
| 2 | run_task.py | JSON-wrapped | 3544/2800 | 785.5 s | truncation → JSONDecodeError | `agent_runs/20261212_202704` |
| 3 | run_single.py | raw source | 475/1000 | 228.5 s | output cap reached, discarded | `agent_runs/20261212_210437` |

All three asked for essentially the same LOCALFIRST hero.

## 2. The single decisive cause: self-generated boilerplate exhausts the output budget

Every attempt emitted the **identical GitHub "octocat" `<svg><path d="M12 2C6.477 2 …z">`** — ~730
characters (~250–400 output tokens) of memorized path data — even in attempt 3 whose prompt
**explicitly said "No SVG, icons"**. That one path is the budget killer:

- **Attempt 3 (raw, 1000-tok cap):** the SVG alone pushed generation past the cap before the right
  panel was even started. `truncated: true`, incomplete source correctly discarded.
- **Attempts 1–2 (JSON, 1400-tok cap):** same SVG, plus JSON-escaping overhead (`\"`, `\n`), plus a
  full design-intelligence skill + all project files in context (1627–1917 **prompt** tokens). Output
  truncated mid-string → invalid JSON.

Confirmed secondary findings:
- **Negative constraints are unreliable at 4B.** "No SVG / No animations" were ignored
  (`animate-pulse`, octocat SVG both appeared).
- **The hidden JSON-recovery call is pure waste.** Attempt 2's `_fixjson` call re-ran a *full* 1400-tok
  / ~377 s generation and truncated again at nearly the same place — **and hallucinated a wrong model
  name, `Llama-3-8B`**, when the task said "Qwen 3.5 4B / 4.2B". A second unsupervised full generation
  does not fix a budget problem; it doubles the cost and adds a fabrication risk.
- **Not a transport/stall bug.** The `num_predict` clamp from the prior milestone works; these runs
  reached the model, ran to the cap, and failed deterministically. The problem is *what* the model
  chose to spend tokens on.

## 3. Why "bigger budget" / "simpler prompt" is the wrong fix (per brief)

At ~6 gen tok/s, every 400 wasted boilerplate tokens is ~65 s. Raising the cap lets the model emit
*more* boilerplate and fabrications unsupervised; simplifying the prompt does not stop it reaching for
the octocat path from memory. The budget is not too small — **full-file free generation is the wrong
unit of work for a 4B model on this host.**

## 4. Direction (detail in the design note)

Stop asking the 4B model to emit complete JSX/SVG/CSS. Give it three narrower jobs:
- **CREATE** — small novel files, raw output, hard rejection of boilerplate + truncation (no recovery).
- **PATCH** — tiny exact-match edits to existing files (text/tokens/classes/props), deterministic apply.
- **COMPOSE** — model emits only a small, schema-constrained **spec** (layout/palette/copy/stats/scene);
  deterministic code assembles verified, Claude-authored primitives. The octocat SVG is authored once in
  a vetted primitive and referenced by name — the model never regenerates 730 chars of path data again.

All three reuse the existing snapshot → apply → build + browser-gate → bounded-repair → rollback loop.

## 5. Runtime capability — verified, not assumed (2026-12-12)

Probed the live endpoint `127.0.0.1:11435` (Ollama **0.40.16**) with a schema in the `format` field:

- **Schema-constrained decoding is honored.** A 2-field schema with an `enum` returned a valid object
  (`{"accent":"#FF6B00","layout":"split"}`), `enum` respected, in **24 generated tokens**,
  `done_reason=stop`, 17.2 s incl. cold load. Command + result in this run's shell log.
- **Implication:** PATCH and COMPOSE will request output with a strict JSON **schema** (not free
  `format:"json"`), so the grammar guarantees well-formed, bounded JSON. This removes the need for the
  wasteful hidden `_fixjson` recovery call entirely for those modes.
- Streaming (`stream:true`) is available for progress, but with `stream:false` we already capture exact
  `eval_count` / `done_reason`; progress visibility will come from per-call stop-reason + token logging.

