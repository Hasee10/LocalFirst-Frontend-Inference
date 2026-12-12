// AUTHORED BY CLAUDE (Opus 4.8). Accessible, token-driven primitives for the editorial foundation.
// Colors come from CSS variables (buildThemeVars); every interactive element uses .lf-focus for a
// visible keyboard focus ring (see index.css). No inline SVG/icons — icon affordances are text.
import type { CSSProperties, ReactNode } from 'react'
import type { MetaItem } from './types'

export function Eyebrow({ children }: { children: ReactNode }) {
  return (
    <p style={{
      margin: 0, fontFamily: 'var(--lf-text)', fontSize: 'var(--lf-step-eyebrow)',
      letterSpacing: '0.22em', textTransform: 'uppercase', fontWeight: 600,
      color: 'var(--lf-muted)',
    }}>{children}</p>
  )
}

export function CTA({ label, href }: { label: string; href: string }) {
  return (
    <a href={href} className="lf-focus" style={{
      display: 'inline-flex', alignItems: 'center', gap: '0.55rem',
      background: 'var(--lf-accent)', color: 'var(--lf-accent-ink)',
      fontFamily: 'var(--lf-text)', fontWeight: 650, fontSize: '1rem', lineHeight: 1,
      padding: '0.95rem 1.5rem', borderRadius: 2, textDecoration: 'none',
    }}>
      {label}<span aria-hidden="true">&rarr;</span>
    </a>
  )
}

export function TextLink({ label, href }: { label: string; href: string }) {
  return (
    <a href={href} className="lf-focus" style={{
      fontFamily: 'var(--lf-text)', fontWeight: 600, fontSize: '1rem',
      color: 'var(--lf-ink)', textDecoration: 'underline', textUnderlineOffset: '4px',
      textDecorationThickness: '1px',
    }}>{label}</a>
  )
}

/** Technical metadata as an editorial definition list with hairline rules — not a card. */
export function MetaPanel({ label, items, style }: { label: string; items: MetaItem[]; style?: CSSProperties }) {
  return (
    <aside style={{
      background: 'var(--lf-panel)', color: 'var(--lf-panel-ink)',
      padding: 'clamp(1.25rem, 1rem + 1.5vw, 2rem)', borderRadius: 4,
      fontFamily: 'var(--lf-text)', ...style,
    }}>
      <h2 style={{
        margin: '0 0 1rem', fontSize: 'var(--lf-step-eyebrow)', letterSpacing: '0.22em',
        textTransform: 'uppercase', fontWeight: 600, opacity: 0.8,
      }}>{label}</h2>
      <dl style={{ margin: 0, display: 'grid', gap: 0 }}>
        {items.map((it, i) => (
          <div key={i} style={{
            display: 'flex', justifyContent: 'space-between', gap: '1rem',
            padding: '0.7rem 0', alignItems: 'baseline',
            borderTop: i === 0 ? 'none' : '1px solid color-mix(in srgb, var(--lf-panel-ink) 18%, transparent)',
          }}>
            <dt style={{ fontSize: '0.85rem', opacity: 0.72 }}>{it.k}</dt>
            <dd style={{ margin: 0, fontWeight: 650, fontVariantNumeric: 'tabular-nums', textAlign: 'right' }}>{it.v}</dd>
          </div>
        ))}
      </dl>
    </aside>
  )
}
