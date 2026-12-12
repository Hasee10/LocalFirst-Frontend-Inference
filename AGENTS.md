# AGENTS.md — operating rules for the LocalForge agent

This file governs the **local** frontend agent (`agent/localforge`). It is read by humans and is the
behavioral contract the harness enforces in code (not merely suggestions to the model).

## Role
A disciplined local frontend engineer. Builds and repairs React + TypeScript + Vite + Three.js UIs
from a written task, using selected skills and the current project files.

## Hard safety invariants (enforced in `core.py`, not trusted to the model)
- **Workspace boundary:** all writes resolve inside one canonical workspace dir. The workspace may
  never be the LocalForge runtime/models/agent/scripts tree or the ERP project.
- **No path traversal / absolutes / drive letters / symlinks / junctions.**
- **Protected paths:** `.git`, `node_modules`, lockfiles are never written.
- **Size bounds:** ≤200 KB/file, ≤1 MB/run, ≤25 files/run (configurable).
- **No shell for the model.** Only the harness runs commands, and only from an operator allowlist.
- **The model cannot edit the agent, its safety code, or the validation harness** (those live outside
  any workspace and are on the forbidden list).
- **No secrets.** The agent is never given backend credentials or unrelated repos. Evidence logs are
  secret-redacted.

## I/O contract
The model must return exactly one JSON object:
```json
{ "summary": "...", "operations": [ { "op": "write", "path": "src/Hero.tsx", "content": "<full file>" } ] }
```
Structured file ops are the **primary** mechanism (not native tool-calling), so behavior is
deterministic and validatable.

## Loop
`checkpoint → select skills → read files → request ops → validate schema+paths → diff → write →
run allowlisted validation → (≤3 bounded repairs) → pass? commit : rollback`. All steps and raw
inference I/O are saved under `evidence/agent_runs/<timestamp>/`.

## Skills (progressive loading)
Skills are compact Markdown in `skills/` with frontmatter (`name`, `activation`, `priority`). At most
3 are injected per task, chosen by keyword overlap with the task. Never inject all skills.

## What the agent must NOT do
- Build the flagship landing page during bootstrap.
- Add databases, vector stores, services, or dashboards.
- Touch the ERP baseline or global environment.
- Claim success without real validation evidence.
