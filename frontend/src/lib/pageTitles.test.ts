import { describe, it, expect } from 'vitest'
import { pageTitleKey, PAGE_TITLE_ROUTES } from './pageTitles'

const pages = import.meta.glob('../pages/*.tsx', { query: '?raw', import: 'default', eager: true }) as Record<string, string>

// Page file behind each listed route (one title source per page).
const FILES = [
  'Pricing', 'Profile', 'Leagues',
  'MyCareerPath', 'CareerJourney', 'CourseAssessment', 'Simulations', 'SimulationHistory',
  'SimulationResultPage', 'SimulationStakeholders', 'SimulationPlayer', 'DynamicSimulationPlayer',
  'SimulationPlayV2', 'SimulationDetail',
]

describe('pageTitles route map', () => {
  it('matches listed routes, specific before parameter paths', () => {
    expect(pageTitleKey('/pricing')).toBe('wt10.pricing')
    expect(pageTitleKey('/simulations/history')).toBe('wt10.simulationHistory')
    expect(pageTitleKey('/simulations/abc')).toBe('wt10.simulationDetail')
    expect(pageTitleKey('/simulations/abc/play')).toBe('wt10.simulationPlay')
  })

  it('returns null for pages that set their own SEO title and for admin', () => {
    for (const p of ['/', '/courses', '/about', '/mfa-verify', '/verify-email', '/admin', '/admin/users', '/nope']) {
      expect(pageTitleKey(p)).toBeNull()
    }
  })

  it('pages that get <SEO> from PR 489 are not in the map', () => {
    for (const p of ['/login', '/register', '/forgot-password', '/onboarding', '/notifications']) {
      expect(pageTitleKey(p), p).toBeNull()
    }
  })

  // The page file and every page file it imports from the same folder
  // (a wrapper component there can render <SEO> for the page).
  function sources(name: string, seen = new Set<string>()): string[] {
    if (seen.has(name)) return []
    seen.add(name)
    const src = pages[`../pages/${name}.tsx`]
    if (!src) return []
    const out = [`${name}\n${src}`]
    for (const m of src.matchAll(/from\s+['"](?:\.\/|@\/pages\/)(\w+)['"]/g)) out.push(...sources(m[1], seen))
    return out
  }

  it('no listed page, or page file it imports, renders <SEO>, Helmet or sets document.title', () => {
    for (const f of FILES) {
      expect(pages[`../pages/${f}.tsx`], f).toBeTruthy()
      for (const src of sources(f)) {
        expect(src, f).not.toMatch(/<SEO|Helmet|document\.title/)
      }
    }
  })

  it('has a key in both languages for every route', async () => {
    const en = (await import('@/i18n/modules/wt-10.en.json')).default.wt10 as Record<string, string>
    const ar = (await import('@/i18n/modules/wt-10.ar.json')).default.wt10 as Record<string, string>
    for (const r of PAGE_TITLE_ROUTES) {
      const k = r.titleId.replace('wt10.', '')
      expect(en[k], r.titleId).toBeTruthy()
      expect(ar[k], r.titleId).toBeTruthy()
    }
  })
})
