# Schema-enforcement probe (Ollama 0.40.16, qwen3.5:4b-q4_K_M, 2026-12-13)

Purpose: confirm which JSON-schema structures the installed runtime actually enforces before relying on
them for mandatory page structure (MONOLITH fix).

| Structure | Adversarial prompt | Output | Enforced |
|---|---|---|---|
| Fixed slot object `slots.s1..s3`, each `type` a single-value enum (hero / editorial / cta) | "sections of type scene, metrics, scene" | s1=hero, s2=editorial, s3=cta (104 tok, stop, 37 s) | YES |
| `array` with `minItems: 4, maxItems: 4` | "exactly one item 'a'" | 4 items (32 tok, stop, 9 s) | YES |

Conclusion: explicitly requested section lists are enforced with fixed slots (count, order, types);
free lists use enums + min/maxItems. Semantic validation still runs on every response.
