// AUTHORED BY CLAUDE (V5). Screenshots of every view of the active application spec (evidence only).
// BASE_URL=http://127.0.0.1:4180 OUT_DIR=<dir> [MODE=dark] [WIDTH=1440] node tests/shots_app.mjs
import { chromium } from '@playwright/test'
import fs from 'node:fs'
import path from 'node:path'
import { loadActiveSpec } from './app.mjs'
const BASE = process.env.BASE_URL || 'http://127.0.0.1:4173'
const OUT = process.env.OUT_DIR || 'app-shots'
const W = +(process.env.WIDTH || 1440)
fs.mkdirSync(OUT, { recursive: true })
const spec = loadActiveSpec(!!process.env.FIXTURE)
const b = await (async () => { try { return await chromium.launch({ channel: 'msedge', headless: true }) } catch { return await chromium.launch() } })()
const ctx = await b.newContext({ viewport: { width: W, height: 900 } })
const p = await ctx.newPage()
if (process.env.MODE) await p.addInitScript((m) => { try { localStorage.setItem(`lfa-theme:${m.brand}`, m.mode) } catch {} }, { brand: spec.brand, mode: process.env.MODE })
for (const v of spec.views) {
  await p.goto('about:blank'); await p.goto(`${BASE}/${process.env.FIXTURE ? '?fixture=app' : ''}#/${v.id}`, { waitUntil: 'networkidle' })
  await p.waitForTimeout(300)
  await p.screenshot({ path: path.join(OUT, `${v.id}_${W}${process.env.MODE ? '_' + process.env.MODE : ''}.png`), fullPage: true })
}
await b.close(); console.log('shots', spec.views.map((v) => v.id))
