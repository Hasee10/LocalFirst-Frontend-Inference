// Real-browser regression test for interact.mjs. Reproduces the two verifier crashes recorded in
// evidence/agent_runs/20261215_165845 (button hidden by the time it is clicked) and 20261215_171011
// (a skip link intercepts pointer events). Before the fix each one threw after Playwright's 30 s click
// timeout and aborted every remaining gate. Prints one JSON line; exit code 0 = all cases pass.
import { chromium } from '@playwright/test'
import { interactWithFirstVisibleButton } from './interact.mjs'

async function launch() {
  try { return await chromium.launch({ channel: 'msedge', headless: true }) }
  catch { return await chromium.launch({ headless: true }) }
}

const CASES = [
  { name: 'plain button', expect: 'click',
    html: '<button onclick="document.body.dataset.hit=1">Go</button>' },
  { name: 'covered by overlay (skip-link case)', expect: 'keyboard',
    html: `<button onclick="document.body.dataset.hit=1">Go</button>
           <a href="#main" style="position:fixed;inset:0;z-index:9;background:transparent">Skip</a>` },
  { name: 'hidden after scan (race case)', expect: 'failed',
    html: '<button id="b">Go</button>', hideAfterCheck: true },
  { name: 'no buttons', expect: 'none', html: '<p>Nothing to press.</p>' },
]

const browser = await launch()
const results = []
try {
  for (const c of CASES) {
    const page = await browser.newPage()
    await page.setContent(c.html)
    let r, threw = null
    const t0 = Date.now()
    try {
      if (c.hideAfterCheck) {
        // The button reports visible, then disappears before the click lands (the 165845 failure).
        const orig = page.$$.bind(page)
        page.$$ = async (sel) => (await orig(sel)).map((h) => new Proxy(h, {
          get(t, p) {
            if (p === 'isVisible') {
              return async () => { const v = await t.isVisible(); await t.evaluate((el) => { el.style.display = 'none' }); return v }
            }
            const v = t[p]
            return typeof v === 'function' ? v.bind(t) : v
          },
        }))
      }
      r = await interactWithFirstVisibleButton(page, 800)
    } catch (e) { threw = String(e && e.message || e).split('\n')[0] }
    const ms = Date.now() - t0
    const hit = await page.evaluate(() => document.body.dataset.hit === '1').catch(() => false)
    const ok = !threw && r && r.method === c.expect && ms < 10000 &&
      (c.expect === 'click' || c.expect === 'keyboard' ? hit : true)
    results.push({ case: c.name, ok, method: r && r.method, activated: hit, ms, threw })
    await page.close()
  }
} finally {
  await browser.close()
}
const pass = results.every((x) => x.ok)
console.log(JSON.stringify({ pass, results }))
process.exit(pass ? 0 : 1)
