// AUTHORED BY CLAUDE (V4 release gate). Diagnostic companion to perf.mjs: under the SAME mobile profile
// (375x812, CPU 4x, 150 ms RTT, 1.6 Mbps), record WHEN each resource arrives, when the document parses,
// when first paint happens, and where main-thread long tasks sit — so the LCP gap can be attributed to
// network, script evaluation, rendering or fonts instead of guessed.
// Usage: BASE_URL=... OUT=<file.json> [MOBILE_CPU=4] node tests/perf_diag.mjs
import { chromium } from '@playwright/test'
import fs from 'node:fs'

const BASE = process.env.BASE_URL || 'http://127.0.0.1:4173'
const CPU = Number(process.env.MOBILE_CPU || 4)
const browser = await (async () => { try { return await chromium.launch({ channel: 'msedge', headless: true }) } catch { return await chromium.launch({ headless: true }) } })()
const ctx = await browser.newContext({ viewport: { width: 375, height: 812 }, isMobile: true, hasTouch: true })
const page = await ctx.newPage()
const cdp = await ctx.newCDPSession(page)
await cdp.send('Network.enable')
await cdp.send('Network.setCacheDisabled', { cacheDisabled: true })
if (CPU > 1) await cdp.send('Emulation.setCPUThrottlingRate', { rate: CPU })
await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 150, downloadThroughput: 200000, uploadThroughput: 93750 })
await page.addInitScript(() => {
  window.__d = { lt: [], lcp: [] }
  new PerformanceObserver((l) => l.getEntries().forEach((e) => window.__d.lt.push([Math.round(e.startTime), Math.round(e.duration)]))).observe({ type: 'longtask', buffered: true })
  new PerformanceObserver((l) => l.getEntries().forEach((e) => window.__d.lcp.push([Math.round(e.startTime), e.element ? e.element.tagName + '.' + (e.element.className || '') : '?', e.size]))).observe({ type: 'largest-contentful-paint', buffered: true })
})
await page.goto(BASE, { waitUntil: 'load' })
await page.waitForTimeout(4000)
const d = await page.evaluate(() => {
  const nav = performance.getEntriesByType('navigation')[0]
  const paint = Object.fromEntries(performance.getEntriesByType('paint').map((p) => [p.name, Math.round(p.startTime)]))
  const res = performance.getEntriesByType('resource').map((r) => ({ name: r.name.split('/').pop().slice(0, 40), type: r.initiatorType,
    start: Math.round(r.startTime), end: Math.round(r.responseEnd), kb: Math.round((r.encodedBodySize || r.transferSize || 0) / 1024) }))
  return { nav: { responseEnd: Math.round(nav.responseEnd), domInteractive: Math.round(nav.domInteractive), dcl: Math.round(nav.domContentLoadedEventEnd), load: Math.round(nav.loadEventEnd) },
    paint, resources: res, longtasks: window.__d.lt, lcp: window.__d.lcp, htmlTextChars: (document.querySelector('#root')?.innerText || '').length }
})
await browser.close()
const out = { base: BASE, cpu: CPU, ...d }
if (process.env.OUT) fs.writeFileSync(process.env.OUT, JSON.stringify(out, null, 2))
console.log(JSON.stringify(out, null, 1))
