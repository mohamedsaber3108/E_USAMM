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

export interface TourStep {
  id: string;
  target?: string;
  title: string;
  title_ar?: string;
  description: string;
  description_ar?: string;
  masarExpression?: string;
  masarGesture?: string;
  action?: 'click' | 'hover' | 'type' | 'navigate';
  nextTrigger: 'auto' | 'manual' | 'action_complete';
  autoAdvanceDelay?: number;
  spotlightPadding?: number;
  tooltipPosition?: 'top' | 'bottom' | 'left' | 'right' | 'auto';
  canSkip?: boolean;
  media?: { type: 'image' | 'video' | 'gif'; url: string };
}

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
    console.log('🎯 TourEngine: Checking conditions...');
    console.log('  - isAuthenticated:', isAuthenticated);
    console.log('  - hasStarted.current:', hasStarted.current);
    console.log('  - shouldShowOnboarding():', shouldShowOnboarding());

    if (!isAuthenticated) {
      console.log('❌ Tour blocked: User not authenticated');
      return;
    }

    if (hasStarted.current) {
      console.log('❌ Tour blocked: Already started in this session');
      return;
    }

    if (shouldShowOnboarding()) {
      hasStarted.current = true;
      const lang = i18n.language === 'ar' ? 'ar' : 'en';
      console.log('✅ Starting onboarding tour in 1.5s...');
      console.log('  - Language:', lang);

      // Delay to let the page fully render
      const timer = setTimeout(() => {
        console.log('🚀 Launching onboarding tour NOW!');
        startOnboarding(0, lang, navigate);
      }, 1500);
      return () => clearTimeout(timer);
    } else {
      console.log('❌ Tour blocked: shouldShowOnboarding() returned false');
    }
  }, [isAuthenticated, navigate, i18n.language]);

  // Clean up on unmount
  useEffect(() => {
    return () => stopOnboarding();
  }, []);

  return null;
}

export default TourEngine;
