import { useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '@/contexts/AuthContext';
import {
  setNavigate,
  startOnboarding,
  shouldShowOnboarding,
  stopOnboarding,
} from '@/lib/onboarding/engine';

// Single source of truth lives in TourContext (type-only re-export).
export type { TourStep } from '@/contexts/TourContext';

export function TourEngine() {
  const navigate = useNavigate();
  const { i18n } = useTranslation();
  const { isAuthenticated } = useAuth();
  const hasStarted = useRef(false);

  // Register navigate function for cross-page tours
  useEffect(() => {
    setNavigate(navigate);
  }, [navigate]);

  // Auto-start onboarding for authenticated users who haven't completed it
  useEffect(() => {
    if (!isAuthenticated) {
      return;
    }

    if (hasStarted.current) {
      return;
    }

    if (shouldShowOnboarding()) {
      hasStarted.current = true;
      const lang = i18n.language === 'ar' ? 'ar' : 'en';

      // Delay to let the page fully render
      const timer = setTimeout(() => {
        startOnboarding(0, lang, navigate);
      }, 1500);
      return () => clearTimeout(timer);
    }
  }, [isAuthenticated, navigate, i18n.language]);

  // Clean up on unmount
  useEffect(() => {
    return () => stopOnboarding();
  }, []);

  return null;
}

export default TourEngine;
