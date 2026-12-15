// AUTHORED BY CLAUDE (Opus 5.5). A tiny inline icon set for application navigation (decorative:
// always aria-hidden next to a visible text label). 24x24 strokes, currentColor, no icon dependency.
import type { IconName } from './spec'

const P: Record<IconName | 'menu' | 'close' | 'collapse' | 'sun' | 'moon' | 'plus' | 'download', string> = {
  grid: 'M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z',
  table: 'M4 5h16v14H4zM4 10h16M4 15h16M10 5v14',
  chart: 'M4 20V4M4 20h16M8 16v-5M12 16V8M16 16v-8',
  form: 'M6 3h9l3 3v15H6zM9 10h6M9 14h6M9 18h4',
  list: 'M8 6h12M8 12h12M8 18h12M4 6h.01M4 12h.01M4 18h.01',
  cpu: 'M7 7h10v10H7zM10 3v4M14 3v4M10 17v4M14 17v4M3 10h4M3 14h4M17 10h4M17 14h4',
  users: 'M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zM3 20c0-3.3 2.7-6 6-6s6 2.7 6 6M16 4.5a3.5 3.5 0 0 1 0 6.5M21 20c0-2.6-1.6-4.8-4-5.6',
  wallet: 'M3 7h16v12H3zM3 7l12-3v3M16 13h2',
  settings: 'M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM19 12l2-1-1-3-2.2.2-1.4-1.4L16.6 4l-3-1-1 2h-1.2l-1-2-3 1 .2 2.2L6.2 7.6 4 7.4l-1 3 2 1v1.2l-2 1 1 3 2.2-.2 1.4 1.4-.2 2.2 3 1 1-2h1.2l1 2 3-1-.2-2.2 1.4-1.4 2.2.2 1-3-2-1z',
  box: 'M12 3l8 4.5v9L12 21l-8-4.5v-9zM4 7.5l8 4.5 8-4.5M12 12v9',
  activity: 'M3 12h4l3-8 4 16 3-8h4',
  file: 'M6 3h8l4 4v14H6zM14 3v4h4',
  menu: 'M4 6h16M4 12h16M4 18h16',
  close: 'M6 6l12 12M18 6L6 18',
  collapse: 'M15 6l-6 6 6 6',
  sun: 'M12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4',
  moon: 'M20 14.5A8 8 0 0 1 9.5 4 8 8 0 1 0 20 14.5z',
  plus: 'M12 5v14M5 12h14',
  download: 'M12 4v11M7 10l5 5 5-5M5 20h14',
}

export type AnyIcon = keyof typeof P
export const ICON_NAMES = Object.keys(P) as AnyIcon[]

export function Icon({ name, size = 18 }: { name: AnyIcon; size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8}
      strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false" className="lfa-icon">
      <path d={P[name] || P.grid} />
    </svg>
  )
}
