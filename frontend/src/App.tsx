import ComposedHero from './ComposedHero'
import { sampleSpec } from './foundation/sampleSpec'

// Slice 3 verification: mounts the Claude-authored editorial foundation with a reference spec
// (deterministic, no inference) to prove it builds and passes every browser/a11y gate. Slice 4
// replaces this spec with local-model COMPOSE output. The 3D reference remains at src/Scene.tsx.
export default function App() {
  return <ComposedHero spec={sampleSpec} />
}
