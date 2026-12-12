import ComposedPage from './ComposedPage'
import { pageSpec } from './generated/pageSpec'

// V3: the app renders a complete multi-section website from the active project's PageSpec.
// `forge preview <project>` regenerates src/generated/pageSpec.ts from projects/<name>/page.spec.json;
// the committed default is a Claude-authored sample. (Legacy single-hero path remains in ComposedHero.)
export default function App() {
  return <ComposedPage spec={pageSpec} />
}
