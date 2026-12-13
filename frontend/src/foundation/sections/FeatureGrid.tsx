// AUTHORED BY CLAUDE (Opus 4.8). Responsive feature/capability grid. Configurable columns (2|3),
// alignment, and heading block. Editorial, not an icon-tile-per-card cliché: hairline-ruled cells.
import { SectionHead } from './Section'
import type { FeatureGridConfig } from '../page'

export function FeatureGrid({ config }: { config: FeatureGridConfig }) {
  const cfg = config
  const min = cfg.columns === 2 ? 280 : 220
  return (
    <div>
      <SectionHead eyebrow={cfg.eyebrow} title={cfg.title} intro={cfg.intro} align={cfg.align} />
      <ul style={{
        listStyle: 'none', margin: 0, padding: 0, display: 'grid', gap: '1px',
        gridTemplateColumns: `repeat(auto-fit, minmax(${min}px, 1fr))`,
        background: 'color-mix(in srgb, var(--lf-ink) 12%, transparent)',
        border: '1px solid color-mix(in srgb, var(--lf-ink) 12%, transparent)', borderRadius: 4,
        overflow: 'hidden',
      }}>
        {cfg.items.map((it, i) => (
          <li key={i} style={{
            background: 'var(--lf-surface)', padding: 'clamp(1.25rem, 1rem + 1.5vw, 2rem)',
            display: 'flex', flexDirection: 'column', gap: '0.5rem',
            textAlign: cfg.align === 'center' ? 'center' : 'left',
          }}>
            <span aria-hidden="true" style={{
              fontFamily: 'var(--lf-text)', fontVariantNumeric: 'tabular-nums', fontSize: '0.8rem',
              fontWeight: 700, letterSpacing: '0.1em', color: 'var(--lf-accent-text)',
            }}>{String(i + 1).padStart(2, '0')}</span>
            <h3 style={{ margin: 0, fontFamily: 'var(--lf-display)', fontSize: '1.2rem', fontWeight: 650,
              color: 'var(--lf-ink)' }}>{it.title}</h3>
            <p style={{ margin: 0, fontFamily: 'var(--lf-text)', fontSize: '0.98rem', lineHeight: 1.5,
              color: 'var(--lf-muted)' }}>{it.body}</p>
          </li>
        ))}
      </ul>
    </div>
  )
}
