import ComposedPage from './ComposedPage'
import { pageSpec } from './generated/pageSpec'

// V3: the app renders a complete multi-section website from the active project's PageSpec.
// `forge preview <project>` writes src/generated/pageSpec.ts (git-ignored) from projects/<name>/page.spec.json;
// a fresh clone is seeded with the Claude-authored sample (scripts/ensure-generated.mjs).
export default function App() {
  return <ComposedPage spec={pageSpec} />
}
