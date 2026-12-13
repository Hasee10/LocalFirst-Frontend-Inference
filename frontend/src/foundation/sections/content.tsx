// AUTHORED BY CLAUDE (Opus 4.8). Content section renderers: editorial storytelling, product showcase,
// process/architecture steps, and a metrics row. Each supports real configurable variation (alignment,
// orientation, alternation, column count) rather than a single rigid template.
import { SectionHead } from './Section'
import { Scene3D } from '../Scene3D'
import { OrbitalScene } from '../OrbitalScene'
import { ShowcaseVisual } from './ShowcaseVisual'
import type { EditorialConfig, ShowcaseConfig, ProcessConfig, MetricsConfig, SceneSectionConfig,
  ShowcaseVisualKind } from '../page'

const VISUAL_CYCLE: ShowcaseVisualKind[] = ['signal', 'bars', 'nodes']

export function SceneSection({ config }: { config: SceneSectionConfig }) {
  const cfg = config
  const s = cfg.scene
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--lf-stack)', alignItems: 'center' }}>
      {(cfg.title || cfg.eyebrow) && <SectionHead eyebrow={cfg.eyebrow} title={cfg.title || ''} align="center" />}
      <div style={{ width: '100%', maxWidth: 640 }}>
        {s.kind === 'orbital'
          ? <OrbitalScene accent={s.color} motion={s.motion} />
          : <Scene3D geometry={s.geometry} color={s.color} wireframe={s.wireframe} motion={s.motion} />}
      </div>
      {cfg.caption && <p style={{ margin: 0, maxWidth: '52ch', textAlign: 'center',
        fontFamily: 'var(--lf-text)', color: 'var(--lf-muted)', lineHeight: 1.5 }}>{cfg.caption}</p>}
    </div>
  )
}

export function Editorial({ config }: { config: EditorialConfig }) {
  const cfg = config
  const center = cfg.align === 'center'
  return (
    <div style={{
      display: 'grid', gap: 'clamp(1.5rem,1rem+2vw,2.5rem)', maxWidth: '72ch',
      marginInline: center ? 'auto' : undefined, textAlign: center ? 'center' : 'left',
    }}>
      <SectionHead eyebrow={cfg.kicker} title={cfg.title} align={cfg.align} />
      {cfg.pullquote && (
        <blockquote style={{
          margin: 0, fontFamily: 'var(--lf-display)', fontSize: 'clamp(1.4rem,1rem+2vw,2.2rem)',
          lineHeight: 1.25, fontWeight: 600, color: 'var(--lf-ink)',
          borderLeft: center ? 'none' : '3px solid var(--lf-accent)',
          paddingLeft: center ? 0 : '1.25rem',
        }}>{cfg.pullquote}</blockquote>
      )}
      {cfg.body.map((p, i) => (
        <p key={i} style={{ margin: 0, fontFamily: 'var(--lf-text)', fontSize: 'var(--lf-step-lede)',
          lineHeight: 1.6, color: 'var(--lf-muted)' }}>{p}</p>
      ))}
    </div>
  )
}

export function Showcase({ config }: { config: ShowcaseConfig }) {
  const cfg = config
  return (
    <div>
      {(cfg.title || cfg.eyebrow) && <SectionHead eyebrow={cfg.eyebrow} title={cfg.title || ''} />}
      <div style={{ display: 'grid', gap: 'clamp(1rem,0.5rem+2vw,2rem)' }}>
        {cfg.items.map((it, i) => {
          const flip = cfg.alternate && i % 2 === 1
          return (
            <article key={i} className="grid grid-cols-1 gap-x-10 gap-y-6 items-center md:grid-cols-2">
              <div style={{ order: flip ? 2 : 1, display: 'flex', flexDirection: 'column', gap: '0.6rem' }}>
                {it.tag && <span style={{ fontFamily: 'var(--lf-text)', fontSize: 'var(--lf-step-eyebrow)',
                  letterSpacing: '0.18em', textTransform: 'uppercase', fontWeight: 700,
                  color: 'var(--lf-accent-text)' }}>{it.tag}</span>}
                <h3 style={{ margin: 0, fontFamily: 'var(--lf-display)', fontSize: 'clamp(1.4rem,1rem+1.5vw,2rem)',
                  fontWeight: 650, lineHeight: 1.15, color: 'var(--lf-ink)' }}>{it.title}</h3>
                <p style={{ margin: 0, fontFamily: 'var(--lf-text)', fontSize: '1.02rem', lineHeight: 1.6,
                  color: 'var(--lf-muted)', maxWidth: '46ch' }}>{it.body}</p>
              </div>
              <div style={{ order: flip ? 1 : 2 }}>
                {it.image
                  ? <img src={it.image} alt={it.imageAlt || ''} loading="lazy"
                      style={{ width: '100%', borderRadius: 4, display: 'block' }} />
                  : <ShowcaseVisual kind={it.visual || VISUAL_CYCLE[i % 3]} seed={(it.title || '') + i} />}
              </div>
            </article>
          )
        })}
      </div>
    </div>
  )
}

export function Process({ config }: { config: ProcessConfig }) {
  const cfg = config
  const horizontal = cfg.orientation === 'horizontal'
  return (
    <div>
      <SectionHead eyebrow={cfg.eyebrow} title={cfg.title} />
      <ol style={{
        listStyle: 'none', margin: 0, padding: 0, display: 'grid',
        gap: horizontal ? '1.5rem' : '1.5rem 2.5rem',
        gridTemplateColumns: horizontal
          ? 'repeat(auto-fit, minmax(200px, 1fr))'
          : 'repeat(auto-fit, minmax(300px, 1fr))',
      }}>
        {cfg.steps.map((s, i) => (
          <li key={i} style={{
            display: 'grid', gridTemplateColumns: 'auto 1fr', gap: '1rem', alignItems: 'start',
          }}>
            <span aria-hidden="true" style={{
              fontFamily: 'var(--lf-display)', fontVariantNumeric: 'tabular-nums', fontWeight: 700,
              fontSize: '1.4rem', color: 'var(--lf-accent-text)', minWidth: '2ch',
            }}>{String(i + 1).padStart(2, '0')}</span>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.35rem' }}>
              <h3 style={{ margin: 0, fontFamily: 'var(--lf-display)', fontSize: '1.15rem', fontWeight: 650,
                color: 'var(--lf-ink)' }}>{s.title}</h3>
              <p style={{ margin: 0, fontFamily: 'var(--lf-text)', fontSize: '0.98rem', lineHeight: 1.55,
                color: 'var(--lf-muted)', maxWidth: '44ch' }}>{s.body}</p>
            </div>
          </li>
        ))}
      </ol>
    </div>
  )
}

export function Metrics({ config }: { config: MetricsConfig }) {
  const cfg = config
  const min = cfg.columns >= 4 ? 150 : cfg.columns === 3 ? 180 : 220
  return (
    <div>
      {(cfg.title || cfg.eyebrow) && <SectionHead eyebrow={cfg.eyebrow} title={cfg.title || ''} />}
      <dl style={{ margin: 0, display: 'grid', gap: '1.5rem',
        gridTemplateColumns: `repeat(auto-fit, minmax(${min}px, 1fr))` }}>
        {cfg.items.map((it, i) => (
          <div key={i} style={{ display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
            <dt style={{ order: 2, fontFamily: 'var(--lf-text)', fontSize: '0.95rem',
              color: 'var(--lf-muted)' }}>{it.label}</dt>
            <dd style={{ order: 1, margin: 0, fontFamily: 'var(--lf-display)', fontWeight: 700,
              fontVariantNumeric: 'tabular-nums', fontSize: 'clamp(2.2rem,1.5rem+3vw,3.6rem)',
              lineHeight: 1, letterSpacing: '-0.02em', color: 'var(--lf-ink)' }}>{it.value}</dd>
          </div>
        ))}
      </dl>
    </div>
  )
}
