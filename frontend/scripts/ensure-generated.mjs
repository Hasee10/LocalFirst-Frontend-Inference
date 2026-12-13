// AUTHORED BY CLAUDE. Seeds the git-ignored src/generated/ files on a fresh clone so the app builds
// before any generation. NEVER overwrites existing files (they may hold the active private project).
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const gen = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'src', 'generated')
fs.mkdirSync(gen, { recursive: true })
const seeds = {
  'pageSpec.ts': "// Neutral seed (git-ignored). `forge preview <project>` overwrites this locally.\n" +
    "import { samplePage } from '../foundation/samplePage'\nexport const pageSpec = samplePage\n",
  'heroSpec.ts': "// Neutral seed (git-ignored): the Claude-authored sample hero.\n" +
    "export { sampleSpec as heroSpec } from '../foundation/sampleSpec'\n",
  'candidates.ts': "// Neutral seed (git-ignored). `forge explore` writes design candidates here.\n" +
    "import type { PageSpec } from '../foundation/page'\nexport const candidates: PageSpec[] = []\n",
}
for (const [name, body] of Object.entries(seeds)) {
  const p = path.join(gen, name)
  if (!fs.existsSync(p)) { fs.writeFileSync(p, body); console.log(`[ensure-generated] seeded ${name}`) }
}
