import ComposedHero from './ComposedHero'
import { heroSpec } from './generated/heroSpec'

// Stable wiring: the app always renders the Claude-authored foundation from the current design spec.
// `forge compose` regenerates src/generated/heroSpec.ts from a local-model design decision; this file
// does not change between runs. The 3D reference remains at src/Scene.tsx.
export default function App() {
  return <ComposedHero spec={heroSpec} />
}
