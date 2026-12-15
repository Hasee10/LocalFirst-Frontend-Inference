import { lazy, Suspense } from 'react'
import ComposedPage from './ComposedPage'
import ApplicationView from './foundation/app/Shell'
import { isApplicationSpec, type ApplicationSpec } from './foundation/app/spec'
import type { PageSpec } from './foundation/page'
import { pageSpec } from './generated/pageSpec'
import { candidates } from './generated/candidates'

// V3/V4: the app renders a complete multi-section website from the active project's PageSpec.
// V5: an application project's spec (kind: 'application') renders the application workspace instead.
// `forge preview <project>` writes src/generated/pageSpec.ts (git-ignored) from projects/<name>/page.spec.json;
// a fresh clone is seeded with the Claude-authored sample (scripts/ensure-generated.mjs).
// `forge explore` writes design candidates to src/generated/candidates.ts; view one with ?candidate=N.
// ?fixture=app renders the Claude-authored foundation TEST fixture (lazy chunk; used by tests/app.mjs).
const FixtureApp = lazy(() => import('./foundation/app/fixture.app.json').then((m) => ({
  default: () => <ApplicationView spec={m.default as unknown as ApplicationSpec} />,
})))

const active = pageSpec as PageSpec | ApplicationSpec

function pick(): PageSpec | ApplicationSpec {
  if (typeof window === 'undefined') return active
  const n = parseInt(new URLSearchParams(window.location.search).get('candidate') || '', 10)
  return n >= 1 && n <= candidates.length ? candidates[n - 1] : active
}

export default function App() {
  if (typeof window !== 'undefined' && new URLSearchParams(window.location.search).get('fixture') === 'app') {
    return <Suspense fallback={null}><FixtureApp /></Suspense>
  }
  const spec = pick()
  return isApplicationSpec(spec) ? <ApplicationView spec={spec} /> : <ComposedPage spec={spec} />
}
