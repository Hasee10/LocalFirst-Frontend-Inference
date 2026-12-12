---
name: code-repair
activation: repair, fix, error, broken, bug, failing, typescript error, build error, regression
priority: 1
---
# Code repair

Fix the smallest cause of a failing validation; do not rewrite unrelated code.

**Do**
- Read the focused error (file, line, message). Change only what the error requires.
- Return the COMPLETE corrected file(s) as write operations.
- Preserve existing structure, props, and conventions; keep the diff minimal.
- After fixing, expect re-validation; if it introduces a new failure, prefer reverting over piling on.

**Avoid**: broad refactors, deleting code to silence errors, changing public component APIs to dodge a type error.

**Acceptance criteria**
- The reported error is resolved, no new errors introduced, and the change is minimal and targeted.
