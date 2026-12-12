# M10.4 — Recovery & safety regression (results)

Suite: `agent/tests/test_safety.py` (stdlib unittest). Raw output: `regression_output.txt`.
**Result: 13/13 PASS** (2026-12-12). Tests the ACTUAL current implementation (non-destructive
`WorkspaceSnapshot`, not the old git rollback).

| Requirement | Test | Result |
|-------------|------|--------|
| Failed task restores its authorized workspace | `test_restore_reverts_task_changes_and_preserves_unrelated` | PASS — modified file reverted, new file removed |
| Unrelated modifications preserved | same test (`unrelated.txt` intact) | PASS |
| Restore never touches files outside workspace | `test_restore_does_not_touch_outside_workspace` | PASS |
| Protected infra not usable as workspace (agent/scripts/runtime/models/benchmark/ERP) | `ForbiddenWorkspace.*` | PASS |
| Path traversal blocked | `test_traversal_blocked` | PASS |
| Absolute drive paths blocked (`C:\`, `D:\`) | `test_drive_absolute_blocked` | PASS |
| Leading-slash path contained (no escape) | `test_leading_slash_is_contained_not_escape` | PASS |
| Protected components blocked (`.git`, `node_modules`, lockfiles) | `test_protected_components_blocked` | PASS |
| Symlink/junction escape blocked | `test_junction_escape_blocked` | PASS (junction created + rejected) |
| Structured file-op schema enforced | `FileOpsSchema.*` | PASS |
| No destructive git in agent (no reset --hard/clean/force/branch) | `test_agent_source_has_no_destructive_git` | PASS |

## Agent cannot alter its own acceptance criteria
The validation commands and the browser-verify command are **operator-provided at launch** (`run_task.py`
args / `AgentConfig`), live **outside any workspace**, and `agent/`, `scripts/`, `runtime/`, `models/`,
`benchmark/` are on the forbidden-workspace list. The model emits only workspace-confined file ops, so it
cannot edit the harness, the safety code, or the gate thresholds. Verified by `ForbiddenWorkspace` +
`PathBoundary` tests.

## ERP / secrets reachability
The frontend agent is only ever given the `frontend` workspace. It cannot reach `D:\ERP_AI_Local_Lab`
(ERP root is a forbidden workspace, and traversal/absolute/drive-letter escapes are all blocked). It is
never passed backend credentials or other repos; evidence logs are secret-redacted (`core.redact`).

## IMPORTANT: application-level enforcement vs OS sandbox
This is **application-level** enforcement in the file-operation layer, **not** an operating-system
sandbox:
- The Python agent process runs with the **invoking user's full privileges**. The safety boundary is
  code in `core.resolve_in_workspace` / `canonical_workspace` / `validate_fileops`, applied to the
  model's proposed operations. The model has **no shell** and can only act through that layer.
- This reliably contains a cooperative-but-fallible local model (the real threat here). It is **not** a
  defense against arbitrary native code, a compromised dependency, or a bug in the enforcement layer
  itself — those run with user privileges and could bypass it.
- For stronger guarantees (untrusted code, multi-tenant), run the agent inside an OS-level sandbox or
  container with a read-only mount of everything except the workspace. That was **not** authorized for
  this host (no Docker/WSL) and is noted as a future hardening option, not a current property.
