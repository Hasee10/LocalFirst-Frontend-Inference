// AUTHORED BY CLAUDE (Opus 5.5). Reusable motion primitives (V4) — native CSS + IntersectionObserver,
// no animation library. Principles enforced here:
//  - content is NEVER hidden unless JS runs AND the user has not asked for reduced motion
//    (the hidden state only applies under html.lf-motion, set at runtime);
//  - transform/opacity only (compositor-friendly, no layout shift — CLS-safe);
//  - elements already in view on load reveal immediately; each element reveals once.
//  - prerendered pages (scripts/prerender.mjs): blocks in the first viewport are marked shown in a layout
//    effect BEFORE the hide rule is enabled, so readable HTML never blinks out during hydration.
import { useEffect, useLayoutEffect, useRef } from 'react'
import type { CSSProperties, ElementType, ReactNode } from 'react'

let installed = false
/** Enable reveal styling once, only when motion is allowed. */
export function installMotion() {
  if (installed || typeof window === 'undefined') return
  installed = true
  const mq = window.matchMedia('(prefers-reduced-motion: reduce)')
  if (!mq.matches) document.documentElement.classList.add('lf-motion')
  // Printing / save-as-PDF must never contain hidden content.
  window.addEventListener('beforeprint', () => {
    document.querySelectorAll('[data-reveal]').forEach((e) => e.setAttribute('data-shown', ''))
  })
}

// useLayoutEffect on the client (runs before paint), useEffect on the server (no-op, no warning).
const useIsoLayoutEffect = typeof window !== 'undefined' ? useLayoutEffect : useEffect

const observers = new WeakMap<Element, IntersectionObserver>()
function observe(el: Element) {
  if (typeof IntersectionObserver === 'undefined') { el.setAttribute('data-shown', ''); return }
  const io = new IntersectionObserver((entries) => {
    for (const e of entries) {
      if (e.isIntersecting) { e.target.setAttribute('data-shown', ''); io.unobserve(e.target) }
    }
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.01 })
  io.observe(el)
  observers.set(el, io)
}

/** Reveal-on-scroll wrapper. `index` staggers siblings (CSS --lf-i * 70ms). */
export function Reveal({ as: Tag = 'div', index = 0, children, style, className, ...rest }:
  { as?: ElementType; index?: number; children: ReactNode; style?: CSSProperties; className?: string }
  & Record<string, unknown>) {
  const ref = useRef<HTMLElement>(null)
  useIsoLayoutEffect(() => {
    const el = ref.current
    if (!el) return
    const r = el.getBoundingClientRect()
    if (r.top < window.innerHeight && r.bottom > 0) el.setAttribute('data-shown', '')   // already visible
    installMotion()
    if (!el.hasAttribute('data-shown')) observe(el)
    return () => observers.get(el)?.disconnect()
  }, [])
  return (
    <Tag ref={ref} data-reveal="" className={className}
      style={{ ...style, ['--lf-i' as string]: String(Math.min(index, 8)) }} {...rest}>
      {children}
    </Tag>
  )
}
