// AUTHORED BY CLAUDE (V4 release gate). Post-build static rendering (no framework change).
// 1. renders the active PageSpec with the SSR bundle (dist-ssr/entry-server.js) into dist/index.html,
// 2. sets <title> and <meta name="description"> from the spec,
// 3. preloads the two latin woff2 faces the page's art direction actually uses (display + text).
// The page is readable before any JavaScript runs; src/main.tsx hydrates the same markup.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..')
const dist = path.join(root, 'dist')
const ssr = path.join(root, 'dist-ssr', 'entry-server.js')
const { render, meta } = await import(pathToFileURL(ssr).href)

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')
const DISPLAY_FONT = { swiss: 'archivo', architectural: 'archivo', cinematic: 'space-grotesk', editorial: 'fraunces',
  luxe: 'instrument-serif', technical: 'jetbrains-mono', application: null }
const LEGACY_DISPLAY = { grotesk: null, serif: null, mono: null }   // system stacks: nothing to preload

const m = meta()
const fonts = ['inter', DISPLAY_FONT[m.direction] || LEGACY_DISPLAY[m.display]].filter(Boolean)
const assets = fs.readdirSync(path.join(dist, 'assets'))
// Basic-Latin face only (`<family>-latin-wght-normal` / `-latin-400-normal`), never latin-ext/cyrillic/italic.
const pick = (f) => assets.find((a) => a.endsWith('.woff2') &&
  (a.startsWith(`${f}-latin-wght-normal-`) || a.startsWith(`${f}-latin-400-normal-`)))
const preloads = fonts.map(pick)
  .filter(Boolean)
  .map((a) => `<link rel="preload" href="/assets/${a}" as="font" type="font/woff2" crossorigin>`)

const htmlPath = path.join(dist, 'index.html')
let html = fs.readFileSync(htmlPath, 'utf8')
const body = render()
html = html
  .replace(/<title>[\s\S]*?<\/title>/, `<title>${esc(m.title)}</title>\n    <meta name="description" content="${esc(m.description)}">\n    ${preloads.join('\n    ')}`)
  .replace('<div id="root"></div>', `<div id="root" data-prerendered>${body}</div>`)
if (!html.includes('data-prerendered')) throw new Error('prerender: #root placeholder not found in dist/index.html')
fs.writeFileSync(htmlPath, html)
console.log(`[prerender] ${m.title}: ${body.length} chars of HTML, preloads=${preloads.length}`)
