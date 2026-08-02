import { useEffect } from 'react';
import { useTour } from '@/contexts/TourContext';
import { DASHBOARD_TOUR_STEPS } from '@/hooks/useTour';

export function useOnboardingTour() {
  const { startTour } = useTour();

  useEffect(() => {
    console.log('[TOUR] useOnboardingTour hook called');
    const tourCompleted = localStorage.getItem('tour_completed');
    const tourSkipped = localStorage.getItem('tour_skipped');
    const onboardingCompleted = localStorage.getItem('onboarding_completed');

    console.log('[TOUR] Status:', { tourCompleted, tourSkipped, onboardingCompleted });

    if (!tourCompleted && !tourSkipped && !onboardingCompleted) {
      console.log('[TOUR] Starting tour in 1 second...');
      const timer = setTimeout(() => {
        console.log('[TOUR] Calling startTour with', DASHBOARD_TOUR_STEPS.length, 'steps');
        startTour(DASHBOARD_TOUR_STEPS);
      }, 1000);

      return () => clearTimeout(timer);
    } else {
      console.log('[TOUR] Tour already completed/skipped, not starting');
    }
  }, [startTour]);
}
