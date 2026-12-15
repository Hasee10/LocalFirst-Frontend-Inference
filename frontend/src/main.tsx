import React from 'react'
import { createRoot, hydrateRoot } from 'react-dom/client'
import App from './App'
// Self-hosted fonts (SIL OFL 1.1, @fontsource; provenance: docs/ASSETS.md). @font-face rules only:
// the browser downloads just the faces + unicode ranges a page actually renders. No CDN requests.
import '@fontsource-variable/inter/index.css'
import '@fontsource-variable/archivo/index.css'
import '@fontsource-variable/fraunces/index.css'
import '@fontsource/instrument-serif/400.css'
import '@fontsource-variable/space-grotesk/index.css'
import '@fontsource-variable/jetbrains-mono/index.css'
import './index.css'
import './foundation/app/app.css'

const el = document.getElementById('root')!
const tree = <React.StrictMode><App /></React.StrictMode>
// Prerendered builds ship the page HTML (scripts/prerender.mjs): hydrate it. Candidate previews
// (?candidate=N) and the dev server render client-side, because their markup differs from the prerender.
const qs = new URLSearchParams(window.location.search)
const candidate = qs.has('candidate') || qs.has('fixture')
if (el.hasAttribute('data-prerendered') && !candidate) {
  hydrateRoot(el, tree)
} else {
  el.removeAttribute('data-prerendered')
  el.textContent = ''
  createRoot(el).render(tree)
}
