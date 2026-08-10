/**
 * useOnboardingTour - DEPRECATED
 *
 * The actual tour is handled by TourEngine component (driver.js based)
 * which lives in App.tsx and auto-starts via shouldShowOnboarding().
 *
 * This hook is kept as a no-op to avoid import errors from Dashboard.
 */
export function useOnboardingTour() {
  // No-op — tour is handled by TourEngine component
}
