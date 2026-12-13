// AUTHORED BY CLAUDE (Opus 4.8; V4 variants by Opus 5.5). Content section renderers.
//  Editorial : column (V3) | statement (oversized statement left, narrative right — asymmetric)
//  Showcase  : alternating (V3) | cinematic (full-width visual, caption grid) | gallery (2-up/3-up)
//  Process   : list (V3, vertical/horizontal) | timeline (connected rule with nodes)
//  Metrics   : row (V3) | ruled (oversized figures between vertical rules)
//  Scene     : framed (V3) | fullbleed (scene band integrated edge to edge, caption overlay)
import { SectionHead } from './Section'
import { LazyScene } from '../scenes/LazyScene'
import { ShowcaseVisual } from './ShowcaseVisual'
import { Reveal } from '../motion'
import type { EditorialConfig, ShowcaseConfig, ProcessConfig, MetricsConfig, SceneSectionConfig,
  ShowcaseVisualKind, ShowcaseItem } from '../page'

const VISUAL_CYCLE: ShowcaseVisualKind[] = ['interface', 'architecture', 'signal', 'assembly', 'bars', 'nodes']

export function SceneSection({ config }: { config: SceneSectionConfig }) {
  const cfg = config
  if (cfg.variant === 'fullbleed') {
    return (
      <div className="lf-scene-band">
        <LazyScene spec={cfg.scene} bare />
        <div className="lf-scene-band__caption">
          {cfg.eyebrow && <p className="lf-eyebrow">{cfg.eyebrow}</p>}
          {cfg.title && <h2 className="lf-h2">{cfg.title}</h2>}
          {cfg.caption && <p className="lf-body">{cfg.caption}</p>}
        </div>
      </div>
    )
  }
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--lf-stack)', alignItems: 'center' }}>
      {(cfg.title || cfg.eyebrow) && <SectionHead eyebrow={cfg.eyebrow} title={cfg.title || ''} align="center" />}
      <Reveal style={{ width: '100%', maxWidth: 720 }}><LazyScene spec={cfg.scene} /></Reveal>
      {cfg.caption && <p className="lf-body" style={{ maxWidth: '52ch', textAlign: 'center' }}>{cfg.caption}</p>}
    </div>
  )
}

export function Editorial({ config }: { config: EditorialConfig }) {
  const cfg = config
  if (cfg.variant === 'statement') {
    return (
      <div className="lf-statement">
        <Reveal className="lf-stack">
          {cfg.kicker && <p className="lf-eyebrow">{cfg.kicker}</p>}
          <h2 className="lf-statement__title">{cfg.title}</h2>
        </Reveal>
        <Reveal index={1} className="lf-stack">
          {cfg.body.map((p, i) => <p key={i} className="lf-lede" style={{ maxWidth: '58ch' }}>{p}</p>)}
          {cfg.pullquote && <blockquote className="lf-quote">{cfg.pullquote}</blockquote>}
        </Reveal>
      </div>
    )
  }
  const center = cfg.align === 'center'
  return (
    <div style={{ display: 'grid', gap: 'clamp(1.5rem,1rem+2vw,2.5rem)', maxWidth: '72ch',
      marginInline: center ? 'auto' : undefined, textAlign: center ? 'center' : 'left' }}>
      <SectionHead eyebrow={cfg.kicker} title={cfg.title} align={cfg.align} />
      {cfg.pullquote && <Reveal as="blockquote" className="lf-quote"
        style={center ? { borderLeft: 'none', paddingLeft: 0 } : undefined}>{cfg.pullquote}</Reveal>}
      {cfg.body.map((p, i) => <Reveal as="p" key={i} index={i} className="lf-lede">{p}</Reveal>)}
    </div>
  )
}

function Visual({ it, i, wide = false }: { it: ShowcaseItem; i: number; wide?: boolean }) {
  return it.image
    ? <img src={it.image} alt={it.imageAlt || ''} loading="lazy" decoding="async" width={1200} height={750}
        style={{ width: '100%', height: 'auto', aspectRatio: wide ? '21 / 9' : '16 / 10', objectFit: 'cover',
          borderRadius: 'var(--lf-radius)', display: 'block' }} />
    : <ShowcaseVisual kind={it.visual || VISUAL_CYCLE[i % VISUAL_CYCLE.length]} seed={(it.title || '') + i} wide={wide} />
}

function ItemText({ it, i }: { it: ShowcaseItem; i: number }) {
  return (
    <div className="lf-stack-sm">
      {it.tag && <span className="lf-tag">{it.tag}</span>}
      <h3 className="lf-h3" style={{ fontSize: 'clamp(1.35rem,1rem+1.4vw,2rem)' }}>{it.title}</h3>
      <p className="lf-body" style={{ maxWidth: '46ch' }}>{it.body}</p>
    </div>
  )
}

export function Showcase({ config }: { config: ShowcaseConfig }) {
  const cfg = config
  const variant = cfg.variant || 'alternating'
  const head = (cfg.title || cfg.eyebrow) ? <SectionHead eyebrow={cfg.eyebrow} title={cfg.title || ''} /> : null

  if (variant === 'cinematic') {
    const [lead, ...rest] = cfg.items
    return (
      <div>
        {head}
        <Reveal className="lf-stack"><Visual it={lead} i={0} wide /></Reveal>
        <div className="lf-cine-grid">
          <Reveal index={1}><ItemText it={lead} i={0} /></Reveal>
          {rest.map((it, i) => <Reveal key={i} index={i + 2}><ItemText it={it} i={i + 1} /></Reveal>)}
        </div>
      </div>
    )
  }
  if (variant === 'gallery') {
    return (
      <div>
        {head}
        <div className={`lf-gallery lf-gallery--${cfg.items.length}`}>
          {cfg.items.map((it, i) => (
            <Reveal as="article" key={i} index={i} className="lf-stack">
              <Visual it={it} i={i} />
              <ItemText it={it} i={i} />
            </Reveal>
          ))}
        </div>
      </div>
    )
  }
  return (
    <div>
      {head}
      <div style={{ display: 'grid', gap: 'clamp(2rem,1rem+3vw,4rem)' }}>
        {cfg.items.map((it, i) => {
          const flip = cfg.alternate && i % 2 === 1
          return (
            <article key={i} className={flip ? 'lf-alt lf-alt--flip' : 'lf-alt'}>
              <Reveal className="lf-alt__text"><ItemText it={it} i={i} /></Reveal>
              <Reveal index={1} className="lf-alt__visual"><Visual it={it} i={i} /></Reveal>
            </article>
          )
        })}
      </div>
    </div>
  )
}

export function Process({ config }: { config: ProcessConfig }) {
  const cfg = config
  if (cfg.variant === 'timeline') {
    return (
      <div>
        <SectionHead eyebrow={cfg.eyebrow} title={cfg.title} />
        <ol className={`lf-timeline lf-timeline--${cfg.steps.length}`}>
          {cfg.steps.map((s, i) => (
            <Reveal as="li" key={i} index={i} className="lf-timeline__step">
              <span className="lf-timeline__node" aria-hidden="true" />
              <span className="lf-num" aria-hidden="true">{String(i + 1).padStart(2, '0')}</span>
              <h3 className="lf-h3">{s.title}</h3>
              <p className="lf-body">{s.body}</p>
            </Reveal>
          ))}
        </ol>
      </div>
    )
  }
  const horizontal = cfg.orientation === 'horizontal'
  return (
    <div>
      <SectionHead eyebrow={cfg.eyebrow} title={cfg.title} />
      <ol style={{ listStyle: 'none', margin: 0, padding: 0, display: 'grid', gap: '1.5rem 2.5rem',
        gridTemplateColumns: horizontal ? 'repeat(auto-fit, minmax(200px, 1fr))' : 'repeat(auto-fit, minmax(300px, 1fr))' }}>
        {cfg.steps.map((s, i) => (
          <Reveal as="li" key={i} index={i} style={{ display: 'grid', gridTemplateColumns: 'auto 1fr', gap: '1rem',
            alignItems: 'start', paddingTop: '1rem', borderTop: 'var(--lf-rule) solid var(--lf-hair)' }}>
            <span aria-hidden="true" className="lf-num" style={{ fontSize: '1.4rem', minWidth: '2ch' }}>
              {String(i + 1).padStart(2, '0')}</span>
            <div className="lf-stack-sm">
              <h3 className="lf-h3">{s.title}</h3>
              <p className="lf-body" style={{ maxWidth: '44ch' }}>{s.body}</p>
            </div>
          </Reveal>
        ))}
      </ol>
    </div>
  )
}

export function Metrics({ config }: { config: MetricsConfig }) {
  const cfg = config
  const ruled = cfg.variant === 'ruled'
  const min = cfg.columns >= 4 ? 150 : cfg.columns === 3 ? 180 : 220
  return (
    <div>
      {(cfg.title || cfg.eyebrow) && <SectionHead eyebrow={cfg.eyebrow} title={cfg.title || ''} />}
      {cfg.exampleData && <p className="lf-tag" style={{ margin: '0 0 1rem' }}>Example data</p>}
      <dl className={ruled ? 'lf-metrics lf-metrics--ruled' : 'lf-metrics'}
        style={{ gridTemplateColumns: `repeat(auto-fit, minmax(${min}px, 1fr))` }}>
        {cfg.items.map((it, i) => (
          <Reveal key={i} index={i} className="lf-metrics__item">
            <dt className="lf-body" style={{ order: 2 }}>{it.label}</dt>
            <dd className="lf-metrics__value">{it.value}</dd>
          </Reveal>
        ))}
      </dl>
    </div>
  )
}
