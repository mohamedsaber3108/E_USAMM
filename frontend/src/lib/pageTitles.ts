import { matchPath } from 'react-router-dom'

/**
 * WT-10: route -> title key for learner pages that set no title of their own.
 * Only routes whose page does not render <SEO title=...> (or set document.title) are listed,
 * so each page has one title source and Helmet is never overwritten.
 * pageTitles.test.ts fails if a listed route's page file renders <SEO> or Helmet.
 * Specific paths come before parameter paths (first match wins).
 * Admin pages are not listed on purpose (left to the admin items).
 */
export const PAGE_TITLE_ROUTES: ReadonlyArray<{ path: string; key: string }> = [
  { path: '/pricing', key: 'wt10.pricing' },
  { path: '/login', key: 'wt10.login' },
  { path: '/register', key: 'wt10.register' },
  { path: '/forgot-password', key: 'wt10.forgotPassword' },
  { path: '/onboarding', key: 'wt10.onboarding' },
  { path: '/profile', key: 'wt10.profile' },
  { path: '/profile/edit', key: 'wt10.profile' },
  { path: '/notifications', key: 'wt10.notifications' },
  { path: '/leagues', key: 'wt10.leagues' },
  { path: '/my-path', key: 'wt10.myPath' },
  { path: '/career-journey/:sequenceId', key: 'wt10.careerJourney' },
  { path: '/course/:slug/assessment', key: 'wt10.assessment' },
  { path: '/simulations', key: 'wt10.simulations' },
  { path: '/simulations/history', key: 'wt10.simulationHistory' },
  { path: '/simulations/result/:sessionId', key: 'wt10.simulationResult' },
  { path: '/simulations/stakeholders/:scenario', key: 'wt10.simulationPlay' },
  { path: '/simulations/play/:slug', key: 'wt10.simulationPlay' },
  { path: '/simulations/dynamic/:sessionId', key: 'wt10.simulationPlay' },
  { path: '/simulations/:slug/play', key: 'wt10.simulationPlay' },
  { path: '/simulations/:slug', key: 'wt10.simulationDetail' },
]

/** The title key for a pathname, or null when the route is not listed. */
export function pageTitleKey(pathname: string): string | null {
  for (const r of PAGE_TITLE_ROUTES) {
    if (matchPath({ path: r.path, end: true }, pathname)) return r.key
  }
  return null
}

/** Build variable VITE_WT_PAGE_TITLES (same pattern as WT-15). Unset or any other value: off. */
export function pageTitlesEnabled(): boolean {
  return import.meta.env.VITE_WT_PAGE_TITLES === 'true'
}
