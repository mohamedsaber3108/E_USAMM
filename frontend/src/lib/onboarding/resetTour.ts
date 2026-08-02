/**
 * Tour Reset Utility
 *
 * Allows users to restart the onboarding tour
 */

const STORAGE_KEY = 'eusam_onboarding';

export function resetOnboardingTour() {
  try {
    localStorage.removeItem(STORAGE_KEY);
    console.log('✅ Onboarding tour reset! Refresh the page to see it again.');
    return true;
  } catch (error) {
    console.error('Failed to reset tour:', error);
    return false;
  }
}

export function isTourCompleted(): boolean {
  try {
    const state = localStorage.getItem(STORAGE_KEY);
    if (!state) return false;
    const parsed = JSON.parse(state);
    return parsed.completed === true || parsed.skipped === true;
  } catch {
    return false;
  }
}

// Expose to window for easy console access
if (typeof window !== 'undefined') {
  (window as any).resetTour = () => {
    resetOnboardingTour();
    alert('Tour reset! Refresh the page to see it again.');
    window.location.reload();
  };
}
