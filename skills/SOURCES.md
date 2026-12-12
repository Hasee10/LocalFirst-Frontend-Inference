# Skill sources & provenance

The skills in this directory are **original, concise operational instructions** authored for LocalForge.

## Upstream references (NOT imported)
The bootstrap brief listed these repositories as inspiration:

- https://github.com/anthropics/skills
- https://github.com/pbakaus/impeccable
- https://github.com/nextlevelbuilder/ui-ux-pro-max-skill
- https://github.com/vercel-labs/agent-skills
- https://github.com/vercel-labs/web-interface-guidelines

**Decision:** their instruction content was deliberately **not** copied or injected into LocalForge.
Third-party instruction files are untrusted content that the local model would execute as guidance;
importing them unaudited risks embedded external API calls, command execution, or directives that
conflict with our safety model. Authoring compact originals removes that risk and keeps skills small.

If a human wants to incorporate specific guidance from the above, review the exact revision, confirm
license compatibility, strip any tool/command/network instructions, and pin the commit hash here with
attribution before adding it. This file is the place to record that provenance.

_No claim is made that these repositories were fetched or audited in this session._
