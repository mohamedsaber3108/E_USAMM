/**
 * Privacy-friendly analytics tracking for E-USAM
 * Uses Plausible for privacy-respecting analytics
 */

// TypeScript declaration for Plausible
declare global {
  interface Window {
    plausible?: (event: string, options?: { props?: Record<string, unknown> }) => void
  }
}

export const analytics = {
  /**
   * Track a page view
   */
  page: (path: string) => {
    if (window.plausible) {
      window.plausible('pageview', { props: { url: path } })
    }
  },

  /**
   * Track a custom event
   */
  event: (name: string, props?: Record<string, unknown>) => {
    if (window.plausible) {
      window.plausible(name, { props })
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