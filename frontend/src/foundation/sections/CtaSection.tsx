// AUTHORED BY CLAUDE (Opus 4.8; V4 variants by Opus 5.5). Conversion section.
//  banner     : heading + body with the action alongside (V3)
//  split      : oversized heading across 8 columns, action + body in the last 4 (asymmetric)
//  monumental : full-width display-scale statement with the action beneath, ruled top edge
import { CTA } from '../primitives'
import { Reveal } from '../motion'
import type { CtaConfig } from '../page'

export function CtaSection({ config }: { config: CtaConfig }) {
  const cfg = config
  if (cfg.variant === 'split') {
    return (
      <div className="lf-cta-split">
        <Reveal><h2 className="lf-display-h2">{cfg.title}</h2></Reveal>
        <Reveal index={1} className="lf-stack">
          {cfg.body && <p className="lf-lede">{cfg.body}</p>}
          <div><CTA label={cfg.cta.label} href={cfg.cta.href} /></div>
        </Reveal>
      </div>
    )
  }
  if (cfg.variant === 'monumental') {
    return (
      <div className="lf-cta-mon">
        <Reveal><h2 className="lf-title" style={{ maxWidth: '16ch' }}>{cfg.title}</h2></Reveal>
        <Reveal index={1} className="lf-cta-mon__row">
          {cfg.body && <p className="lf-lede" style={{ maxWidth: '44ch' }}>{cfg.body}</p>}
          <CTA label={cfg.cta.label} href={cfg.cta.href} />
        </Reveal>
      </div>
    )
  }
  const center = cfg.align === 'center'
  return (
    <Reveal style={{ display: 'flex', flexDirection: center ? 'column' : 'row', alignItems: 'center',
      justifyContent: 'space-between', gap: '1.5rem', flexWrap: 'wrap', textAlign: center ? 'center' : 'left' }}>
      <div className="lf-stack-sm" style={{ maxWidth: '40ch', marginInline: center ? 'auto' : undefined }}>
        <h2 className="lf-h2">{cfg.title}</h2>
        {cfg.body && <p className="lf-lede">{cfg.body}</p>}
      </div>
      <CTA label={cfg.cta.label} href={cfg.cta.href} />
    </Reveal>
  )
}
