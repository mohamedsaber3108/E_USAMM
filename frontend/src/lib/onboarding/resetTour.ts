/**
 * Tour Reset Utility
 *
 * Allows users to restart the onboarding tour. The window.* helpers below are
 * developer console tools; their diagnostic output is gated to dev builds via
 * the shared logger (silent in production).
 */

import { logger } from '@/lib/logger';

const STORAGE_KEY = 'eusam_onboarding';

export function resetOnboardingTour() {
  try {
    localStorage.removeItem(STORAGE_KEY);
    logger.log('✅ Onboarding tour reset! Refresh the page to see it again.');
    return true;
  } catch (error) {
    logger.error('Failed to reset tour:', error);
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
    logger.log('✅ Tour reset! Reloading page...');
    window.location.reload();
  };

  // Force start tour immediately (for debugging)
  (window as any).startTour = () => {
    const navigate = (path: string) => {
      window.location.href = path;
    };
    const lang = document.documentElement.lang === 'ar' ? 'ar' : 'en';

    logger.log('🚀 Force starting onboarding tour...');
    logger.log('Language:', lang);
    logger.log('Current path:', window.location.pathname);
    logger.log('localStorage before:', localStorage.getItem('eusam_onboarding'));

    // Clear any existing state first
    localStorage.removeItem('eusam_onboarding');

    startOnboarding(0, lang, navigate);
  };

  // Check tour status with detailed info
  (window as any).checkTour = () => {
    const storage = localStorage.getItem('eusam_onboarding');
    const completed = isOnboardingComplete();

    logger.log('════════════════════════════════════════');
    logger.log('📊 TOUR STATUS:');
    logger.log('════════════════════════════════════════');
    logger.log('Completed:', completed);
    logger.log('localStorage key:', 'eusam_onboarding');
    logger.log('localStorage value:', storage);
    if (storage) {
      try {
        const parsed = JSON.parse(storage);
        logger.log('Parsed state:', parsed);
      } catch (e) {
        logger.log('Failed to parse:', e);
      }
    }
    logger.log('════════════════════════════════════════');

    return { completed, storage };
  };
}
