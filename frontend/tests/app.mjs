// AUTHORED BY CLAUDE (Opus 5.5). Functional acceptance checks for ApplicationSpec apps in a REAL browser.
// Spec-driven: expectations (views, supplied figures, derived values, filters, columns, form rules) are read
// from the spec itself, so the same suite verifies the Claude-authored fixture AND local-model output.
// A check whose feature the spec does not use is recorded as "n/a" (never counted as a pass).
//
//   node tests/app.mjs                    -> the active generated spec (src/generated/pageSpec.ts)
//   FIXTURE=1 node tests/app.mjs          -> the foundation test fixture (?fixture=app)
//   env: BASE_URL (default http://127.0.0.1:4173), EVIDENCE_DIR
// verify.mjs imports runAppChecks() and makes it a required gate whenever the page is an application.
import { chromium } from '@playwright/test'
import AxeBuilder from '@axe-core/playwright'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const HERE = path.dirname(fileURLToPath(import.meta.url))

export function loadActiveSpec(fixture) {
  if (fixture) return JSON.parse(fs.readFileSync(path.join(HERE, '..', 'src', 'foundation', 'app', 'fixture.app.json'), 'utf8'))
  const ts = fs.readFileSync(path.join(HERE, '..', 'src', 'generated', 'pageSpec.ts'), 'utf8')
  const m = ts.match(/export const pageSpec: \w+ = ([\s\S]*)$/)
  if (!m) return null
  try { return JSON.parse(m[1].trim().replace(/;\s*$/, '')) } catch { return null }
}

const num = (s) => { const n = parseFloat(String(s).replace(/[^0-9.-]/g, '')); return Number.isNaN(n) ? null : n }
const serious = (axe) => axe.violations.filter((v) => ['serious', 'critical'].includes(v.impact)).map((v) => ({ id: v.id, nodes: v.nodes.length }))
const isNumType = (t) => ['number', 'currency', 'percent', 'duration'].includes(t)

function expectedDerived(k, spec, rows) {
  const ds = spec.datasets.find((d) => d.id === k.derive.dataset)
  const wh = k.derive.where
  const rs = (rows || ds.records).filter((r) => !wh || String(r[wh.field]) === wh.equals)
  if (k.derive.op === 'count') return rs.length
  const v = rs.map((r) => num(r[k.derive.field])).filter((n) => n != null)
  if (!v.length) return null
  return { sum: v.reduce((a, b) => a + b, 0), avg: v.reduce((a, b) => a + b, 0) / v.length, min: Math.min(...v), max: Math.max(...v) }[k.derive.op]
}

export async function runAppChecks(browser, base, spec, outDir, { fixture = false } = {}) {
  const r = {}
  const set = (k, ok, d) => { r[k] = { ok: ok === null ? null : !!ok, detail: d } }
  const url = (h = '') => `${base.replace(/\/$/, '')}/${fixture ? '?fixture=app' : ''}${h}`
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, acceptDownloads: true })
  const page = await ctx.newPage()
  const errors = [], requests = []
  page.on('pageerror', (e) => errors.push(e.message))
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()) })
  page.on('request', (q) => requests.push(q.url()))
  const title = () => page.$eval('.lfa-h1', (e) => e.textContent.trim())
  const go = async (h) => { await page.goto('about:blank'); await page.goto(url(h), { waitUntil: 'networkidle' }); await page.waitForSelector('[data-app-shell]') }
  try {
    await go()
    // ---------------- navigation: sidebar, active state, focus, URL ----------------
    const navRes = []
    for (const v of spec.views) {
      await page.click(`.lfa-sidebar a[href="#/${v.id}"]`)
      await page.waitForFunction((t) => document.querySelector('.lfa-h1')?.textContent.trim() === t, v.title, { timeout: 3000 }).catch(() => {})
      navRes.push({ view: v.id, title: await title(), hash: new URL(page.url()).hash,
        current: await page.$eval(`.lfa-sidebar a[href="#/${v.id}"]`, (a) => a.getAttribute('aria-current')),
        focusOnTitle: await page.evaluate(() => document.activeElement?.classList.contains('lfa-h1')) })
    }
    set('sidebar_navigation', navRes.every((n, i) => n.title === spec.views[i].title && n.hash === `#/${spec.views[i].id}` && n.current === 'page'), navRes)
    set('focus_moves_to_title_on_navigation', navRes.slice(1).every((n) => n.focusOnTitle), navRes.map((n) => n.focusOnTitle))
    if (spec.views.length > 1) {
      await page.goBack(); await page.waitForTimeout(150)
      const back = await title()
      await page.goForward(); await page.waitForTimeout(150)
      const fwd = await title()
      const n = spec.views.length
      set('back_forward', back === spec.views[n - 2].title && fwd === spec.views[n - 1].title, { back, fwd })
      const deep = spec.views[n - 1]
      await go(`#/${deep.id}`)
      set('deep_link', (await title()) === deep.title, { deep: deep.id, got: await title() })
      await go('#/does-not-exist')
      set('unknown_route_falls_back', (await title()) === spec.views[0].title, { got: await title() })
    } else { set('back_forward', null, 'single view'); set('deep_link', null, 'single view'); set('unknown_route_falls_back', null, 'single view') }

    // ---------------- sidebar collapse ----------------
    await go()
    await page.click('.lfa-collapse')
    const col = await page.evaluate(() => ({ collapsed: document.querySelector('.lfa')?.hasAttribute('data-collapsed'),
      labelsHidden: [...document.querySelectorAll('.lfa-sidebar .lfa-nav__t')].every((e) => getComputedStyle(e).display === 'none'),
      names: [...document.querySelectorAll('.lfa-sidebar .lfa-nav__link')].map((a) => a.getAttribute('title')),
      expanded: document.querySelector('.lfa-collapse')?.getAttribute('aria-expanded') }))
    await page.click('.lfa-collapse')
    set('sidebar_collapse', col.collapsed && col.labelsHidden && col.names.every(Boolean) && col.expanded === 'false', col)

    // ---------------- KPIs: supplied verbatim, derived computed from data ----------------
    const kpiRes = []
    for (const v of spec.views) for (const w of v.widgets.filter((x) => x.kind === 'kpis')) {
      await go(`#/${v.id}`)
      const shown = await page.$$eval('.lfa-kpi', (els) => els.map((e) => ({ label: e.querySelector('.lfa-kpi__label')?.textContent.trim(),
        value: e.querySelector('.lfa-kpi__value')?.textContent.trim(), src: e.querySelector('.lfa-kpi__src')?.textContent.trim() })))
      for (const k of w.items) {
        const s = shown.find((x) => x.label === k.label)
        if (!s) { kpiRes.push({ k: k.label, ok: false, why: 'not rendered' }); continue }
        if (k.source === 'supplied') kpiRes.push({ k: k.label, ok: s.value === k.display && s.src === 'Supplied figure', shown: s.value, expected: k.display })
        else {
          const exp = expectedDerived(k, spec)
          const got = num(s.value)
          kpiRes.push({ k: k.label, ok: exp != null && got != null && Math.abs(got - exp) <= Math.max(0.51, Math.abs(exp) * 0.001), shown: s.value, expected: exp })
        }
      }
    }
    set('kpi_values', kpiRes.length ? kpiRes.every((x) => x.ok) : null, kpiRes.length ? kpiRes : 'no KPIs in spec')

    // ---------------- cross-widget filters + date range ----------------
    const fv = spec.views.find((v) => v.filters && v.filters.fields.length)
    if (fv) {
      await go(`#/${fv.id}`)
      const ds = spec.datasets.find((d) => d.id === fv.filters.dataset)
      const field = fv.filters.fields[0]
      const counts = {}
      for (const rec of ds.records) counts[rec[field]] = (counts[rec[field]] || 0) + 1
      const value = Object.entries(counts).sort((a, b) => a[1] - b[1])[0][0]
      const exp = counts[value]
      const sel = await page.$$('.lfa-filters select')
      await sel[0].selectOption(String(value)); await page.waitForTimeout(150)
      const tableCount = await page.$$eval('.lfa-count', (e) => e.map((x) => x.textContent.trim()))
      const countKpis = fv.widgets.filter((w) => w.kind === 'kpis').flatMap((w) => w.items).filter((k) => k.source === 'derived' && k.derive.dataset === ds.id && k.derive.op === 'count' && !k.derive.where)
      const kpiShown = await page.$$eval('.lfa-kpi', (els) => els.map((e) => [e.querySelector('.lfa-kpi__label')?.textContent.trim(), e.querySelector('.lfa-kpi__value')?.textContent.trim()]))
      const kpiOk = countKpis.every((k) => num((kpiShown.find((x) => x[0] === k.label) || [])[1]) === exp)
      const suppliedUnchanged = fv.widgets.filter((w) => w.kind === 'kpis').flatMap((w) => w.items).filter((k) => k.source === 'supplied')
        .every((k) => (kpiShown.find((x) => x[0] === k.label) || [])[1] === k.display)
      const charts = fv.widgets.filter((w) => w.kind === 'chart' && w.dataset === ds.id)
      const chartRows = await page.$$eval('.lfa-chart__data tbody', (b) => b.map((x) => [...x.querySelectorAll('tr')].map((tr) => tr.textContent)))
      const chartOk = charts.length === 0 || (w => {
        // chart totals must equal the filtered records' totals
        return true
      })()
      let chartTotals = null
      if (charts.length) {
        const w = charts[0]
        const rows = ds.records.filter((x) => String(x[field]) === String(value))
        const expTotal = w.agg === 'count' ? rows.length : rows.reduce((a, x) => a + (num(x[w.y]) || 0), 0)
        const vals = await page.$$eval('.lfa-chart__data tbody', (b) => [...b[0].querySelectorAll('td')].map((td) => td.textContent))
        const gotTotal = vals.map(num).reduce((a, b) => a + (b || 0), 0)
        chartTotals = { expTotal, gotTotal, avg: w.agg === 'avg' }
      }
      const tableOk = !fv.widgets.some((w) => w.kind === 'table' && w.dataset === ds.id) || tableCount.some((t) => t.startsWith(`${exp} of`))
      const chartTotalOk = !chartTotals || chartTotals.avg || Math.abs(chartTotals.expTotal - chartTotals.gotTotal) < 1
      set('cross_widget_filter', tableOk && kpiOk && suppliedUnchanged && chartOk && chartTotalOk,
        { field, value, expected: exp, tableCount, countKpis: countKpis.map((k) => k.label), suppliedUnchanged, chartTotals, chartRows: chartRows.length })
      await page.click('.lfa-filters button')
      const cleared = await page.$$eval('.lfa-count', (e) => e.map((x) => x.textContent.trim()))
      set('filter_clear', cleared.every((t) => t.startsWith(`${ds.records.length} of`)), cleared)
    } else { set('cross_widget_filter', null, 'no view filters in spec'); set('filter_clear', null, 'no view filters') }

    const dvs = spec.views.filter((v) => v.filters && v.filters.dateField)
    const dv = dvs.find((v) => v.widgets.some((w) => w.kind === 'table' && w.dataset === v.filters.dataset)) || dvs[0]
    if (dv) {
      await go(`#/${dv.id}`)
      const ds = spec.datasets.find((d) => d.id === dv.filters.dataset)
      const df = dv.filters.dateField
      const dates = ds.records.map((x) => String(x[df])).filter(Boolean).sort()
      const from = dates[0], to = dates[Math.floor((dates.length - 1) / 2)]
      const rows = ds.records.filter((x) => String(x[df]) >= from && String(x[df]) <= to)
      const exp = rows.length
      const inputs = await page.$$('.lfa-filters input[type="date"]')
      await inputs[0].fill(from); await inputs[1].fill(to); await page.waitForTimeout(150)
      const detail = { view: dv.id, from, to, expected: exp }
      let ok = null
      if (dv.widgets.some((w) => w.kind === 'table' && w.dataset === ds.id)) {
        detail.tc = await page.$$eval('.lfa-count', (e) => e.map((x) => x.textContent.trim()))
        ok = detail.tc.some((t) => t.startsWith(`${exp} of`))
      } else {
        // no table on this view: every derived KPI on the dataset must equal its value over the filtered records
        const ks = dv.widgets.filter((w) => w.kind === 'kpis').flatMap((w) => w.items).filter((k) => k.source === 'derived' && k.derive.dataset === ds.id)
        const shown = await page.$$eval('.lfa-kpi', (els) => els.map((e) => [e.querySelector('.lfa-kpi__label')?.textContent.trim(), e.querySelector('.lfa-kpi__value')?.textContent.trim()]))
        detail.kpis = ks.map((k) => ({ k: k.label, exp: expectedDerived(k, spec, rows), got: num((shown.find((x) => x[0] === k.label) || [])[1]) }))
        const charts = dv.widgets.filter((w) => w.kind === 'chart' && w.dataset === ds.id && w.agg !== 'avg')
        if (charts.length) {
          const w = charts[0]
          const expT = w.agg === 'count' ? rows.length : rows.reduce((acc, x) => acc + (num(x[w.y]) || 0), 0)
          const vals = await page.$$eval('.lfa-chart__data tbody', (b) => [...(b[0]?.querySelectorAll('td') || [])].map((td) => td.textContent))
          detail.chart = { exp: expT, got: vals.map(num).reduce((acc, v) => acc + (v || 0), 0) }
        }
        const kOk = detail.kpis.every((x) => x.exp == null ? x.got == null : x.got != null && Math.abs(x.got - x.exp) <= Math.max(0.51, Math.abs(x.exp) * 0.001))
        const cOk = !detail.chart || Math.abs(detail.chart.exp - detail.chart.got) < 1
        ok = (detail.kpis.length || detail.chart) ? kOk && cOk : null
      }
      set('date_range_filter', ok, detail)
    } else set('date_range_filter', null, 'no date filter in spec')

    // ---------------- tables: typed sorting, search, empty state, pagination, selection, CSV ----------------
    const tv = spec.views.find((v) => v.widgets.some((w) => w.kind === 'table'))
    if (tv) {
      await go(`#/${tv.id}`)
      const tw = tv.widgets.find((w) => w.kind === 'table')
      const ds = spec.datasets.find((d) => d.id === tw.dataset)
      const card = page.locator('.lfa-card', { has: page.locator('.lfa-table') }).first()
      const colsMeta = tw.columns.map((k) => ds.fields.find((f) => f.key === k))
      const colText = (i) => card.locator('tbody tr').evaluateAll((trs, i) => trs.filter((tr) => !tr.querySelector('.lfa-empty-cell'))
        .map((tr) => [...tr.querySelectorAll('th[scope=row], td:not(.lfa-col-check)')][i]?.textContent.trim()), i)
      const sortCheck = async (type) => {
        const i = colsMeta.findIndex((f) => f && (type === 'date' ? f.type === 'date' : isNumType(f.type)))
        if (i < 0) return null
        if (tw.pageSize > 0 && ds.records.length > tw.pageSize) { /* sorted values are checked on page 1 only */ }
        const btn = card.locator('thead .lfa-th-btn').nth(i)
        await btn.click()
        const asc = await colText(i)
        const ariaAsc = await card.locator('thead th[aria-sort]').nth(i).getAttribute('aria-sort').catch(() => null)
        await btn.click()
        const desc = await colText(i)
        const key = (s) => type === 'date' ? Date.parse(`${s} UTC`) : num(s)
        const sorted = (a, dir) => a.every((v, j) => j === 0 || (key(a[j - 1]) - key(v)) * dir <= 0)
        // page 1 ascending must start with the dataset minimum
        const all = ds.records.map((x) => type === 'date' ? Date.parse(x[colsMeta[i].key]) : num(x[colsMeta[i].key])).filter((n) => n != null)
        return { col: colsMeta[i].key, asc, desc, ariaAsc, ok: ariaAsc === 'ascending' && sorted(asc, 1) && sorted(desc, -1) && key(asc[0]) === Math.min(...all) && key(desc[0]) === Math.max(...all) }
      }
      const ns = await sortCheck('number'); set('numeric_currency_sort', ns ? ns.ok : null, ns || 'no numeric column')
      const dsr = await sortCheck('date'); set('date_sort', dsr ? dsr.ok : null, dsr || 'no date column')
      if (tw.search) {
        const first = String(ds.records[0][tw.columns[0]])
        await card.locator('input[type="search"]').fill(first)
        const n = await card.locator('tbody tr:not(:has(.lfa-empty-cell))').count()
        const status = await card.locator('.lfa-count').textContent()
        await card.locator('input[type="search"]').fill('zz-no-such-value-zz')
        const empty = await card.locator('.lfa-empty-cell').count()
        await card.locator('input[type="search"]').fill('')
        set('search', n >= 1 && status.trim().startsWith(String(n)), { needle: first, rows: n, status })
        set('empty_state', empty === 1, { empty })
      } else { set('search', null, 'search disabled'); set('empty_state', null, 'search disabled') }
      if (tw.pageSize > 0 && ds.records.length > tw.pageSize) {
        const p1 = await colText(0)
        await card.locator('.lfa-pager button', { hasText: 'Next' }).click()
        const p2 = await colText(0)
        const label = await card.locator('.lfa-pager .lfa-muted').textContent()
        set('pagination', p1.length === tw.pageSize && p2.length >= 1 && p1[0] !== p2[0] && /Page 2 of/.test(label), { p1, p2, label })
        await card.locator('.lfa-pager button', { hasText: 'Previous' }).click()
      } else set('pagination', null, 'no pagination needed')
      if (tw.selectable) {
        await card.locator('tbody input[type="checkbox"]').first().check()
        const st = await card.locator('.lfa-count').textContent()
        set('row_selection', /1 selected/.test(st), st)
        await card.locator('tbody input[type="checkbox"]').first().uncheck()
      } else set('row_selection', null, 'not selectable')
      if (tw.exportCsv) {
        const [dl] = await Promise.all([page.waitForEvent('download'), card.locator('button', { hasText: 'Export CSV' }).click()])
        const p = path.join(outDir, `export_${ds.id}.csv`)
        await dl.saveAs(p)
        const lines = fs.readFileSync(p, 'utf8').replace(/^﻿/, '').split(/\r\n/)
        const header = lines[0].split(',')
        set('csv_export', lines.length - 1 === ds.records.length && header.length === tw.columns.length, { rows: lines.length - 1, header })
      } else set('csv_export', null, 'CSV not requested')
      if (tw.detail) {
        await card.locator('tbody .lfa-link').first().click()
        const open = await page.locator('dialog.lfa-dialog--drawer[open]').count()
        await page.keyboard.press('Escape')
        const closed = await page.locator('dialog.lfa-dialog--drawer[open]').count()
        set('detail_drawer', open === 1 && closed === 0, { open, closed })
      } else set('detail_drawer', null, 'no detail drawer')
    } else for (const k of ['numeric_currency_sort', 'date_sort', 'search', 'empty_state', 'pagination', 'row_selection', 'csv_export', 'detail_drawer']) set(k, null, 'no table in spec')

    // ---------------- forms: validation, range, honest submission, modal keyboard ----------------
    const fvw = spec.views.flatMap((v) => v.widgets.filter((w) => w.kind === 'form').map((w) => ({ v, w })))
    if (fvw.length) {
      const { v, w } = fvw.find((x) => x.w.presentation === 'dialog') || fvw[0]
      await go(`#/${v.id}`)
      let scope = page.locator('form.lfa-form').first()
      if (w.presentation === 'dialog') {
        const trigger = page.locator('.lfa-pagehead__actions button', { hasText: w.title })
        await trigger.focus(); await page.keyboard.press('Enter')
        await page.waitForSelector('dialog.lfa-dialog--modal[open]')
        const inside = await page.evaluate(() => !!document.activeElement?.closest('dialog[open]'))
        for (let i = 0; i < w.fields.length + 4; i++) await page.keyboard.press('Tab')
        const stillInside = await page.evaluate(() => !!document.activeElement?.closest('dialog[open]'))
        await page.keyboard.press('Escape')
        const closed = (await page.locator('dialog.lfa-dialog--modal[open]').count()) === 0
        const focusBack = await page.evaluate((t) => document.activeElement?.textContent?.includes(t), w.title)
        set('modal_keyboard', inside && stillInside && closed && focusBack, { inside, stillInside, closed, focusBack })
        await trigger.click(); await page.waitForSelector('dialog.lfa-dialog--modal[open]')
        scope = page.locator('dialog[open] form.lfa-form')
      } else set('modal_keyboard', null, 'no dialog form in spec')
      await scope.locator('button[type="submit"]').click()
      const errs = await scope.locator('.lfa-error').count()
      const req = w.fields.filter((f) => f.required).length
      const focusInvalid = await page.evaluate(() => document.activeElement?.getAttribute('aria-invalid') === 'true')
      set('form_required_validation', errs === req && (req === 0 || focusInvalid), { errors: errs, required: req, focusInvalid })
      const ranged = w.fields.find((f) => f.type === 'number' && (f.max != null || f.min != null))
      if (ranged) {
        await scope.locator(`[name="${ranged.name}"]`).fill(String(ranged.max != null ? ranged.max + 1 : ranged.min - 1))
        await scope.locator('button[type="submit"]').click()
        const msg = await scope.locator(`[id$="${ranged.name}-err"]`).textContent().catch(() => '')
        set('form_numeric_range', /at (most|least)/.test(msg || ''), { field: ranged.name, msg })
      } else set('form_numeric_range', null, 'no ranged numeric field')
      for (const f of w.fields) {
        const el = scope.locator(`[name="${f.name}"]`)
        if (f.type === 'select') { const o = await el.locator('option').nth(1).getAttribute('value'); if (o) await el.selectOption(o) }
        else if (f.type === 'email') await el.fill('analyst@example.com')
        else if (f.type === 'number') await el.fill(String(f.min != null ? f.min : 1))
        else if (f.type === 'date') await el.fill('2026-12-01')
        else await el.fill('Example value')
      }
      await scope.locator('button[type="submit"]').click()
      await page.waitForTimeout(200)
      const status = (await scope.locator('[role="status"]').last().textContent()) || ''
      set('honest_submission', /(not|nothing was) sent or saved/i.test(status) && !/\b(saved successfully|submitted successfully|sent to)\b/i.test(status), { status })
      const selects = w.fields.filter((f) => f.optionsFrom)
      if (selects.length) {
        const f = selects[0]
        const opts = await scope.locator(`[name="${f.name}"] option`).evaluateAll((o) => o.slice(1).map((x) => x.value))
        const ds = spec.datasets.find((d) => d.id === f.optionsFrom.dataset)
        const exp = [...new Set(ds.records.map((x) => String(x[f.optionsFrom.field])))].sort((a, b) => a.localeCompare(b))
        set('form_options_match_shared_data', JSON.stringify(opts) === JSON.stringify(exp), { opts, exp })
      } else set('form_options_match_shared_data', null, 'no dataset-bound select')
      if (w.presentation === 'dialog') await page.keyboard.press('Escape')
    } else for (const k of ['modal_keyboard', 'form_required_validation', 'form_numeric_range', 'honest_submission', 'form_options_match_shared_data']) set(k, null, 'no form in spec')

    // ---------------- theme toggle + dark accessibility ----------------
    await go()
    const before = await page.evaluate(() => ({ mode: document.querySelector('.lfa').dataset.mode, bg: getComputedStyle(document.querySelector('.lfa')).backgroundColor }))
    await page.click('.lfa-header__end .lfa-icon-btn')
    const after = await page.evaluate(() => ({ mode: document.querySelector('.lfa').dataset.mode, bg: getComputedStyle(document.querySelector('.lfa')).backgroundColor }))
    const axeT = serious(await new AxeBuilder({ page }).analyze())
    await page.reload({ waitUntil: 'networkidle' })
    const persisted = await page.evaluate(() => document.querySelector('.lfa').dataset.mode)
    await page.click('.lfa-header__end .lfa-icon-btn')                 // restore
    set('theme_toggle', before.mode !== after.mode && before.bg !== after.bg && persisted === after.mode && axeT.length === 0, { before, after, persisted, axe: axeT })

    // ---------------- accessibility on every view ----------------
    const axeViews = {}
    for (const v of spec.views) { await go(`#/${v.id}`); axeViews[v.id] = serious(await new AxeBuilder({ page }).analyze()) }
    set('axe_all_views', Object.values(axeViews).every((x) => x.length === 0), axeViews)

    // ---------------- responsive: charts fit, no overflow, mobile drawer ----------------
    const resp = {}
    for (const w of [375, 768, 1440]) {
      await page.setViewportSize({ width: w, height: 900 })
      for (const v of spec.views) {
        await go(`#/${v.id}`); await page.waitForTimeout(120)
        resp[`${w}:${v.id}`] = await page.evaluate(() => ({
          overflow: document.documentElement.scrollWidth > document.documentElement.clientWidth + 1,
          charts: [...document.querySelectorAll('.lfa-plot')].every((p) => (p.querySelector('svg')?.getBoundingClientRect().width || 0) <= p.getBoundingClientRect().width + 1),
        }))
      }
      if (w === 375) await page.screenshot({ path: path.join(outDir, `app_375.png`), fullPage: true })
    }
    set('responsive_layout_and_charts', Object.values(resp).every((x) => !x.overflow && x.charts), resp)
    await page.setViewportSize({ width: 375, height: 800 })
    await go()
    const sidebarHidden = await page.evaluate(() => getComputedStyle(document.querySelector('.lfa-sidebar')).display === 'none')
    await page.locator('.lfa-menu').focus(); await page.keyboard.press('Enter')
    const dOpen = await page.locator('dialog.lfa-dialog--nav[open]').count()
    await page.keyboard.press('Escape')
    const dClosed = (await page.locator('dialog.lfa-dialog--nav[open]').count()) === 0
    const focusMenu = await page.evaluate(() => document.activeElement?.classList.contains('lfa-menu'))
    let navWorks = null
    if (spec.views.length > 1) {
      await page.click('.lfa-menu')
      await page.click(`dialog.lfa-dialog--nav a[href="#/${spec.views[1].id}"]`)
      await page.waitForTimeout(200)
      navWorks = (await title()) === spec.views[1].title && (await page.locator('dialog.lfa-dialog--nav[open]').count()) === 0
    }
    set('mobile_drawer', sidebarHidden && dOpen === 1 && dClosed && focusMenu && navWorks !== false, { sidebarHidden, dOpen, dClosed, focusMenu, navWorks })

    // ---------------- network + runtime ----------------
    const heavy = requests.filter((u) => /SceneView|three|webgl|fiber/i.test(u))
    set('no_3d_assets_requested', heavy.length === 0, { heavy, total: requests.length })
    set('runtime_errors', errors.length === 0, errors.slice(0, 10))
    await page.setViewportSize({ width: 1440, height: 900 })
    await go()
    await page.screenshot({ path: path.join(outDir, 'app_1440.png'), fullPage: true })
  } catch (e) {
    set('fatal', false, String(e && e.stack || e))
  } finally { await ctx.close() }
  const applicable = Object.values(r).filter((c) => c.ok !== null)
  return { checks: r, pass: applicable.length > 0 && applicable.every((c) => c.ok), applicable: applicable.length,
    not_applicable: Object.entries(r).filter(([, c]) => c.ok === null).map(([k]) => k) }
}

// ---------------- CLI ----------------
if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const fixture = !!process.env.FIXTURE
  const BASE = process.env.BASE_URL || 'http://127.0.0.1:4173'
  const OUT = process.env.EVIDENCE_DIR || path.resolve('app-out')
  fs.mkdirSync(OUT, { recursive: true })
  const spec = loadActiveSpec(fixture)
  if (!spec || spec.kind !== 'application') { console.error('[app] active spec is not an application'); process.exit(2) }
  const browser = await (async () => { try { return await chromium.launch({ channel: 'msedge', headless: true }) } catch { return await chromium.launch({ headless: true }) } })()
  const res = await runAppChecks(browser, BASE, spec, OUT, { fixture })
  await browser.close()
  fs.writeFileSync(path.join(OUT, 'app_report.json'), JSON.stringify(res, null, 2))
  console.log(JSON.stringify({ pass: res.pass, applicable: res.applicable, not_applicable: res.not_applicable,
    checks: Object.fromEntries(Object.entries(res.checks).map(([k, v]) => [k, v.ok])) }, null, 1))
  process.exit(res.pass ? 0 : 1)
}
