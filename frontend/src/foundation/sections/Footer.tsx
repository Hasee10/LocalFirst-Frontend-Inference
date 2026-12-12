// AUTHORED BY CLAUDE (Opus 4.8). Professional footer: brand + blurb + link groups + copyright.
// Rendered on the inverted ink surface for a confident close; links are keyboard-focusable.
import type { FooterSpec } from '../page'

export function Footer({ brand, footer }: { brand: string; footer: FooterSpec }) {
  return (
    <footer style={{
      background: 'var(--lf-ink)', color: 'var(--lf-surface)',
      paddingBlock: 'clamp(2.5rem, 1.5rem + 4vw, 4rem)', paddingInline: 'var(--lf-gutter)',
    }}>
      <div style={{
        maxWidth: 'var(--lf-maxw)', margin: '0 auto',
        display: 'grid', gap: '2rem', gridTemplateColumns: 'minmax(0,1.4fr) minmax(0,2fr)',
      }} className="lf-footer-grid">
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
          <span style={{ fontFamily: 'var(--lf-display)', fontWeight: 700, fontSize: '1.1rem',
            letterSpacing: '0.04em' }}>{brand}</span>
          {footer.blurb && <p style={{ margin: 0, fontFamily: 'var(--lf-text)', maxWidth: '36ch',
            lineHeight: 1.5, color: 'color-mix(in srgb, var(--lf-surface) 75%, var(--lf-ink))' }}>{footer.blurb}</p>}
        </div>
        {footer.groups && footer.groups.length > 0 && (
          <div style={{ display: 'grid', gap: '1.5rem',
            gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))' }}>
            {footer.groups.map((g, i) => (
              <div key={i}>
                <h2 style={{ margin: '0 0 0.75rem', fontSize: 'var(--lf-step-eyebrow)',
                  letterSpacing: '0.18em', textTransform: 'uppercase', fontWeight: 600,
                  color: 'color-mix(in srgb, var(--lf-surface) 70%, var(--lf-ink))' }}>{g.title}</h2>
                <ul style={{ listStyle: 'none', margin: 0, padding: 0, display: 'grid', gap: '0.5rem' }}>
                  {g.links.map((l, j) => (
                    <li key={j}><a href={l.href} className="lf-focus" style={{
                      fontFamily: 'var(--lf-text)', fontSize: '0.95rem', color: 'var(--lf-surface)',
                      textDecoration: 'none' }}>{l.label}</a></li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        )}
      </div>
      <div style={{ maxWidth: 'var(--lf-maxw)', margin: '2rem auto 0', paddingTop: '1.5rem',
        borderTop: '1px solid color-mix(in srgb, var(--lf-surface) 18%, transparent)',
        fontFamily: 'var(--lf-text)', fontSize: '0.85rem',
        color: 'color-mix(in srgb, var(--lf-surface) 65%, var(--lf-ink))' }}>
        {footer.copyright || `© ${new Date().getFullYear()} ${brand}`}
      </div>
    </footer>
  )
}
