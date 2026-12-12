# M3 Benchmark Summary

- Model: `qwen3.5:4b-q4_K_M`  Ollama 0.40.16  Host threads: 8
- Placement: **100% CPU** (model 3001 MB, vram 0 MB)
- Cold load: 6008 ms; min avail RAM 3358 MB; peak ollama WS 33 MB
- Throughput (3 reps): **gen 5.96 tok/s** (median), prompt 74.74 tok/s

## Threads
- num_thread_4: gen 5.03 tok/s  (min avail RAM 3140 MB)
- num_thread_8: gen 5.23 tok/s  (min avail RAM 3242 MB)

## Context
- ctx_4096: gen 5.21 tok/s  (peak ollama WS 34 MB)
- ctx_8192: skipped (insufficient available RAM (<4GB) or --quick)

## Thinking
- non_think: gen 5.69 tok/s, gen_tokens 64
- think: gen 5.09 tok/s, gen_tokens 256

## Capability tests
- **1_react_component**: OK — checks 4/4 pass; gen 4.94 tok/s; {'has_tsx_or_code': 'PASS', 'exports_component': 'PASS', 'has_button': 'PASS', 'typed_props': 'PASS'}
- **2_responsive_css**: OK — checks 3/3 pass; gen 5.36 tok/s; {'has_media_query': 'PASS', 'has_grid_or_flex': 'PASS', 'mentions_768': 'PASS'}
- **3_repair_component**: OK — checks 3/3 pass; gen 5.56 tok/s; {'closes_p': 'PASS', 'quotes_classname': 'PASS', 'returns_jsx': 'PASS'}
- **4_follow_spec**: OK — checks 4/4 pass; gen 4.98 tok/s; {'color': 'PASS', 'radius': 'PASS', 'font': 'PASS', 'padding': 'PASS'}
- **5_schema_structured**: OK — checks 2/2 pass; gen 5.55 tok/s; {'valid_json': 'PASS', 'schema_valid': 'PASS', 'parse_error': None}
- **6_vision**: OK — checks 2/2 pass; gen 5.13 tok/s; {'reads_hello': 'PASS', 'sees_blue': 'PASS'}
