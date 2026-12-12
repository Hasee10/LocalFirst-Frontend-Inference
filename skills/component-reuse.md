---
name: component-reuse
activation: reuse, existing, component, dry, convention, refactor, consistency, props
priority: 2
---
# Component reuse

Prefer existing components and conventions over new ones.

**Do**
- Scan the provided project files first; reuse existing components, tokens, and utilities.
- Match the project's naming, file layout, and styling approach.
- Extend via props/composition rather than forking near-duplicates.

**Avoid**: creating a second Button/Card that duplicates an existing one; introducing a new styling
system alongside the current one.

**Acceptance criteria**
- New code reuses existing building blocks where they exist; no near-duplicate components introduced.
