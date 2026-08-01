import { useEffect } from 'react';
import { useTour } from '@/contexts/TourContext';
import { DASHBOARD_TOUR_STEPS } from '@/hooks/useTour';

export function useOnboardingTour() {
  const { startTour } = useTour();

  useEffect(() => {
    const tourCompleted = localStorage.getItem('tour_completed');
    const tourSkipped = localStorage.getItem('tour_skipped');
    const onboardingCompleted = localStorage.getItem('onboarding_completed');

    if (!tourCompleted && !tourSkipped && !onboardingCompleted) {
      const timer = setTimeout(() => {
        startTour(DASHBOARD_TOUR_STEPS);
      }, 1000);

      return () => clearTimeout(timer);
    }
  }, [startTour]);
}
