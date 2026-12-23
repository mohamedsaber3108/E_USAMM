import { matchPath } from 'react-router-dom'

/**
 * WT-10: route -> title key for learner pages that set no title of their own.
 * Only routes whose page does not render <SEO title=...> (or set document.title) are listed,
 * so each page has one title source and Helmet is never overwritten.
 * pageTitles.test.ts fails if a listed route's page file renders <SEO> or Helmet.
 * Specific paths come before parameter paths (first match wins).
 * Admin pages are not listed on purpose (left to the admin items).
 */
export const PAGE_TITLE_ROUTES: ReadonlyArray<{ path: string; titleId: string }> = [
  { path: '/pricing', titleId: 'wt10.pricing' },
  { path: '/profile', titleId: 'wt10.profile' },
  { path: '/profile/edit', titleId: 'wt10.profile' },
  { path: '/leagues', titleId: 'wt10.leagues' },
  { path: '/my-path', titleId: 'wt10.myPath' },
  { path: '/career-journey/:sequenceId', titleId: 'wt10.careerJourney' },
  { path: '/course/:slug/assessment', titleId: 'wt10.assessment' },
  { path: '/simulations', titleId: 'wt10.simulations' },
  { path: '/simulations/history', titleId: 'wt10.simulationHistory' },
  { path: '/simulations/result/:sessionId', titleId: 'wt10.simulationResult' },
  { path: '/simulations/stakeholders/:scenario', titleId: 'wt10.simulationPlay' },
  { path: '/simulations/kinds/:scenario', titleId: 'wt10.simulationPlay' },
  { path: '/simulations/play/:slug', titleId: 'wt10.simulationPlay' },
  { path: '/simulations/dynamic/:sessionId', titleId: 'wt10.simulationPlay' },
  { path: '/simulations/:slug/play', titleId: 'wt10.simulationPlay' },
  { path: '/simulations/:slug', titleId: 'wt10.simulationDetail' },
]

/** The title key for a pathname, or null when the route is not listed. */
export function pageTitleKey(pathname: string): string | null {
  for (const r of PAGE_TITLE_ROUTES) {
    if (matchPath({ path: r.path, end: true }, pathname)) return r.titleId
  }
  return null
}

/** Build variable VITE_WT_PAGE_TITLES (same pattern as WT-15). Unset or any other value: off. */
export function pageTitlesEnabled(): boolean {
  return import.meta.env.VITE_WT_PAGE_TITLES === 'true'
}
