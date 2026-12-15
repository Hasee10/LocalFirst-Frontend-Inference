// AUTHORED BY CLAUDE (Phase F). Practical lab performance benchmark of a BUILT frontend (no AI involved).
// Usage: BASE_URL=http://127.0.0.1:4173 EVIDENCE_DIR=<dir> node tests/perf.mjs
// Profiles (documented, reproducible):
//   desktop : 1440x900, no CPU/network throttling
//   mobile  : 375x812, CPU throttled 4x (CDP), network 150 ms RTT / 1.6 Mbps down / 750 kbps up
// Measures: FCP, LCP, CLS (load + full scroll), long-task total, lab interaction latency (Event Timing
// for real keyboard/click/typing interactions -> an INP *proxy*, not field INP), JS/CSS/font transfer
// bytes, runtime errors, horizontal overflow, rAF frame rate with a 3D scene in view vs. scrolled away
// (offscreen suspension), and the canvas device-pixel-ratio actually used (adaptive quality).
// Lab numbers on ONE machine do not establish real-user Core Web Vitals.
import { chromium } from '@playwright/test'
import fs from 'node:fs'
import path from 'node:path'

const BASE = process.env.BASE_URL || 'http://127.0.0.1:4173'
const OUT = process.env.EVIDENCE_DIR || path.resolve('perf-out')
fs.mkdirSync(OUT, { recursive: true })

const PROFILES = {
  desktop: { viewport: { width: 1440, height: 900 }, cpu: 1, net: null },
  mobile: { viewport: { width: 375, height: 812 }, cpu: Number(process.env.MOBILE_CPU || 4), mobile: true,
            net: { latency: 150, downloadThroughput: 200000, uploadThroughput: 93750 } },
}

const INIT = () => {
  window.__perf = { lcp: 0, cls: 0, longtask: 0, events: [], fcp: 0 }
  const obs = (type, fn, extra = {}) => { try { new PerformanceObserver((l) => l.getEntries().forEach(fn)).observe({ type, buffered: true, ...extra }) } catch {} }
  obs('largest-contentful-paint', (e) => { window.__perf.lcp = e.renderTime || e.loadTime || e.startTime })
  obs('layout-shift', (e) => { if (!e.hadRecentInput) window.__perf.cls += e.value })
  obs('longtask', (e) => { window.__perf.longtask += e.duration })
  obs('event', (e) => { if (e.interactionId) window.__perf.events.push({ name: e.name, d: e.duration }) }, { durationThreshold: 16 })
  obs('paint', (e) => { if (e.name === 'first-contentful-paint') window.__perf.fcp = e.startTime })
}

async function fps(page, ms = 2500) {
  return page.evaluate((ms) => new Promise((res) => {
    const t = []; const t0 = performance.now()
    const f = (now) => {
      t.push(now)
      if (now - t0 < ms) return requestAnimationFrame(f)
      const d = t.slice(1).map((v, i) => v - t[i]).sort((a, b) => a - b)
      res({ fps: Math.round((t.length - 1) / ((t[t.length - 1] - t[0]) / 1000)), frame_ms_p95: +(d[Math.floor(d.length * 0.95)] || 0).toFixed(1) })
    }
    requestAnimationFrame(f)
  }), ms)
}

const browser = await (async () => {
  try { return await chromium.launch({ channel: 'msedge', headless: true }) }
  catch { return await chromium.launch({ headless: true }) }
})()
const report = { base: BASE, at: new Date().toISOString(), profiles: {},
  note: 'lab measurements on one machine (headless, software WebGL); INP is a lab proxy, not field data' }
try {
  for (const [name, prof] of Object.entries(PROFILES)) {
    const ctx = await browser.newContext({ viewport: prof.viewport, isMobile: !!prof.mobile, hasTouch: !!prof.mobile })
    const page = await ctx.newPage()
    const cdp = await ctx.newCDPSession(page)
    await cdp.send('Network.enable')
    await cdp.send('Network.setCacheDisabled', { cacheDisabled: true })
    if (prof.cpu > 1) await cdp.send('Emulation.setCPUThrottlingRate', { rate: prof.cpu })
    if (prof.net) await cdp.send('Network.emulateNetworkConditions', { offline: false, ...prof.net })
    const errors = []
    page.on('pageerror', (e) => errors.push(e.message))
    const bytes = { js: 0, css: 0, font: 0, other: 0 }
    page.on('response', async (r) => {
      try {
        const len = Number((await r.headerValue('content-length')) || 0) || (await r.body()).length
        const t = r.request().resourceType()
        bytes[t === 'script' ? 'js' : t === 'stylesheet' ? 'css' : t === 'font' ? 'font' : 'other'] += len
      } catch {}
    })
    await page.addInitScript(INIT)
    const t0 = Date.now()
    await page.goto(BASE, { waitUntil: 'load' })
    await page.waitForTimeout(2500)
    const load_ms = Date.now() - t0
    const hasScene = await page.evaluate(() => !!document.querySelector('[data-lf-scene] canvas'))
    const atTop = await fps(page)
    const dpr = await page.evaluate(() => { const c = document.querySelector('[data-lf-scene] canvas'); return c ? +(c.width / c.getBoundingClientRect().width).toFixed(2) : null })
    await page.evaluate(async () => {
      for (let y = 0; y < document.documentElement.scrollHeight; y += 500) { scrollTo(0, y); await new Promise((r) => setTimeout(r, 150)) }
    })
    await page.evaluate(() => scrollTo(0, document.documentElement.scrollHeight))
    await page.waitForTimeout(600)
    const away = await fps(page, 1500)
    await page.evaluate(() => scrollTo(0, 0)); await page.waitForTimeout(400)
    await page.keyboard.press('Tab'); await page.keyboard.press('Tab')
    // V5: application pages hide desktop-only controls on mobile, so interact with VISIBLE elements only
    const visible = async (sel) => { for (const e of await page.$$(sel)) if (await e.isVisible()) return e; return null }
    const sortBtn = await visible('.lf-th-btn, .lfa-th-btn'); if (sortBtn) { await sortBtn.scrollIntoViewIfNeeded(); await sortBtn.click() }
    const filter = await visible('input[type="search"]'); if (filter) { await filter.click(); await filter.type('ab', { delay: 60 }) }
    const nav = await visible('nav a[href^="#"]:not([href="#top"])'); if (nav) await nav.click()
    await page.waitForTimeout(600)
    const p = await page.evaluate(() => window.__perf)
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1)
    const ev = p.events.map((e) => e.d).sort((a, b) => b - a)
    report.profiles[name] = {
      throttling: { cpu: prof.cpu, network: prof.net }, load_event_ms: load_ms,
      fcp_ms: Math.round(p.fcp), lcp_ms: Math.round(p.lcp), cls: +p.cls.toFixed(4), long_task_ms: Math.round(p.longtask),
      interaction_latency_ms_max: ev.length ? Math.round(ev[0]) : null, interactions_observed: ev.length,
      slowest_events: [...p.events].sort((a, b) => b.d - a.d).slice(0, 5).map((e) => `${e.name}:${Math.round(e.d)}`),
      transfer_bytes: bytes, has_3d: hasScene, canvas_dpr: dpr,
      fps_scene_in_view: atTop, fps_scene_scrolled_away: away, runtime_errors: errors, horizontal_overflow: overflow,
    }
    await page.screenshot({ path: path.join(OUT, `perf_${name}.png`) })
    await ctx.close()
    console.log(name, JSON.stringify(report.profiles[name]))
  }
} finally { await browser.close() }
const d = report.profiles.desktop, m = report.profiles.mobile
report.targets = {
  lcp_le_2500ms_mobile: !!m && m.lcp_ms <= 2500,
  cls_le_0_1: !!d && !!m && d.cls <= 0.1 && m.cls <= 0.1,
  interaction_le_200ms_lab: !!d && !!m && (d.interaction_latency_ms_max ?? 0) <= 200 && (m.interaction_latency_ms_max ?? 0) <= 200,
  zero_runtime_errors: !!d && !!m && !d.runtime_errors.length && !m.runtime_errors.length,
  zero_overflow: !!d && !!m && !d.horizontal_overflow && !m.horizontal_overflow,
}
fs.writeFileSync(path.join(OUT, 'perf.json'), JSON.stringify(report, null, 2))
console.log(JSON.stringify(report.targets))
