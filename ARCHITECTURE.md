# LocalForge — Architecture

LocalForge is a **small, local-only** frontend engineering setup. No cloud, no paid inference, no heavyweight agent framework. Everything substantial lives on `D:`.

```
D:\Local_Frontend_Inference
├─ runtime/ollama/        # independent COPY of Ollama 0.40.16 (CPU inference)
│  ├─ ollama.exe, lib/    # llama.cpp runners
│  ├─ tmp/                # process-scoped TMP/TEMP (keeps C: clean)
│  └─ server.log          # runtime stdout/stderr
├─ models/                # ISOLATED Ollama store (blobs + manifests), qwen3.5:4b-q4_K_M
├─ scripts/               # PowerShell: env/start/stop/status (process-scoped env, port 11435)
├─ agent/
│  ├─ localforge/         # the agent package
│  │  ├─ core.py          # config + safety boundary + schema validation + redaction
│  │  ├─ client.py        # Ollama HTTP client + evidence logging (redacted)
│  │  ├─ skills.py        # progressive skill selection (metadata + task keywords)
│  │  └─ agent.py         # orchestrator: task→skills→context→ops→validate→bounded repair
│  └─ run_task.py         # CLI entry point
├─ skills/                # compact Markdown skills with frontmatter (name/activation/priority)
├─ knowledge/             # reference notes (progressive-load, not injected wholesale)
├─ benchmark/             # bench.py harness + fixtures
├─ frontend/              # minimal Vite+React+TS scaffold + smoke project (M6/M8)
└─ evidence/              # preflight, benchmarks, agent_runs, isolation + handover reports
```

## Data flow (one agent task)
1. `run_task.py` loads a **task file** + a canonical **workspace** (a frontend project dir).
2. Git **pre-task checkpoint** (rollback anchor).
3. Agent selects up to **3 relevant skills** by keyword/metadata (never all skills).
4. Agent reads the workspace source files into a **budgeted context blob**.
5. Agent asks the local model for a **single JSON object** of file operations
   (`{summary, operations:[{op:"write", path, content}]}`) with `format=json`.
6. Output is **schema-validated** and every path is **boundary-checked** (no `..`, no absolute,
   no symlink/junction, no protected files, size-bounded) before any write.
7. Diffs are computed and saved; files are written.
8. **Allowlisted validation commands** (e.g. `tsc`, `vite build`, Playwright checks) run in the
   workspace. The model never runs shell.
9. On failure: **bounded repair** (≤3 attempts) feeds focused errors back to the model. If it
   still fails, **git rollback** to the last good checkpoint; evidence preserved.

## Isolation
- Runtime binds `127.0.0.1:11435`; process-scoped `OLLAMA_*` only; global env untouched.
- Model store is an independent byte-verified copy. ERP project is read-only (see evidence/ERP_ISOLATION_REPORT.md).
- CPU-only inference (no supported GPU on this host).

## Deliberately NOT built
Vector stores, databases, microservices, agent dashboards, or a general-purpose autonomous platform.
The flagship 3D landing page is produced later **by the local agent**, not during bootstrap.
