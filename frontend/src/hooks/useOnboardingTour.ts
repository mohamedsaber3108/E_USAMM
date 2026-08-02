import { useEffect } from 'react';
import { useTour } from '@/contexts/TourContext';
import {
  DASHBOARD_TOUR_STEPS,
  COURSE_CATALOG_TOUR_STEPS,
  LEARNING_TOUR_STEPS,
  SIMULATIONS_TOUR_STEPS,
  CAREER_PATHS_TOUR_STEPS,
  AI_COACH_TOUR_STEPS,
  BADGES_LEADERBOARD_TOUR_STEPS,
  CERTIFICATES_TOUR_STEPS,
  PROFILE_SETTINGS_TOUR_STEPS,
} from '@/hooks/useTour';

/**
 * Comprehensive Platform Tour
 * Shows new users ALL features across the entire platform
 * ~18 steps covering every major feature
 */
export function useOnboardingTour() {
  const { startTour } = useTour();

  useEffect(() => {
    const tourCompleted = localStorage.getItem('tour_completed');
    const tourSkipped = localStorage.getItem('tour_skipped');
    const onboardingCompleted = localStorage.getItem('onboarding_completed');

    if (!tourCompleted && !tourSkipped && !onboardingCompleted) {
      const timer = setTimeout(() => {
        // Combine all tour steps into one comprehensive tour
        const FULL_PLATFORM_TOUR = [
          ...DASHBOARD_TOUR_STEPS,          // 4 steps: Welcome, Progress, Streak, My Learning
          ...COURSE_CATALOG_TOUR_STEPS,     // 3 steps: Catalog, Search, Filters
          ...LEARNING_TOUR_STEPS,           // 2 steps: Continue learning, Course progress
          ...SIMULATIONS_TOUR_STEPS,        // 2 steps: Interactive simulations
          ...AI_COACH_TOUR_STEPS,           // 2 steps: AI assistance
          ...CAREER_PATHS_TOUR_STEPS,       // 2 steps: Career roadmaps
          ...BADGES_LEADERBOARD_TOUR_STEPS, // 2 steps: Gamification
          ...CERTIFICATES_TOUR_STEPS,       // 1 step: Certifications
          ...PROFILE_SETTINGS_TOUR_STEPS,   // 2 steps: Profile customization
        ];

        startTour(FULL_PLATFORM_TOUR);
      }, 1500);
      return () => clearTimeout(timer);
    }
  }, [startTour]);
}
