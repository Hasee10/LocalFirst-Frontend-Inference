// AUTHORED BY CLAUDE (Opus 4.8). Accessible top navigation: brand + in-page links + optional CTA.
// Sticky, keyboard-focusable (.lf-focus), wraps cleanly on mobile (no horizontal overflow).
import type { NavSpec } from '../page'

export function Nav({ brand, nav }: { brand: string; nav: NavSpec }) {
  return (
    <nav aria-label="Primary" style={{
      position: 'sticky', top: 0, zIndex: 10,
      background: 'color-mix(in srgb, var(--lf-surface) 86%, transparent)',
      backdropFilter: 'blur(8px)',
      borderBottom: '1px solid color-mix(in srgb, var(--lf-ink) 12%, transparent)',
    }}>
      <div style={{
        maxWidth: 'var(--lf-maxw)', margin: '0 auto', paddingInline: 'var(--lf-gutter)',
        minHeight: 64, display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        gap: '1rem', flexWrap: 'wrap',
      }}>
        <a href="#top" className="lf-focus" style={{
          fontFamily: 'var(--lf-display)', fontWeight: 700, fontSize: '1.05rem', letterSpacing: '0.04em',
          color: 'var(--lf-ink)', textDecoration: 'none',
        }}>{brand}</a>
        <div style={{ display: 'flex', alignItems: 'center', gap: '1.5rem', flexWrap: 'wrap' }}>
          <ul style={{
            display: 'flex', gap: '1.25rem', listStyle: 'none', margin: 0, padding: 0, flexWrap: 'wrap',
          }}>
            {nav.links.map((l, i) => (
              <li key={i}>
                <a href={l.href} className="lf-focus lf-nav-link" style={{
                  fontFamily: 'var(--lf-text)', fontSize: '0.95rem', fontWeight: 600,
                  color: 'color-mix(in srgb, var(--lf-ink) 82%, var(--lf-surface))', textDecoration: 'none',
                }}>{l.label}</a>
              </li>
            ))}
          </ul>
          {nav.cta && (
            <a href={nav.cta.href} className="lf-focus" style={{
              background: 'var(--lf-accent)', color: 'var(--lf-accent-ink)', fontFamily: 'var(--lf-text)',
              fontWeight: 650, fontSize: '0.9rem', padding: '0.5rem 1rem', borderRadius: 2,
              textDecoration: 'none',
            }}>{nav.cta.label}</a>
          )}
        </div>
      </div>
    </nav>
  )
}
