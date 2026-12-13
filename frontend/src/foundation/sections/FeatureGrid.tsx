// AUTHORED BY CLAUDE (Opus 4.8; V4 variants by Opus 5.5). Capabilities / features.
// Variants (chosen deterministically from item count + art direction, overridable in the spec):
//  - cards : hairline-ruled cells (V3)
//  - bento : asymmetric spans — the lead capability gets a 2x2 tile with an index numeral, others vary
//  - index : editorial ruled list — large index, title left, description right (no boxes at all)
import { SectionHead } from './Section'
import { Reveal } from '../motion'
import type { FeatureGridConfig } from '../page'

const num = (i: number) => String(i + 1).padStart(2, '0')

export function FeatureGrid({ config }: { config: FeatureGridConfig }) {
  const cfg = config
  const variant = cfg.variant || 'cards'

  if (variant === 'index') {
    return (
      <div className="lf-index">
        <SectionHead eyebrow={cfg.eyebrow} title={cfg.title} intro={cfg.intro} />
        <ol className="lf-index__list">
          {cfg.items.map((it, i) => (
            <Reveal as="li" key={i} index={i} className="lf-index__row">
              <span className="lf-index__num" aria-hidden="true">{num(i)}</span>
              <h3 className="lf-h3">{it.title}</h3>
              <p className="lf-body">{it.body}</p>
            </Reveal>
          ))}
        </ol>
      </div>
    )
  }

  if (variant === 'bento') {
    return (
      <div>
        <SectionHead eyebrow={cfg.eyebrow} title={cfg.title} intro={cfg.intro} align={cfg.align} />
        <ul className={`lf-bento lf-bento--${Math.min(cfg.items.length, 6)}`}>
          {cfg.items.map((it, i) => (
            <Reveal as="li" key={i} index={i} className={i === 0 ? 'lf-bento__cell lf-bento__lead' : 'lf-bento__cell'}>
              <span className="lf-bento__num" aria-hidden="true">{num(i)}</span>
              <div className="lf-stack-sm">
                <h3 className="lf-h3" style={i === 0 ? { fontSize: 'clamp(1.5rem,1.1rem+1.6vw,2.4rem)' } : undefined}>{it.title}</h3>
                <p className="lf-body">{it.body}</p>
              </div>
            </Reveal>
          ))}
        </ul>
      </div>
    )
  }

  const min = cfg.columns === 2 ? 280 : 220
  return (
    <div>
      <SectionHead eyebrow={cfg.eyebrow} title={cfg.title} intro={cfg.intro} align={cfg.align} />
      <ul className="lf-cards" style={{ gridTemplateColumns: `repeat(auto-fit, minmax(${min}px, 1fr))` }}>
        {cfg.items.map((it, i) => (
          <Reveal as="li" key={i} index={i} className="lf-cards__cell"
            style={{ textAlign: cfg.align === 'center' ? 'center' : 'left' }}>
            <span className="lf-num" aria-hidden="true">{num(i)}</span>
            <h3 className="lf-h3">{it.title}</h3>
            <p className="lf-body">{it.body}</p>
          </Reveal>
        ))}
      </ul>
    </div>
  )
}
