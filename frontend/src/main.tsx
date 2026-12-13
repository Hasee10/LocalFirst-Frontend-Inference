import React from 'react'
import { createRoot } from 'react-dom/client'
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

createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)
