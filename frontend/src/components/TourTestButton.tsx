import { useTour } from '@/contexts/TourContext';
import { DASHBOARD_TOUR_STEPS } from '@/hooks/useTour';

export function TourTestButton() {
  const { startTour, isActive } = useTour();

  return (
    <button
      onClick={() => {
        console.log('🔴 TEST BUTTON: Starting tour with', DASHBOARD_TOUR_STEPS.length, 'steps');
        startTour(DASHBOARD_TOUR_STEPS);
      }}
      style={{
        position: 'fixed',
        bottom: '20px',
        right: '20px',
        zIndex: 99999,
        padding: '20px',
        background: 'red',
        color: 'white',
        border: '3px solid yellow',
        borderRadius: '10px',
        fontSize: '16px',
        fontWeight: 'bold',
        cursor: 'pointer',
        boxShadow: '0 0 20px rgba(255,0,0,0.8)',
      }}
    >
      🚀 START TOUR (TEST)
      {isActive && ' - ACTIVE'}
    </button>
  );
}
