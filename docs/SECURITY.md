# LocalForge — SECURITY

This is an internal tool that runs a local model and writes frontend source. The guarantees below are
real but bounded; read "What is NOT claimed".

## Boundaries (enforced in code, not trusted to the model)
- **Workspace confinement:** the model's file operations are validated structured ops confined to an
  allowlisted workspace subtree (`src/`). Path traversal, absolute paths, drive letters, and
  symlink/junction components are rejected; protected paths (`.git`, `node_modules`, lockfiles,
  `package.json`, tsconfig/vite/tailwind/postcss configs, `*.d.ts`, `.env*`, `tests/`, `scripts/`,
  `public/`, `.github/`) are never writable. Per-file/per-run size bounds apply.
- **This is application-level enforcement, NOT an operating-system sandbox.** Generated frontend code is
  **untrusted until reviewed and verified**. Treat it as you would any generated code.
- **No shell for the model.** Only the harness runs allowlisted validation commands (tsc/vite/Playwright).
- **The model cannot edit the agent, its safety code, the verification scripts, or build/package config.**
- **ERP isolation:** the approved ERP project (`D:\ERP_AI_Local_Lab`) is a frozen, read-only baseline —
  never written, its global env never changed, no ERP process started. Re-verified every milestone
  (`evidence/ERP_ISOLATION_REPORT.md`).
- **Independent runtime:** process-scoped `OLLAMA_*` only; binds `127.0.0.1:11435`; `OLLAMA_NO_CLOUD=1`;
  **never exposed off-host**. Machine/user env vars are untouched.
- **Registry gate:** only section types present in the renderer registry can render; unreviewed or
  downloaded third-party components cannot execute through COMPOSE.

## Secrets & disclosure (public repo)
- **No secrets, weights, runtime binaries, dependencies, caches or venvs are committed** (`.gitignore`).
- **`projects/` is git-ignored** — confidential briefs and generated client code never reach the public
  repo. Export client sites to a path outside the repo.
- Evidence logs are **secret-redacted** (API-key/token/bearer/hex patterns).
- Generated frontend code **must never embed real secrets or production credentials**. Use the typed
  backend-integration seams / mock adapters; inject real secrets only in your deployment environment.
- Known residual disclosure: the public repo carries the committer's git identity and local paths in
  evidence. No credentials.

## Exported sites are runtime-independent
`forge export` produces a standalone Vite/React/TypeScript app. It builds and runs with **`npm install &&
npm run build`** — **no Ollama, no Claude, no Python** inference dependency. The inference engine is only
needed to *generate/refine*, never to *run* the result.

## Dependency vulnerabilities (production bundle vs tooling)
The **shipped production bundle** (what `npm run build`/export emits) contains only `react`, `react-dom`,
`three`, `@react-three/fiber`. **None of the audited vulnerabilities are in that bundle.**

Remediation applied (release corrections): removed two **unused** dependencies — `@react-three/drei`
and `framer-motion` (nothing imports them) — which eliminated the `uuid` and drei advisories and slimmed
the bundle. Build + browser gates regression-tested green afterward.

Remaining **5** (1 moderate, 4 high) are **all dev/build/test tooling**, never in the production bundle:
`vite` / `esbuild` (dev server, loopback-only), `postcss` (build-time CSS stringify), `@playwright/test`
/ `playwright` (tests; we reuse installed Edge, no browser download). Each needs a **major-version**
upgrade that crosses the pinned toolchain, so they are **not force-upgraded**; address with tested
upgrades before any hosted deployment of the engine itself. Latest output: `evidence/security/npm_audit_v3.txt`.

## What is NOT claimed
- Not an OS/container sandbox. Not multi-tenant. Not hardened for running untrusted briefs from the
  public internet.
- **Not "enterprise-ready" on the strength of passing automated tests.** Technical correctness
  (build + browser gates) and subjective visual quality are tracked **separately**; final readiness
  depends on independent testing and human review.
