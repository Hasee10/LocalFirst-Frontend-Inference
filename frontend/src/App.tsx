import EngineStatus from './EngineStatus'

// Demo A (Slice 1, CREATE): mounts the locally-generated EngineStatus component for browser
// verification. App.tsx is set deterministically by the operator (no inference) per requirement #7.
// The Claude-authored 3D reference lives in src/Scene.tsx (see evidence/HANDOVER.md).
export default function App() {
  return <EngineStatus />
}
