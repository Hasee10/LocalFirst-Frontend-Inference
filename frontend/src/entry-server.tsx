// AUTHORED BY CLAUDE (V4 release gate). Build-time static rendering of the active PageSpec.
// `scripts/prerender.mjs` calls render() after `vite build`, so the shipped index.html already contains
// the readable page: first paint no longer waits for the JS bundle. The client then hydrates the same
// markup (src/main.tsx). WebGL scenes render their lightweight poster here and load on the client only.
import { renderToString } from 'react-dom/server'
import { StrictMode } from 'react'
import ComposedPage from './ComposedPage'
import { pageSpec } from './generated/pageSpec'

export function render(): string {
  return renderToString(<StrictMode><ComposedPage spec={pageSpec} /></StrictMode>)
}

export function meta(): { title: string; description: string; direction: string; display: string } {
  return {
    title: pageSpec.brand,
    description: pageSpec.footer?.blurb || pageSpec.brand,
    direction: pageSpec.tokens.direction || '',
    display: pageSpec.tokens.display,
  }
}
