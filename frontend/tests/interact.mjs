// Robust interaction helper for the browser gates. A covered (overlay / skip link) or unstable control
// must never crash a whole verification run: click with a short timeout, fall back to keyboard
// activation (a real user path), and report — never throw — when the control cannot be operated.

const firstLine = (e) => String((e && e.message) || e).split('\n')[0].slice(0, 200)

export async function interactWithFirstVisibleButton(page, clickTimeoutMs = 3000) {
  let btn = null
  for (const b of await page.$$('button, [role="button"]')) {
    try { if (await b.isVisible()) { btn = b; break } } catch { /* detached during scan */ }
  }
  if (!btn) return { interacted: false, method: 'none' }
  try {
    await btn.click({ timeout: clickTimeoutMs })
    return { interacted: true, method: 'click' }
  } catch (clickErr) {
    try {
      await btn.focus()
      const focused = await btn.evaluate((el) => el === document.activeElement)
      if (!focused) {
        return { interacted: false, method: 'failed', clickError: firstLine(clickErr),
          error: 'control could not receive keyboard focus' }
      }
      await page.keyboard.press('Enter')
      return { interacted: true, method: 'keyboard', clickError: firstLine(clickErr) }
    } catch (keyErr) {
      return { interacted: false, method: 'failed', clickError: firstLine(clickErr), error: firstLine(keyErr) }
    }
  }
}
