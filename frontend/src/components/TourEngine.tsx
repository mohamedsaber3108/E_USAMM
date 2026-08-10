import { useEffect, useRef } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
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
  const location = useLocation();
  const { i18n } = useTranslation();
  const { isAuthenticated } = useAuth();
  const hasStarted = useRef(false);

  useEffect(() => {
    setNavigate(navigate);
  }, [navigate]);

  useEffect(() => {
    if (!isAuthenticated) return;
    if (hasStarted.current) return;

    // Only start on dashboard (after onboarding completes)
    if (location.pathname === '/dashboard' && shouldShowOnboarding()) {
      hasStarted.current = true;
      const lang = i18n.language === 'ar' ? 'ar' : 'en';
      const timer = setTimeout(() => {
        console.log('🎯 TourEngine: Starting onboarding tour');
        startOnboarding(0, lang, navigate);
      }, 1500);
      return () => clearTimeout(timer);
    }
  }, [isAuthenticated, navigate, i18n.language, location.pathname]);

  useEffect(() => {
    return () => stopOnboarding();
  }, []);

  return null;
}

export default TourEngine;
