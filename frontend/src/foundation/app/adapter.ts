// THE ONE PLACE TO CONNECT A BACKEND (engineers edit this file; see docs/APPLICATIONS.md).
// Default: the fixture adapter — the app shows the spec's bundled EXAMPLE data and form submissions are
// validated locally and reported as simulated. Nothing is sent or persisted.
//
// To connect an AUTHORIZED backend later, implement DataAdapter (src/foundation/app/data.ts):
//   export const adapter: DataAdapter = {
//     mode: 'live',
//     async load(ds) { const r = await fetch(`/api/${ds.id}`); if (!r.ok) throw new Error(r.statusText); return r.json() },
//     async submit(formId, values) { const r = await fetch(`/api/forms/${formId}`, { method: 'POST',
//       headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(values) })
//       return { ok: r.ok, simulated: false, message: r.ok ? 'Saved.' : `Not saved (HTTP ${r.status}).` } },
//   }
import { fixtureAdapter, type DataAdapter } from './data'

export const adapter: DataAdapter = fixtureAdapter
