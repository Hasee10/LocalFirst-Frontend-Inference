// AUTHORED BY CLAUDE (Opus 4.8). Editorial split / centered hero composed entirely from a validated
// HeroSpec. Asymmetric columns, fluid display type, real hierarchy, a restrained entrance (motion-
// gated), and an optional configurable WebGL centerpiece. Reusable for any brand via the spec alone.
import { Eyebrow, CTA, TextLink, MetaPanel } from './primitives'
import { Scene3D } from './Scene3D'
import type { HeroSpec } from './types'

function Wordmark({ brand }: { brand: string }) {
  return (
    <span style={{
      fontFamily: 'var(--lf-display)', fontWeight: 700, fontSize: '1.05rem',
      letterSpacing: '0.04em', color: 'var(--lf-ink)',
    }}>{brand}</span>
  )
}

function TextColumn({ spec, centered }: { spec: HeroSpec; centered: boolean }) {
  return (
    <div className="lf-rise" style={{
      display: 'flex', flexDirection: 'column', gap: 'var(--lf-stack)',
      alignItems: centered ? 'center' : 'flex-start',
      textAlign: centered ? 'center' : 'left',
      maxWidth: centered ? '48ch' : undefined, margin: centered ? '0 auto' : undefined,
    }}>
      <Eyebrow>{spec.eyebrow}</Eyebrow>
      <h1 style={{
        margin: 0, fontFamily: 'var(--lf-display)', fontSize: 'var(--lf-step-title)',
        lineHeight: 1.02, letterSpacing: '-0.02em', fontWeight: 700, color: 'var(--lf-ink)',
        maxWidth: '16ch',
      }}>{spec.title}</h1>
      <p style={{
        margin: 0, fontFamily: 'var(--lf-text)', fontSize: 'var(--lf-step-lede)', lineHeight: 1.5,
        color: 'var(--lf-muted)', maxWidth: '46ch',
      }}>{spec.lede}</p>
      <div style={{
        display: 'flex', flexWrap: 'wrap', gap: '1.25rem', alignItems: 'center',
        marginTop: '0.5rem', justifyContent: centered ? 'center' : 'flex-start',
      }}>
        <CTA label={spec.cta.label} href={spec.cta.href} />
        {spec.secondary && <TextLink label={spec.secondary.label} href={spec.secondary.href} />}
      </div>
    </div>
  )
}

function AsideColumn({ spec }: { spec: HeroSpec }) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--lf-stack)' }}>
      {spec.scene.enabled && (
        <Scene3D geometry={spec.scene.geometry} color={spec.scene.color}
          wireframe={spec.scene.wireframe} motion={spec.scene.motion} />
      )}
      <MetaPanel label={spec.meta.label} items={spec.meta.items} />
    </div>
  )
}

export function SplitHero({ spec }: { spec: HeroSpec }) {
  const centered = spec.layout === 'editorial-centered'
  const text = <TextColumn spec={spec} centered={centered} />
  const aside = <AsideColumn spec={spec} />
  return (
    <section style={{
      minHeight: '100vh', background: 'var(--lf-surface)', color: 'var(--lf-ink)',
      padding: 'var(--lf-gutter)', display: 'flex', alignItems: 'center',
    }}>
      <div style={{ width: '100%', maxWidth: 1200, margin: '0 auto',
        display: 'flex', flexDirection: 'column', gap: 'clamp(2rem, 1rem + 4vw, 4rem)' }}>
        <header style={{ display: 'flex', justifyContent: centered ? 'center' : 'flex-start' }}>
          <Wordmark brand={spec.brand} />
        </header>
        {centered ? (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'clamp(2rem, 1rem + 3vw, 3.5rem)' }}>
            {text}
            <div style={{ maxWidth: 560, width: '100%', margin: '0 auto' }}>{aside}</div>
          </div>
        ) : (
          <div className={spec.layout === 'split-left'
            ? 'grid grid-cols-1 gap-x-12 gap-y-10 items-center md:[grid-template-columns:0.9fr_1.1fr]'
            : 'grid grid-cols-1 gap-x-12 gap-y-10 items-center md:[grid-template-columns:1.1fr_0.9fr]'}>
            {spec.layout === 'split-left' ? <>{aside}{text}</> : <>{text}{aside}</>}
          </div>
        )}
      </div>
    </section>
  )
}
