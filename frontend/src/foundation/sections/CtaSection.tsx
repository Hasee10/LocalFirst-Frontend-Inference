// AUTHORED BY CLAUDE (Opus 4.8). Conversion-focused CTA band. Alignment-aware; pairs well with an
// 'ink' or 'panel' section background (tokens auto-invert there).
import { CTA } from '../primitives'
import type { CtaConfig } from '../page'

export function CtaSection({ config }: { config: CtaConfig }) {
  const cfg = config
  const center = cfg.align === 'center'
  return (
    <div style={{
      display: 'flex', flexDirection: center ? 'column' : 'row',
      alignItems: 'center', justifyContent: 'space-between', gap: '1.5rem', flexWrap: 'wrap',
      textAlign: center ? 'center' : 'left',
    }}>
      <div style={{ display: 'flex', flexDirection: 'column', gap: '0.6rem', maxWidth: '40ch',
        marginInline: center ? 'auto' : undefined }}>
        <h2 style={{ margin: 0, fontFamily: 'var(--lf-display)', fontSize: 'var(--lf-step-h2)',
          lineHeight: 1.1, letterSpacing: '-0.01em', fontWeight: 700, color: 'var(--lf-ink)' }}>{cfg.title}</h2>
        {cfg.body && <p style={{ margin: 0, fontFamily: 'var(--lf-text)', fontSize: 'var(--lf-step-lede)',
          lineHeight: 1.5, color: 'var(--lf-muted)' }}>{cfg.body}</p>}
      </div>
      <CTA label={cfg.cta.label} href={cfg.cta.href} />
    </div>
  )
}
