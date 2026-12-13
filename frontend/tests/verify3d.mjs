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
  const inducedErrors = []   // errors deliberately caused by the WebGL-block test — not real defects
  const envWarnings = []     // known headless/software-WebGL context-negotiation noise (not defects)
  let blockingWebGL = false
  // On GPU-less/headless hosts, THREE logs a context-negotiation warning even though WebGL then works
  // (proven by the geometry_rendered/animating decoded-pixel gates). Classify that specific message out.
  const isEnvWebGLNoise = (t) => /WebGLRenderer: A WebGL context could not be created/i.test(t)
  const route = (t) => {
    if (blockingWebGL) inducedErrors.push(t)
    else if (isEnvWebGLNoise(t)) envWarnings.push(t)
    else errors.push(t)
  }
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } })
  const page = await ctx.newPage()
  page.on('console', m => { if (m.type() === 'error') route(`console: ${m.text()}`) })
  page.on('pageerror', e => route(`pageerror: ${e.message}`))
  await page.goto(BASE, { waitUntil: 'networkidle' })
  // V4 gate: WebGL loads after window load + idle + in-view (progressive 3D). Wait for the real canvas
  // (up to 20 s) instead of assuming it exists at load; every gate below still requires real rendering.
  await page.waitForSelector('[data-lf-scene] canvas', { timeout: 20000 }).catch(() => {})
  await page.waitForTimeout(800) // let the scene start

  // 1) a sized WebGL canvas exists
  const canvas = await page.evaluate(() => {
    const c = document.querySelector('canvas')
    if (!c) return null
    const gl = c.getContext('webgl') || c.getContext('webgl2')
    return { w: c.width, h: c.height, hasGL: !!gl }
  })
  set('webgl_canvas_present', !!canvas && canvas.w > 0 && canvas.h > 0 && canvas.hasGL, canvas)

  // 2) geometry actually renders + animates — DECODED-PIXEL analysis (not compressed-byte diff).
  //    Two canvas screenshots are decoded in-page to RGBA; we measure intra-frame luminance variance
  //    (a blank/flat canvas has ~0 variance; real lit geometry does not) and inter-frame pixel change.
  const el = await page.$('canvas')
  let stats = { variance: 0, changedFrac: 0 }
  if (el) {
    const a = (await el.screenshot()).toString('base64')
    await page.waitForTimeout(900)
    const b = (await el.screenshot()).toString('base64')
    fs.writeFileSync(path.join(OUT, 'frame_a.png'), Buffer.from(a, 'base64'))
    fs.writeFileSync(path.join(OUT, 'frame_b.png'), Buffer.from(b, 'base64'))
    stats = await page.evaluate(async ([a64, b64]) => {
      async function px(u) {
        const bmp = await createImageBitmap(await (await fetch('data:image/png;base64,' + u)).blob())
        const c = new OffscreenCanvas(64, 64); const g = c.getContext('2d')
        g.drawImage(bmp, 0, 0, 64, 64); return g.getImageData(0, 0, 64, 64).data
      }
      const da = await px(a64), db = await px(b64)
      const n = da.length / 4; let sum = 0, sum2 = 0, diff = 0
      for (let i = 0; i < da.length; i += 4) {
        const la = 0.299 * da[i] + 0.587 * da[i + 1] + 0.114 * da[i + 2]
        const lb = 0.299 * db[i] + 0.587 * db[i + 1] + 0.114 * db[i + 2]
        sum += la; sum2 += la * la; if (Math.abs(la - lb) > 8) diff++
      }
      const mean = sum / n
      return { variance: Number((sum2 / n - mean * mean).toFixed(2)), changedFrac: Number((diff / n).toFixed(4)) }
    }, [a, b])
  }
  // Real lit geometry => non-flat image (variance), and rotation/interaction => frames differ.
  set('geometry_rendered', stats.variance > 50, stats)
  set('geometry_animating', stats.changedFrac > 0.02, stats)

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
  await page.waitForSelector('[data-lf-scene] canvas', { timeout: 20000 }).catch(() => {})
  await page.waitForTimeout(500)
  set('reduced_motion_ok', errors.length === before, { new_errors: errors.length - before })

  // 4b) meaningful POINTER INTERACTION: still under reduced motion (autonomous orbit is off), moving the
  //     pointer over the canvas must change the rendered frame (proves pointer parallax drives rendering,
  //     not just idle animation). Decoded-pixel comparison, same method as the animation gate.
  {
    const c = await page.$('canvas')
    let it = { changedFrac: 0 }
    if (c) {
      const b = await c.boundingBox()
      await page.mouse.move(b.x + b.width * 0.28, b.y + b.height * 0.5)
      await page.waitForTimeout(300)
      const f1 = (await c.screenshot()).toString('base64')
      await page.mouse.move(b.x + b.width * 0.74, b.y + b.height * 0.36, { steps: 10 })
      await page.waitForTimeout(400)
      const f2 = (await c.screenshot()).toString('base64')
      fs.writeFileSync(path.join(OUT, 'interact_a.png'), Buffer.from(f1, 'base64'))
      fs.writeFileSync(path.join(OUT, 'interact_b.png'), Buffer.from(f2, 'base64'))
      it = await page.evaluate(async ([a64, b64]) => {
        async function px(u) {
          const bmp = await createImageBitmap(await (await fetch('data:image/png;base64,' + u)).blob())
          const cc = new OffscreenCanvas(64, 64); const g = cc.getContext('2d')
          g.drawImage(bmp, 0, 0, 64, 64); return g.getImageData(0, 0, 64, 64).data
        }
        const da = await px(a64), db = await px(b64); let diff = 0
        for (let i = 0; i < da.length; i += 4) {
          const la = 0.299 * da[i] + 0.587 * da[i + 1] + 0.114 * da[i + 2]
          const lb = 0.299 * db[i] + 0.587 * db[i + 1] + 0.114 * db[i + 2]
          if (Math.abs(la - lb) > 8) diff++
        }
        return { changedFrac: Number((diff / (da.length / 4)).toFixed(4)) }
      }, [f1, f2])
    }
    set('pointer_interaction', it.changedFrac > 0.01, it)
  }

  // 5) WebGL-unavailable fallback: block WebGL, reload, expect visible text content (not a crash).
  //    Errors during this phase are deliberately induced by the block; they are not real defects.
  blockingWebGL = true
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

  set('runtime_errors', errors.length === 0,
    { real: errors.slice(0, 20), induced_by_webgl_block: inducedErrors.slice(0, 5),
      env_webgl_warnings: envWarnings.slice(0, 5) })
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
