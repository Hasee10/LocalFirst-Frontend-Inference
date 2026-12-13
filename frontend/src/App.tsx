import ComposedPage from './ComposedPage'
import { pageSpec } from './generated/pageSpec'
import { candidates } from './generated/candidates'

// V3/V4: the app renders a complete multi-section website from the active project's PageSpec.
// `forge preview <project>` writes src/generated/pageSpec.ts (git-ignored) from projects/<name>/page.spec.json;
// a fresh clone is seeded with the Claude-authored sample (scripts/ensure-generated.mjs).
// `forge explore` writes design candidates to src/generated/candidates.ts; view one with ?candidate=N.
function pick() {
  if (typeof window === 'undefined') return pageSpec
  const n = parseInt(new URLSearchParams(window.location.search).get('candidate') || '', 10)
  return n >= 1 && n <= candidates.length ? candidates[n - 1] : pageSpec
}

export default function App() {
  return <ComposedPage spec={pick()} />
}
