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

// Import the actual engine functions
import { resetOnboarding, startOnboarding, isOnboardingComplete } from './engine';

// Expose to window for easy console access
if (typeof window !== 'undefined') {
  (window as any).resetTour = () => {
    resetOnboardingTour();
    alert('Tour reset! Refresh the page to see it again.');
    window.location.reload();
  };

  // Force start tour immediately (for debugging)
  (window as any).startTour = () => {
    const navigate = (path: string) => {
      window.location.href = path;
    };
    const lang = document.documentElement.lang === 'ar' ? 'ar' : 'en';

    console.log('🚀 Force starting tour...');
    console.log('Language:', lang);
    console.log('Current path:', window.location.pathname);

    startOnboarding(0, lang, navigate);
  };

  // Check tour status
  (window as any).checkTour = () => {
    const completed = isOnboardingComplete();
    console.log('Tour completed?', completed);
    console.log('localStorage:', localStorage.getItem('eusam_onboarding'));
    return { completed, storage: localStorage.getItem('eusam_onboarding') };
  };
}
