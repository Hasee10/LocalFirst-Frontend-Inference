// AUTHORED BY CLAUDE (Demo C). Functional checks for the interactive interface sections, in a real browser.
// Usage: BASE_URL=http://127.0.0.1:4173 EVIDENCE_DIR=<dir> node tests/interface.mjs
// Proves REAL behaviour (not just rendering): filtering narrows rows and announces the count, sorting
// reorders rows and sets aria-sort, an empty submit shows errors and focuses the first invalid field,
// a valid submit reports honestly that nothing was sent (no backend connected).
import { chromium } from '@playwright/test'
import fs from 'node:fs'
import path from 'node:path'

const BASE = process.env.BASE_URL || 'http://127.0.0.1:4173'
const OUT = process.env.EVIDENCE_DIR || path.resolve('interface-out')
fs.mkdirSync(OUT, { recursive: true })
const r = { base: BASE, checks: {} }
const set = (k, ok, d) => { r.checks[k] = { ok: !!ok, detail: d } }

const browser = await (async () => { try { return await chromium.launch({ channel: 'msedge', headless: true }) } catch { return await chromium.launch({ headless: true }) } })()
try {
  const page = await (await browser.newContext({ viewport: { width: 1280, height: 900 } })).newPage()
  const errors = []; page.on('pageerror', (e) => errors.push(e.message))
  await page.goto(BASE, { waitUntil: 'networkidle' })
  const table = await page.$('.lf-table')
  if (table) {
    const rows = () => page.$$eval('.lf-table tbody tr', (t) => t.filter((x) => !x.querySelector('td[colspan]')).length)
    const total = await rows()
    const firstCell = await page.$eval('.lf-table tbody tr td', (td) => td.textContent.trim())
    const needle = firstCell.slice(0, Math.max(2, Math.min(5, firstCell.length)))
    await page.fill('input[type="search"]', needle)
    const filtered = await rows()
    const status = await page.$eval('.lf-table-bar [role="status"]', (s) => s.textContent.trim())
    set('filter_narrows_rows', filtered >= 1 && filtered <= total && status.startsWith(String(filtered)), { total, needle, filtered, status })
    await page.fill('input[type="search"]', 'zzzz-no-match-zzzz')
    set('filter_empty_state', (await page.$$eval('.lf-table tbody td[colspan]', (t) => t.length)) === 1, {})
    await page.fill('input[type="search"]', '')
    const col = await page.$$('.lf-th-btn')
    const idx = col.length > 1 ? 1 : 0
    const before = await page.$$eval('.lf-table tbody tr', (t, i) => t.map((x) => x.children[i]?.textContent.trim()), idx)
    await col[idx].click()
    const asc = await page.$$eval('.lf-table tbody tr', (t, i) => t.map((x) => x.children[i]?.textContent.trim()), idx)
    const sortAttr = await page.$$eval('.lf-table th', (t, i) => t[i].getAttribute('aria-sort'), idx)
    await col[idx].click()
    const desc = await page.$$eval('.lf-table tbody tr', (t, i) => t.map((x) => x.children[i]?.textContent.trim()), idx)
    set('sort_toggles', sortAttr === 'ascending' && JSON.stringify(asc) === JSON.stringify([...desc].reverse()), { before, asc, desc, sortAttr })
    set('example_data_labelled', (await page.content()).includes('Example data'), {})
  } else set('table_present', false, 'no data table on page')
  const form = await page.$('form.lf-form')
  if (form) {
    await page.click('form.lf-form button[type="submit"]')
    const errs = await page.$$eval('.lf-error', (e) => e.map((x) => x.textContent))
    const focusedInvalid = await page.evaluate(() => document.activeElement?.getAttribute('aria-invalid') === 'true')
    set('empty_submit_shows_errors_and_focuses', errs.length >= 1 && focusedInvalid, { errors: errs })
    for (const el of await page.$$('form.lf-form input, form.lf-form select, form.lf-form textarea')) {
      const t = await el.evaluate((n) => n.tagName === 'SELECT' ? 'select' : (n.getAttribute('type') || n.tagName.toLowerCase()))
      if (t === 'select') { const v = await el.$$eval('option:not([disabled])', (o) => o[0]?.value); if (v) await el.selectOption(v) }
      else if (t === 'email') await el.fill('dispatch@example.com')
      else if (t === 'number') await el.fill('3')
      else await el.fill('Example value')
    }
    await page.click('form.lf-form button[type="submit"]')
    const msg = await page.$eval('form.lf-form [role="status"]', (s) => s.textContent.trim())
    set('valid_submit_is_honest_without_backend', /nothing was sent/i.test(msg), { msg })
    await page.screenshot({ path: path.join(OUT, 'interface_after_submit.png'), fullPage: true })
  } else set('form_present', false, 'no form on page')
  set('runtime_errors', errors.length === 0, errors)
} finally { await browser.close() }
r.pass = Object.values(r.checks).every((c) => c.ok)
fs.writeFileSync(path.join(OUT, 'interface_report.json'), JSON.stringify(r, null, 2))
console.log(JSON.stringify(r, null, 1))
process.exit(r.pass ? 0 : 1)
