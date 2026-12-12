// Seed so the app builds before/after any COMPOSE run. `forge compose` OVERWRITES this file locally
// with a local-model-generated design spec (validated + palette-completed); the committed default is
// the Claude-authored sample spec. Generated specs from the acceptance demos are preserved under
// evidence/demos/ (screenshots) and evidence/agent_runs/<ts> (raw spec + diff). Do not hand-edit.
export { sampleSpec as heroSpec } from '../foundation/sampleSpec'
