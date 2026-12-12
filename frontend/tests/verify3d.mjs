// LocalForge 3D verification (M10.5). Confirms the WebGL scene actually RENDERS GEOMETRY
// (not just a mounted canvas) by detecting frame-to-frame change, plus responsive + fallback gates.
// Usage: BASE_URL=... EVIDENCE_DIR=... node tests/verify3d.mjs
import { chromium } from '@playwright/test'
import fs from 'node:fs'
import path from 'node:path'

const BASE = process.env.BASE_URL || 'http://127.0.0.1:4173'
const OUT = process.env.EVIDENCE_DIR || path.resolve('verify3d-out')
const WIDTHS = [375, 768, 1440]
fs.mkdirSync(OUT, { recursive: true })

async function launch() {
  try { return await chromium.launch({ channel: 'msedge', headless: true }) }
  catch { return await chromium.launch({ headless: true }) }
}

const report = { base: BASE, at: new Date().toISOString(), gates: {} }
const set = (n, ok, d) => { report.gates[n] = { ok, detail: d } }

const browser = await launch()
try {
  const errors = []
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } })
  const page = await ctx.newPage()
  page.on('console', m => { if (m.type() === 'error') errors.push(`console: ${m.text()}`) })
  page.on('pageerror', e => errors.push(`pageerror: ${e.message}`))
  await page.goto(BASE, { waitUntil: 'networkidle' })
  await page.waitForTimeout(800) // let the scene start

  // 1) a sized WebGL canvas exists
  const canvas = await page.evaluate(() => {
    const c = document.querySelector('canvas')
    if (!c) return null
    const gl = c.getContext('webgl') || c.getContext('webgl2')
    return { w: c.width, h: c.height, hasGL: !!gl }
  })
  set('webgl_canvas_present', !!canvas && canvas.w > 0 && canvas.h > 0 && canvas.hasGL, canvas)

  // 2) geometry actually renders + animates: two canvas screenshots must differ
  const el = await page.$('canvas')
  let changed = 0, ratio = 0
  if (el) {
    const a = await el.screenshot()
    await page.waitForTimeout(900)
    const b = await el.screenshot()
    const n = Math.min(a.length, b.length)
    let diff = 0
    for (let i = 0; i < n; i++) if (a[i] !== b[i]) diff++
    changed = (a.length !== b.length) ? n : diff
    ratio = n ? changed / n : 0
    fs.writeFileSync(path.join(OUT, 'frame_a.png'), a)
    fs.writeFileSync(path.join(OUT, 'frame_b.png'), b)
  }
  // Non-trivial change between frames ⇒ live geometry rendering (animation/rotation).
  set('geometry_rendered_animating', ratio > 0.02, { changed_bytes: changed, change_ratio: Number(ratio.toFixed(4)) })

  // 3) responsive: no horizontal overflow at each width
  const overflow = {}
  for (const w of WIDTHS) {
    await page.setViewportSize({ width: w, height: 900 })
    await page.waitForTimeout(300)
    overflow[w] = await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1)
    await page.screenshot({ path: path.join(OUT, `scene_${w}.png`) })
  }
  set('responsive_no_overflow', Object.values(overflow).every(Boolean), overflow)

  // 4) reduced motion: emulate + reload, expect no errors
  const before = errors.length
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.reload({ waitUntil: 'networkidle' })
  await page.waitForTimeout(500)
  set('reduced_motion_ok', errors.length === before, { new_errors: errors.length - before })

  // 5) WebGL-unavailable fallback: block WebGL, reload, expect visible text content (not a crash)
  await ctx.addInitScript(() => {
    const orig = HTMLCanvasElement.prototype.getContext
    HTMLCanvasElement.prototype.getContext = function (t, ...a) {
      if (String(t).toLowerCase().includes('webgl')) return null
      return orig.call(this, t, ...a)
    }
  })
  await page.reload({ waitUntil: 'networkidle' })
  await page.waitForTimeout(400)
  const fb = await page.evaluate(() => (document.body.innerText || '').trim().length > 0)
  set('webgl_fallback_ok', fb, { note: 'webgl disabled; page still shows content' })

  set('runtime_errors', errors.length === 0, errors.slice(0, 20))
  await ctx.close()
} catch (e) {
  report.fatal = String((e && e.stack) || e)
} finally {
  await browser.close()
}

report.pass = !report.fatal && Object.values(report.gates).every(g => g.ok)
fs.writeFileSync(path.join(OUT, 'verify_report.json'), JSON.stringify(report, null, 2))
console.log(JSON.stringify({ pass: report.pass, gates: Object.fromEntries(
  Object.entries(report.gates).map(([k, v]) => [k, v.ok])), fatal: report.fatal }, null, 2))
process.exit(report.pass ? 0 : 1)
