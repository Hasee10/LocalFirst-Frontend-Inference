// AUTHORED BY CLAUDE (Opus 4.8). Page hero section (no internal wordmark — the Nav owns the brand).
// Config-driven: layout (split-right/left/centered), optional 3D scene, optional technical meta panel.
// Reuses the foundation primitives so colors/focus/motion follow the active theme.
import { Eyebrow, CTA, TextLink, MetaPanel } from '../primitives'
import { Scene3D } from '../Scene3D'
import { OrbitalScene } from '../OrbitalScene'
import type { HeroConfig } from '../page'

function Aside({ cfg }: { cfg: HeroConfig }) {
  if (!cfg.scene?.enabled && !cfg.meta) return null
  const s = cfg.scene
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--lf-stack)' }}>
      {s?.enabled && (s.kind === 'orbital'
        ? <OrbitalScene accent={s.color} motion={s.motion} />
        : <Scene3D geometry={s.geometry} color={s.color} wireframe={s.wireframe} motion={s.motion} />)}
      {cfg.meta && <MetaPanel label={cfg.meta.label} items={cfg.meta.items} />}
    </div>
  )
}

export function HeroSection({ config }: { config: HeroConfig }) {
  const cfg = config
  const centered = cfg.layout === 'editorial-centered'
  const text = (
    <div className="lf-rise" style={{
      display: 'flex', flexDirection: 'column', gap: 'var(--lf-stack)',
      alignItems: centered ? 'center' : 'flex-start', textAlign: centered ? 'center' : 'left',
      maxWidth: centered ? '52ch' : undefined, marginInline: centered ? 'auto' : undefined,
    }}>
      {cfg.eyebrow && <Eyebrow>{cfg.eyebrow}</Eyebrow>}
      <h1 style={{
        margin: 0, fontFamily: 'var(--lf-display)', fontSize: 'var(--lf-step-title)', lineHeight: 1.02,
        letterSpacing: '-0.02em', fontWeight: 700, color: 'var(--lf-ink)', maxWidth: '16ch',
      }}>{cfg.title}</h1>
      {cfg.lede && <p style={{
        margin: 0, fontFamily: 'var(--lf-text)', fontSize: 'var(--lf-step-lede)', lineHeight: 1.5,
        color: 'var(--lf-muted)', maxWidth: '46ch',
      }}>{cfg.lede}</p>}
      {(cfg.cta || cfg.secondary) && (
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '1.25rem', alignItems: 'center',
          marginTop: '0.5rem', justifyContent: centered ? 'center' : 'flex-start' }}>
          {cfg.cta && <CTA label={cfg.cta.label} href={cfg.cta.href} />}
          {cfg.secondary && <TextLink label={cfg.secondary.label} href={cfg.secondary.href} />}
        </div>
      )}
    </div>
  )
  const aside = <Aside cfg={cfg} />
  if (centered) {
    return (
      <div style={{ display: 'flex', flexDirection: 'column', gap: 'clamp(2rem,1rem+3vw,3.5rem)' }}>
        {text}
        {aside && <div style={{ maxWidth: 560, width: '100%', margin: '0 auto' }}>{aside}</div>}
      </div>
    )
  }
  const cls = cfg.layout === 'split-left'
    ? 'grid grid-cols-1 gap-x-12 gap-y-10 items-center md:[grid-template-columns:0.9fr_1.1fr]'
    : 'grid grid-cols-1 gap-x-12 gap-y-10 items-center md:[grid-template-columns:1.1fr_0.9fr]'
  return (
    <div className={cls}>
      {cfg.layout === 'split-left' ? <>{aside}{text}</> : <>{text}{aside}</>}
    </div>
  )
}
