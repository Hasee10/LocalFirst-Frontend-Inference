// LocalForge verification engine (M7 + M10 audit corrections).
// Real browser gates against a running preview server. Writes evidence + screenshots.
// Fail-closed: any expected gate missing (or an invalid run) => pass=false.
// Usage: BASE_URL=http://127.0.0.1:4173 EVIDENCE_DIR=<dir> node tests/verify.mjs
import { chromium } from '@playwright/test'
import AxeBuilder from '@axe-core/playwright'
import fs from 'node:fs'
import path from 'node:path'
import { runAppChecks, loadActiveSpec } from './app.mjs'
import { interactWithFirstVisibleButton } from './interact.mjs'

const BASE = process.env.BASE_URL || 'http://127.0.0.1:4173'
const OUT = process.env.EVIDENCE_DIR || path.resolve('verify-out')
const WIDTHS = [375, 768, 1440]
fs.mkdirSync(OUT, { recursive: true })

// Every run MUST produce these gates; a missing one fails closed.
const EXPECTED = ['keyboard_focus', 'axe_serious_critical', 'axe_after_interaction', 'axe_dark_scheme',
  'runtime_errors', 'horizontal_overflow', 'reduced_motion', 'webgl_fallback', 'responsive_screenshots']

async function launch() {
  try { return await chromium.launch({ channel: 'msedge', headless: true }) }
  catch { return await chromium.launch({ headless: true }) }
}
const serious = (axe) => axe.violations.filter((v) => ['serious', 'critical'].includes(v.impact))
  .map((v) => ({ id: v.id, impact: v.impact, nodes: v.nodes.length }))

const report = { base: BASE, at: new Date().toISOString(), gates: {} }

// V4: scroll the whole page like a visitor BEFORE screenshots/axe, so reveal-on-scroll content and lazy
// 3D chunks are actually shown (a full-page capture does not scroll, and axe skips opacity-0 text —
// without this the contrast gate would silently check less). Returns to the top afterwards.
async function scrollThrough(page) {
  await page.evaluate(async () => {
    const step = Math.max(200, Math.floor(window.innerHeight * 0.8))
    for (let y = 0; y < document.documentElement.scrollHeight; y += step) {
      window.scrollTo(0, y); await new Promise((r) => setTimeout(r, 220))
    }
    window.scrollTo(0, document.documentElement.scrollHeight); await new Promise((r) => setTimeout(r, 600))
    window.scrollTo(0, 0); await new Promise((r) => setTimeout(r, 900))
  })
}
// Gate support: count reveal elements still hidden after a full scroll (must be 0).
const hiddenReveals = (page) => page.evaluate(() =>
  [...document.querySelectorAll('[data-reveal]')].filter((e) => !e.hasAttribute('data-shown')).length)
const setGate = (name, ok, detail) => { report.gates[name] = { ok, detail } }

const browser = await launch()
try {
  const errors = []
  const overflow = {}
  const shots = {}

  for (const w of WIDTHS) {
    const ctx = await browser.newContext({ viewport: { width: w, height: 900 } })
    const page = await ctx.newPage()
    page.on('console', (m) => { if (m.type() === 'error') errors.push(`[${w}] console: ${m.text()}`) })
    page.on('pageerror', (e) => errors.push(`[${w}] pageerror: ${e.message}`))
    await page.goto(BASE, { waitUntil: 'networkidle' })
    await scrollThrough(page)
    const stillHidden = await hiddenReveals(page)
    if (stillHidden) errors.push(`[${w}] ${stillHidden} reveal element(s) never became visible after scrolling`)

    overflow[w] = await page.evaluate(() => {
      const d = document.documentElement
      return d.scrollWidth <= d.clientWidth + 1
    })
    const shot = path.join(OUT, `screenshot_${w}.png`)
    await page.screenshot({ path: shot, fullPage: true })
    shots[w] = shot

    if (w === WIDTHS[0]) {
      // ---- REAL keyboard focus: Tab must reach an interactive element WITH a visible focus indicator ----
      const interactiveCount = await page.evaluate(() => document.querySelectorAll(
        'button, a[href], input, select, textarea, [tabindex]:not([tabindex="-1"])').length)
      await page.keyboard.press('Tab')
      const f = await page.evaluate(() => {
        const el = document.activeElement
        if (!el || el === document.body) return { reached: false }
        const tag = el.tagName
        const interactive = ['BUTTON', 'A', 'INPUT', 'SELECT', 'TEXTAREA'].includes(tag) ||
          (el.getAttribute('tabindex') !== null && el.getAttribute('tabindex') !== '-1')
        const cs = getComputedStyle(el)
        const hasOutline = cs.outlineStyle !== 'none' && cs.outlineWidth !== '0px'
        const hasRing = cs.boxShadow !== 'none'
        return { reached: true, tag, interactive, visibleFocus: hasOutline || hasRing }
      })
      const kbOk = interactiveCount === 0
        ? true                                   // nothing focusable is acceptable
        : (f.reached && f.interactive && f.visibleFocus)
      setGate('keyboard_focus', kbOk, { interactiveCount, ...f })

      // ---- accessibility: initial render ----
      setGate('axe_serious_critical', true, [])
      const axe0 = await new AxeBuilder({ page }).analyze()
      setGate('axe_serious_critical', serious(axe0).length === 0, serious(axe0))

      // ---- accessibility AFTER interaction (click the first VISIBLE button / toggle) ----
      // V5: an application's desktop sidebar controls exist in the DOM but are hidden at 375 px; clicking
      // a hidden element would hang, so the gate interacts with the first button a user can actually see.
      // A covered (overlay / skip link) or unstable button must not crash the whole verification: use a
      // short click timeout, fall back to keyboard activation (a real user path), and report an
      // inoperable control as THIS gate failing — every remaining gate still runs.
      const interaction = await interactWithFirstVisibleButton(page)
      await page.waitForTimeout(200)
      const axe1 = await new AxeBuilder({ page }).analyze()
      setGate('axe_after_interaction', serious(axe1).length === 0 && interaction.method !== 'failed',
        { ...interaction, violations: serious(axe1) })
      // overflow must also hold in the interacted state
      overflow['375_after'] = await page.evaluate(() => {
        const d = document.documentElement; return d.scrollWidth <= d.clientWidth + 1
      })

      // ---- reduced motion: emulate + reload, expect no new errors ----
      const before = errors.length
      await page.emulateMedia({ reducedMotion: 'reduce' })
      await page.reload({ waitUntil: 'networkidle' })
      setGate('reduced_motion', errors.length === before, { new_errors: errors.length - before })

      // ---- WebGL fallback: block WebGL, reload, expect visible content (no crash) ----
      await ctx.addInitScript(() => {
        const orig = HTMLCanvasElement.prototype.getContext
        HTMLCanvasElement.prototype.getContext = function (type, ...a) {
          if (String(type).toLowerCase().includes('webgl')) return null
          return orig.call(this, type, ...a)
        }
      })
      await page.reload({ waitUntil: 'networkidle' })
      const hasContent = await page.evaluate(() => (document.body.innerText || '').trim().length > 0)
      setGate('webgl_fallback', hasContent, { note: 'webgl disabled; page still renders content' })
    }
    await ctx.close()
  }

  // ---- accessibility under DARK system color-scheme (separate context) ----
  {
    const ctxDark = await browser.newContext({ viewport: { width: 375, height: 900 }, colorScheme: 'dark' })
    const pDark = await ctxDark.newPage()
    await pDark.goto(BASE, { waitUntil: 'networkidle' })
    await scrollThrough(pDark)
    await pDark.screenshot({ path: path.join(OUT, 'screenshot_dark_375.png'), fullPage: true })
    const axeDark = await new AxeBuilder({ page: pDark }).analyze()
    setGate('axe_dark_scheme', serious(axeDark).length === 0,
      { scheme: 'dark', violations: serious(axeDark) })
    await ctxDark.close()
  }

  // ---- V5: application pages must also pass the functional acceptance suite (tests/app.mjs) ----
  {
    const probe = await browser.newContext({ viewport: { width: 1440, height: 900 } })
    const pp = await probe.newPage()
    await pp.goto(BASE, { waitUntil: 'networkidle' })
    const isApp = await pp.evaluate(() => !!document.querySelector('[data-app-shell]'))
    await probe.close()
    if (isApp) {
      EXPECTED.push('app_functional')
      const spec = loadActiveSpec(false)
      if (!spec || spec.kind !== 'application') setGate('app_functional', false, 'page is an application but the active spec could not be read')
      else {
        const res = await runAppChecks(browser, BASE, spec, OUT)
        fs.writeFileSync(path.join(OUT, 'app_report.json'), JSON.stringify(res, null, 2))
        const failed = Object.entries(res.checks).filter(([, c]) => c.ok === false).map(([k]) => k)
        setGate('app_functional', res.pass, { applicable: res.applicable, not_applicable: res.not_applicable, failed })
      }
    }
  }

  setGate('runtime_errors', errors.length === 0, errors.slice(0, 20))
  setGate('horizontal_overflow', Object.values(overflow).every(Boolean), overflow)
  setGate('responsive_screenshots', Object.keys(shots).length === WIDTHS.length, shots)
} catch (e) {
  report.fatal = String((e && e.stack) || e)
} finally {
  await browser.close()
}

// Fail closed: all expected gates must be present and the run must not have faulted.
const missing = EXPECTED.filter((g) => !(g in report.gates))
if (missing.length) report.missing_gates = missing
report.pass = !report.fatal && missing.length === 0 && Object.values(report.gates).every((g) => g.ok)
fs.writeFileSync(path.join(OUT, 'verify_report.json'), JSON.stringify(report, null, 2))
console.log(JSON.stringify({ pass: report.pass, missing: missing, gates: Object.fromEntries(
  Object.entries(report.gates).map(([k, v]) => [k, v.ok])), fatal: report.fatal }, null, 2))
process.exit(report.pass ? 0 : 1)
