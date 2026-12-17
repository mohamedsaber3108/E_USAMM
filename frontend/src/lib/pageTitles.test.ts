import { describe, it, expect } from 'vitest'
import { pageTitleKey, PAGE_TITLE_ROUTES } from './pageTitles'

const pages = import.meta.glob('../pages/*.tsx', { query: '?raw', import: 'default', eager: true }) as Record<string, string>

// Page file behind each listed route (one title source per page).
const FILES = [
  'Pricing', 'Login', 'Register', 'ForgotPassword', 'Onboarding', 'Profile', 'Notifications', 'Leagues',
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

  it('no listed page renders <SEO>, Helmet or sets document.title itself', () => {
    for (const f of FILES) {
      const src = pages[`../pages/${f}.tsx`]
      expect(src, f).toBeTruthy()
      expect(src, f).not.toMatch(/<SEO|Helmet|document\.title/)
    }
  })

  it('has a key in both languages for every route', async () => {
    const en = (await import('@/i18n/modules/wt-10.en.json')).default.wt10 as Record<string, string>
    const ar = (await import('@/i18n/modules/wt-10.ar.json')).default.wt10 as Record<string, string>
    for (const r of PAGE_TITLE_ROUTES) {
      const k = r.key.replace('wt10.', '')
      expect(en[k], r.key).toBeTruthy()
      expect(ar[k], r.key).toBeTruthy()
    }
  })
})
