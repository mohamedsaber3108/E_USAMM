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
  // Reset and reload
  (window as any).resetTour = () => {
    resetOnboardingTour();
    console.log('✅ Tour reset! Reloading page...');
    window.location.reload();
  };

  // Force start tour immediately (for debugging)
  (window as any).startTour = () => {
    const navigate = (path: string) => {
      window.location.href = path;
    };
    const lang = document.documentElement.lang === 'ar' ? 'ar' : 'en';

    console.log('🚀 Force starting onboarding tour...');
    console.log('Language:', lang);
    console.log('Current path:', window.location.pathname);
    console.log('localStorage before:', localStorage.getItem('eusam_onboarding'));

    // Clear any existing state first
    localStorage.removeItem('eusam_onboarding');

    startOnboarding(0, lang, navigate);
  };

  // Check tour status with detailed info
  (window as any).checkTour = () => {
    const storage = localStorage.getItem('eusam_onboarding');
    const completed = isOnboardingComplete();

    console.log('════════════════════════════════════════');
    console.log('📊 TOUR STATUS:');
    console.log('════════════════════════════════════════');
    console.log('Completed:', completed);
    console.log('localStorage key:', 'eusam_onboarding');
    console.log('localStorage value:', storage);
    if (storage) {
      try {
        const parsed = JSON.parse(storage);
        console.log('Parsed state:', parsed);
      } catch (e) {
        console.log('Failed to parse:', e);
      }
    }
    console.log('════════════════════════════════════════');

    return { completed, storage };
  };

  // Debug: Show tour initialization
  console.log('✅ Tour functions loaded: resetTour(), startTour(), checkTour()');
}
