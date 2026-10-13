/**
 * Privacy-friendly analytics tracking for E-USAM
 * Uses Plausible for privacy-respecting analytics.
 *
 * CONSENT GATING
 * --------------
 * No analytics script is injected by the app today (there is no Plausible
 * <script> in index.html, and `window.plausible` is only called if some host
 * environment injects it). As a defensive, correct-by-construction measure,
 * every call below is ALSO gated on the visitor's `analytics` cookie consent.
 *
 * The cookie-consent context lives in React and cannot be imported here
 * (this is a framework-agnostic module). Instead the provider pushes the
 * current analytics-consent flag in via `setAnalyticsConsent(...)`. Until that
 * happens the flag defaults to `false`, so analytics is OFF by default and
 * only emits events once the user has explicitly granted analytics consent.
 */

// TypeScript declaration for Plausible
declare global {
  interface Window {
    plausible?: (event: string, options?: { props?: Record<string, unknown> }) => void
  }
}

// Analytics is opt-in: OFF until the consent context grants it.
let analyticsConsentGranted = false

/**
 * Wire the visitor's current `analytics` cookie-consent decision into this
 * module. Call this from the cookie-consent provider whenever consent changes.
 */
export function setAnalyticsConsent(granted: boolean): void {
  analyticsConsentGranted = granted
}

function canTrack(): boolean {
  return analyticsConsentGranted && typeof window !== 'undefined' && !!window.plausible
}

export const analytics = {
  /**
   * Track a page view
   */
  page: (path: string) => {
    if (canTrack()) {
      window.plausible!('pageview', { props: { url: path } })
    }
  },

  /**
   * Track a custom event
   */
  event: (name: string, props?: Record<string, unknown>) => {
    if (canTrack()) {
      window.plausible!(name, { props })
    }
  },

  /**
   * Track course enrollment
   */
  courseEnrolled: (courseId: string, courseTitle: string) => {
    analytics.event('Course Enrolled', { courseId, courseTitle })
  },

  /**
   * Track card completion
   */
  cardCompleted: (cardType: string, courseId: string) => {
    analytics.event('Card Completed', { cardType, courseId })
  },

  /**
   * Track badge earned
   */
  badgeEarned: (badgeId: string, badgeName: string) => {
    analytics.event('Badge Earned', { badgeId, badgeName })
  },

  /**
   * Track assessment completion
   */
  assessmentCompleted: (result: string) => {
    analytics.event('Assessment Completed', { result })
  },

  /**
   * Track lesson started
   */
  lessonStarted: (courseId: string, lessonId: string) => {
    analytics.event('Lesson Started', { courseId, lessonId })
  },

  /**
   * Track course completed
   */
  courseCompleted: (courseId: string, totalPoints: number) => {
    analytics.event('Course Completed', { courseId, totalPoints })
  },

  /**
   * Track search performed
   */
  searchPerformed: (query: string, resultsCount: number) => {
    analytics.event('Search', { query, resultsCount })
  },
}

export default analytics