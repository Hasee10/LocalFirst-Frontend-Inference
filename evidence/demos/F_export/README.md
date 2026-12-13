# Demo F — independent export (no AI service)

1. `python agent/forge.py export --project kestrel --dir exports/kestrel` (exports/ is git-ignored).
   The export contains only KESTREL's spec. `candidates.ts` is reset to empty, and there are no markdown
   briefs and no `node_modules`.
2. `forge.ps1 stop`: the LocalForge runtime was stopped, and `127.0.0.1:11435` was confirmed unreachable
   before and after the build (no `ollama` / `llama-server` process).
3. In the export: `npm ci --prefer-offline` (172 packages from the lockfile, served from the local npm
   cache), then `verify-frontend.ps1 -Workspace exports\kestrel`: `vite build` in 12.9 s, then all 9
   browser gates **PASS** (`verify/verify_report.json`, screenshots at 375/768/1440 + dark).

The exported app depends only on React, three.js, @react-three/fiber and the bundled OFL fonts at
runtime; Python, Ollama and every model are needed only to *generate*. Not demonstrated here: a fresh
machine with an empty npm cache (that needs registry access for `npm ci`, but no AI service).
