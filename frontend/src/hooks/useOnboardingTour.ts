import { useEffect } from 'react';
import { useTour } from '@/contexts/TourContext';
import { dashboardTourSteps } from '@/components/tour/tourSteps';

export function useOnboardingTour() {
  const { startTour } = useTour();

  useEffect(() => {
    // Check if user has completed or skipped tour
    const tourCompleted = localStorage.getItem('tour_completed');
    const tourSkipped = localStorage.getItem('tour_skipped');
    const onboardingCompleted = localStorage.getItem('onboarding_completed');

    // Only show tour on first visit to dashboard
    if (!tourCompleted && !tourSkipped && !onboardingCompleted) {
      // Small delay so dashboard loads first
      const timer = setTimeout(() => {
        startTour(dashboardTourSteps);
      }, 1000);

      return () => clearTimeout(timer);
    }
  }, [startTour]);
}
