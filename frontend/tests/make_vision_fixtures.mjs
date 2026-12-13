// AUTHORED BY CLAUDE (Phase B4). Realistic web-UI vision fixtures: the same small product section rendered
// once clean and nine times with exactly ONE known defect each. Rendered by a real browser (Edge/Chromium).
// Usage:  cd frontend; node tests/make_vision_fixtures.mjs   (writes benchmark/fixtures/vision_web/)
import { chromium } from '@playwright/test'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const OUT = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..', 'benchmark', 'fixtures', 'vision_web')
fs.mkdirSync(OUT, { recursive: true })

const base = (css, body) => `<!doctype html><html><head><style>
  body{margin:0;font-family:Segoe UI,Arial,sans-serif;background:#f6f4ef;color:#141414}
  .wrap{padding:40px 48px;width:800px;box-sizing:border-box}
  .eyebrow{font-size:12px;letter-spacing:.2em;text-transform:uppercase;color:#555;margin:0 0 12px}
  h1{font-size:44px;line-height:1.05;margin:0 0 16px;font-weight:800;max-width:520px}
  p{font-size:17px;line-height:1.55;color:#444;margin:0 0 22px;max-width:460px}
  .btn{display:inline-block;background:#1d4ed8;color:#fff;padding:12px 20px;font-weight:600;border-radius:4px}
  .row{display:flex;gap:20px;margin-top:34px}
  .card{flex:1;background:#fff;border:1px solid #ddd;border-radius:6px;padding:18px}
  .card h3{margin:0 0 6px;font-size:18px} .card p{font-size:14px;margin:0}
  .shot{position:absolute;right:48px;top:46px;width:200px;height:150px;border-radius:6px;background:#fff;border:1px solid #ddd;
        background-image:linear-gradient(#e5e7eb 0 0),linear-gradient(#93c5fd 0 0),linear-gradient(#e5e7eb 0 0);
        background-size:60% 10px,80% 46px,70% 10px;background-position:16px 18px,16px 46px,16px 110px;background-repeat:no-repeat}
  ${css}</style></head><body><div class="wrap" style="position:relative">${body}</div></body></html>`

const content = (o = {}) => `
  <p class="eyebrow">${o.eyebrow ?? 'Fleet software'}</p>
  <h1 ${o.h1 ?? ''}>${o.title ?? 'See every robot on one screen'}</h1>
  <p ${o.p ?? ''}>${o.lede ?? 'Live status, task queues and maintenance windows for each warehouse, in one view.'}</p>
  <span class="btn">Request a pilot</span>
  ${o.visual ?? '<div class="shot"></div>'}
  <div class="row" ${o.row ?? ''}>
    <div class="card" ${o.c1 ?? ''}><h3 ${o.h3 ?? ''}>Live status</h3><p>Position and battery for every unit.</p></div>
    <div class="card" ${o.c2 ?? ''}><h3>Task queues</h3><p>Reassign work when a unit goes down.</p></div>
    <div class="card" ${o.c3 ?? ''}><h3>Maintenance</h3><p>Planned windows without stopping lines.</p></div>
  </div>`

const FIX = {
  good_control: { cat: 'none', html: base('', content()) },
  poor_contrast: { cat: 'contrast', html: base('p,.card p{color:#cfcfcf!important} h1{color:#bdbdbd}', content()) },
  clipped_text: { cat: 'clipped_text', html: base('.card{height:58px;overflow:hidden}', content({
    c1: '', lede: 'Live status, task queues and maintenance windows for each warehouse, in one view.' }).replace(
    '<p>Position and battery for every unit.</p>', '<p>Position, battery, current task, error codes, firmware version and the last five events for every unit in the fleet.</p>')) },
  overlapping: { cat: 'overlap', html: base('.shot{right:auto;left:300px;top:60px;width:300px;height:160px}', content()) },
  excessive_whitespace: { cat: 'whitespace', html: base('.row{margin-top:300px} h1{margin-bottom:120px}', content()) },
  misaligned: { cat: 'misalignment', html: base('.card:nth-child(2){margin-top:46px} .card:nth-child(3){margin-top:16px}', content({ row: 'style="align-items:flex-start"' })) },
  weak_hierarchy: { cat: 'hierarchy', html: base('h1{font-size:17px;font-weight:400;color:#444} .card h3{font-size:14px;font-weight:400}', content()) },
  inconsistent_typography: { cat: 'typography', html: base(
    'h1{font-family:Georgia,serif;font-style:italic} p{font-family:Courier New,monospace} .card h3{font-family:Impact,sans-serif;letter-spacing:.1em} .card:nth-child(2) h3{font-family:Comic Sans MS,cursive}', content()) },
  generic_visual: { cat: 'generic_visual', html: base('', content({ visual:
    '<div style="position:absolute;right:48px;top:46px;width:200px;height:150px;border-radius:50%;background:radial-gradient(circle at 30% 30%,#f0abfc,#818cf8 55%,#22d3ee);filter:blur(2px)"></div>' })) },
  inconsistent_spacing: { cat: 'spacing', html: base('.row{gap:4px} .card:nth-child(3){margin-left:46px} .card{padding:6px} .card:nth-child(2){padding:28px}', content()) },
}

const browser = await (async () => { try { return await chromium.launch({ channel: 'msedge', headless: true }) } catch { return await chromium.launch({ headless: true }) } })()
const manifest = {}
const page = await (await browser.newContext({ viewport: { width: 800, height: 520 } })).newPage()
for (const [name, f] of Object.entries(FIX)) {
  await page.setContent(f.html)
  await page.screenshot({ path: path.join(OUT, `${name}.png`) })
  manifest[`${name}.png`] = { category: f.cat }
}
await browser.close()
fs.writeFileSync(path.join(OUT, 'manifest.json'), JSON.stringify(manifest, null, 2))
console.log(`wrote ${Object.keys(manifest).length} fixtures to ${OUT}`)
