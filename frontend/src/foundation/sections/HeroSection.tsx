// AUTHORED BY CLAUDE (Opus 4.8; V4 compositions by Opus 5.5). Page hero.
// Layouts: split-right | split-left | editorial-centered (V3) and V4 compositions:
//  - fullbleed : the 3D scene IS the hero backdrop (transparent canvas over the page surface), oversized
//                type anchored bottom-left over a legibility scrim, meta as a ruled bottom row;
//  - monumental: full-width oversized headline, then an asymmetric 5/7 row (lede+CTA | inset scene);
//  - offset    : asymmetric 7/5 split where the scene drops below the headline baseline and overlaps.
// Typography/scale/case come from the art direction (CSS vars), so the same layout reads differently
// under 'swiss' vs 'luxe' vs 'architectural'.
import { Eyebrow, CTA, TextLink, MetaPanel } from '../primitives'
import { LazyScene } from '../scenes/LazyScene'
import { Reveal } from '../motion'
import type { HeroConfig } from '../page'

function Title({ text, big = false }: { text: string; big?: boolean }) {
  return (
    <h1 className="lf-title" style={{ maxWidth: big ? '18ch' : '16ch',
      fontSize: big ? 'var(--lf-step-title)' : 'calc(var(--lf-step-title) * 0.86)' }}>{text}</h1>
  )
}

function Actions({ cfg, center = false }: { cfg: HeroConfig; center?: boolean }) {
  if (!cfg.cta && !cfg.secondary) return null
  return (
    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '1.25rem', alignItems: 'center', marginTop: '0.5rem',
      justifyContent: center ? 'center' : 'flex-start' }}>
      {cfg.cta && <CTA label={cfg.cta.label} href={cfg.cta.href} />}
      {cfg.secondary && <TextLink label={cfg.secondary.label} href={cfg.secondary.href} />}
    </div>
  )
}

function Lede({ text, width = '46ch' }: { text?: string; width?: string }) {
  if (!text) return null
  return <p className="lf-lede" style={{ maxWidth: width }}>{text}</p>
}

function MetaRow({ cfg }: { cfg: HeroConfig }) {
  if (!cfg.meta) return null
  return (
    <dl className="lf-meta-row">
      {cfg.meta.items.map((it, i) => (
        <div key={i}><dt>{it.k}</dt><dd>{it.v}</dd></div>
      ))}
    </dl>
  )
}

export function HeroSection({ config }: { config: HeroConfig }) {
  const cfg = config
  const scene = cfg.scene?.enabled ? cfg.scene : undefined

  if (cfg.layout === 'fullbleed') {
    return (
      <div className="lf-hero-fb">
        {scene && <div className="lf-hero-fb__scene"><LazyScene spec={scene} bare /></div>}
        <div className="lf-hero-fb__scrim" aria-hidden="true" />
        <div className="lf-hero-fb__content">
          <Reveal className="lf-stack">
            {cfg.eyebrow && <Eyebrow>{cfg.eyebrow}</Eyebrow>}
            <Title text={cfg.title} big />
          </Reveal>
          <Reveal index={1} className="lf-stack" style={{ maxWidth: '44ch' }}>
            <Lede text={cfg.lede} />
            <Actions cfg={cfg} />
          </Reveal>
          <Reveal index={2}><MetaRow cfg={cfg} /></Reveal>
        </div>
      </div>
    )
  }

  if (cfg.layout === 'monumental') {
    return (
      <div className="lf-hero-mon">
        <Reveal className="lf-stack">
          {cfg.eyebrow && <Eyebrow>{cfg.eyebrow}</Eyebrow>}
          <Title text={cfg.title} big />
        </Reveal>
        <div className="lf-hero-mon__row">
          <Reveal index={1} className="lf-stack">
            <Lede text={cfg.lede} width="38ch" />
            <Actions cfg={cfg} />
            <MetaRow cfg={cfg} />
          </Reveal>
          {scene && <Reveal index={2} className="lf-hero-mon__scene"><LazyScene spec={scene} /></Reveal>}
        </div>
      </div>
    )
  }

  if (cfg.layout === 'offset') {
    return (
      <div className="lf-hero-off">
        <Reveal className="lf-stack lf-hero-off__text">
          {cfg.eyebrow && <Eyebrow>{cfg.eyebrow}</Eyebrow>}
          <Title text={cfg.title} big />
          <Lede text={cfg.lede} width="40ch" />
          <Actions cfg={cfg} />
        </Reveal>
        <Reveal index={1} className="lf-hero-off__aside">
          {scene && <LazyScene spec={scene} />}
          {cfg.meta && <MetaPanel label={cfg.meta.label} items={cfg.meta.items} />}
        </Reveal>
      </div>
    )
  }

  // V3 layouts (split-right | split-left | editorial-centered)
  const centered = cfg.layout === 'editorial-centered'
  const text = (
    <Reveal className="lf-stack" style={{
      alignItems: centered ? 'center' : 'flex-start', textAlign: centered ? 'center' : 'left',
      maxWidth: centered ? '52ch' : undefined, marginInline: centered ? 'auto' : undefined,
    }}>
      {cfg.eyebrow && <Eyebrow>{cfg.eyebrow}</Eyebrow>}
      <Title text={cfg.title} />
      <Lede text={cfg.lede} />
      <Actions cfg={cfg} center={centered} />
    </Reveal>
  )
  const aside = (scene || cfg.meta) ? (
    <Reveal index={1} className="lf-stack">
      {scene && <LazyScene spec={scene} />}
      {cfg.meta && <MetaPanel label={cfg.meta.label} items={cfg.meta.items} />}
    </Reveal>
  ) : null
  if (centered) {
    return (
      <div style={{ display: 'flex', flexDirection: 'column', gap: 'clamp(2rem,1rem+3vw,3.5rem)' }}>
        {text}
        {aside && <div style={{ maxWidth: 560, width: '100%', margin: '0 auto' }}>{aside}</div>}
      </div>
    )
  }
  return (
    <div className={cfg.layout === 'split-left' ? 'lf-split lf-split--left' : 'lf-split'}>
      {cfg.layout === 'split-left' ? <>{aside}{text}</> : <>{text}{aside}</>}
    </div>
  )
}
