// AUTHORED BY CLAUDE. Comparable screenshots of design candidates (same build, same viewport set).
// Usage: BASE_URL=http://127.0.0.1:4173 OUT_DIR=<dir> CANDIDATES=3 node tests/shoot.mjs
// Writes <OUT_DIR>/<k>/screenshot_<w>.png for k = 1..CANDIDATES (?candidate=k), scrolled like a visitor.
import { chromium } from '@playwright/test'
import fs from 'node:fs'
import path from 'node:path'

const BASE = process.env.BASE_URL || 'http://127.0.0.1:4173'
const OUT = process.env.OUT_DIR || path.resolve('candidate-shots')
const N = parseInt(process.env.CANDIDATES || '3', 10)
const WIDTHS = (process.env.WIDTHS || '375,768,1440').split(',').map(Number)

const browser = await (async () => {
  try { return await chromium.launch({ channel: 'msedge', headless: true }) }
  catch { return await chromium.launch({ headless: true }) }
})()
const result = { base: BASE, candidates: {} }
try {
  for (let k = 1; k <= N; k++) {
    const dir = path.join(OUT, String(k)); fs.mkdirSync(dir, { recursive: true })
    const errors = []
    for (const w of WIDTHS) {
      const page = await (await browser.newContext({ viewport: { width: w, height: 900 } })).newPage()
      page.on('pageerror', (e) => errors.push(`[${w}] ${e.message}`))
      await page.goto(`${BASE}/?candidate=${k}`, { waitUntil: 'networkidle' })
      await page.evaluate(async () => {
        const step = Math.max(200, Math.floor(innerHeight * 0.8))
        for (let y = 0; y < document.documentElement.scrollHeight; y += step) { scrollTo(0, y); await new Promise((r) => setTimeout(r, 200)) }
        scrollTo(0, 0); await new Promise((r) => setTimeout(r, 900))
      })
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1)
      await page.screenshot({ path: path.join(dir, `screenshot_${w}.png`), fullPage: true })
      if (overflow) errors.push(`[${w}] horizontal overflow`)
      await page.close()
    }
    result.candidates[k] = { ok: errors.length === 0, errors }
  }
} finally { await browser.close() }
fs.writeFileSync(path.join(OUT, 'shots.json'), JSON.stringify(result, null, 2))
console.log(JSON.stringify(result))
process.exit(Object.values(result.candidates).every((c) => c.ok) ? 0 : 1)
