// AUTHORED BY CLAUDE (V4 release gate). Build-time static rendering of the active PageSpec.
// `scripts/prerender.mjs` calls render() after `vite build`, so the shipped index.html already contains
// the readable page: first paint no longer waits for the JS bundle. The client then hydrates the same
// markup (src/main.tsx). WebGL scenes render their lightweight poster here and load on the client only.
import { renderToString } from 'react-dom/server'
import { StrictMode } from 'react'
import ComposedPage from './ComposedPage'
import ApplicationView from './foundation/app/Shell'
import { isApplicationSpec } from './foundation/app/spec'
import type { PageSpec } from './foundation/page'
import { pageSpec as generated } from './generated/pageSpec'

const pageSpec = generated as unknown as PageSpec

export function render(): string {
  const s = generated as unknown
  return renderToString(<StrictMode>{isApplicationSpec(s) ? <ApplicationView spec={s} /> : <ComposedPage spec={pageSpec} />}</StrictMode>)
}

export function meta(): { title: string; description: string; direction: string; display: string } {
  const s = generated as unknown
  if (isApplicationSpec(s)) {
    return { title: `${s.views[0]?.title || s.brand} · ${s.brand}`, description: s.product || s.brand, direction: 'application', display: 'grotesk' }
  }
  return {
    title: pageSpec.brand,
    description: pageSpec.footer?.blurb || pageSpec.brand,
    direction: pageSpec.tokens.direction || '',
    display: pageSpec.tokens.display,
  }
}
