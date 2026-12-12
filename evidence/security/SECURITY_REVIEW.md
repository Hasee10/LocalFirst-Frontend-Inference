# Enterprise readiness — security review (M10 audit)

_2026-12-12. Public repo: https://github.com/Hasee10/LocalFirst-Frontend-Inference_

## Dependency vulnerabilities (`npm audit`)
Raw output: `npm_audit.txt`. **7 vulnerabilities (3 moderate, 4 high)** — all in **dev/build/test
transitive** dependencies, none in shipped runtime code:

| Package | Via | Severity | Nature | Real-world risk HERE |
|---------|-----|----------|--------|----------------------|
| esbuild <=0.24.2 | vite | moderate | dev server can be probed by any site | Dev server is **loopback-only** (127.0.0.1); not exposed. Low. |
| playwright <1.55.1 | @playwright/test | high | browser download skips SSL cert check | We **reuse installed Edge** (no Playwright browser download). Not triggered. |
| postcss <=8.5.22 | direct/vite | high | XSS in CSS stringify; sourceMappingURL arbitrary .map read | Build-time over **local, trusted** CSS. Low for local-only use. |
| uuid <11.1.1 | @react-three/drei | moderate | buffer bounds check | 3D lib; no untrusted uuid input. Low. |

**Decision:** per the audit instruction ("do not blindly upgrade"), **`npm audit fix --force` was NOT run** —
it would move vite/playwright/postcss/@react-three/drei outside their pinned ranges and risk breaking the
verified toolchain. These are not exploitable in LocalForge's loopback-only, Edge-reusing, local-trusted
flow. **Recommended (separate, tested decision):** before any hosted/public deployment, bump `postcss`
and `playwright` to patched versions within a tested range and re-run the full verification suite. Tracked
as a limitation, not silently applied.

## Secret / disclosure scan of tracked files
- **No private keys, SSH keys, or cloud tokens** (GitHub/AWS/Slack/OpenAI patterns) in any tracked file.
- **No email addresses in file contents.**
- `.gitignore` extended to exclude `.env*`, `*.pem/key/pfx/p12`, `id_rsa*`, `secrets.json`, `.npmrc`.
- **No model weights, runtime binaries, node_modules, caches, or ERP content** are tracked (verified).

### Known, non-secret disclosures (for the owner to decide — NOT auto-remediated)
- **Committer identity** `Hasee10 <ihaseebarshad10@gmail.com>` is in git commit metadata and therefore
  public on GitHub. Changing it requires rewriting history, which the project policy forbids. This is the
  owner's own public identity; left as-is.
- **Local absolute paths** (`D:\Local_Frontend_Inference`, and the Windows username in some evidence JSON
  such as `preflight.json`) appear in scripts and evidence. They reveal local directory structure/username
  but no secret. Can be scrubbed in a normal follow-up commit if desired (no history rewrite needed).

## Application-level vs OS sandbox (reaffirmed)
LocalForge enforces the workspace boundary and write allowlist in the **file-operation layer**, not an OS
sandbox. Generated code is **untrusted until verified** by tsc/build/browser gates. See
`evidence/safety/M10_safety_regression.md`. For untrusted multi-tenant use, run under an OS sandbox/container.
