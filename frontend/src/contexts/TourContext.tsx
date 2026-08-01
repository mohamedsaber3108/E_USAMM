import { createContext, useContext, useState, useCallback, useEffect, ReactNode } from 'react';
import { MasarExpression, MasarGesture } from '@/components/MasarCharacter';
import client from '@/api/client';

export interface TourStep {
  id: string;
  target?: string;           // CSS selector to highlight (optional for full-screen steps)
  title: string;
  title_ar?: string;
  description: string;
  description_ar?: string;
  masarExpression: MasarExpression;
  masarGesture: MasarGesture;
  action?: 'click' | 'hover' | 'type' | 'navigate';
  nextTrigger: 'auto' | 'manual' | 'action_complete';
  autoAdvanceDelay?: number; // ms to auto-advance if nextTrigger is 'auto'
  spotlightPadding?: number; // px padding around target element
  tooltipPosition?: 'top' | 'bottom' | 'left' | 'right' | 'auto';
  canSkip?: boolean;
  media?: {
    type: 'image' | 'video' | 'gif';
    url: string;
  };
}

interface TourContextValue {
  isActive: boolean;
  currentStep: number;
  steps: TourStep[];
  currentStepData: TourStep | null;
  startTour: (steps: TourStep[]) => void;
  nextStep: () => void;
  prevStep: () => void;
  skipTour: () => void;
  endTour: () => void;
  goToStep: (stepIndex: number) => void;
  progress: number;
  fetchTourSteps: (tourName: string, variant?: string) => Promise<TourStep[]>;
  startTourFromDatabase: (tourName: string, variant?: string) => Promise<void>;
}

const TourContext = createContext<TourContextValue | undefined>(undefined);

interface TourProviderProps {
  children: ReactNode;
}

export function TourProvider({ children }: TourProviderProps) {
  const [isActive, setIsActive] = useState(false);
  const [currentStep, setCurrentStep] = useState(0);
  const [steps, setSteps] = useState<TourStep[]>([]);
  const [sessionId, setSessionId] = useState<string | null>(null);

  const currentStepData = steps[currentStep] || null;
  const progress = steps.length > 0 ? ((currentStep + 1) / steps.length) * 100 : 0;

  const trackAnalytics = useCallback((action: string, data?: Record<string, any>) => {
    client.post('/onboarding/analytics/', {
      session_id: sessionId,
      action,
      step_index: currentStep,
      total_steps: steps.length,
      device: window.innerWidth < 768 ? 'mobile' : 'desktop',
      ...data,
    }).catch(() => {});
  }, [sessionId, currentStep, steps.length]);

  const startTour = useCallback((tourSteps: TourStep[]) => {
    const sid = `tour_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
    setSessionId(sid);
    setSteps(tourSteps);
    setCurrentStep(0);
    setIsActive(true);

    client.post('/onboarding/analytics/', {
      session_id: sid,
      action: 'tour_started',
      total_steps: tourSteps.length,
      device: window.innerWidth < 768 ? 'mobile' : 'desktop',
    }).catch(() => {});
  }, []);

  const endTour = useCallback(() => {
    trackAnalytics('tour_completed');
    setIsActive(false);
    setCurrentStep(0);
    setSteps([]);

    localStorage.setItem('tour_completed', 'true');
    localStorage.setItem('tour_completed_at', new Date().toISOString());
  }, [trackAnalytics]);

  const nextStep = useCallback(() => {
    if (currentStep < steps.length - 1) {
      setCurrentStep(prev => prev + 1);
    } else {
      endTour();
    }
  }, [currentStep, steps.length, endTour]);

  const prevStep = useCallback(() => {
    if (currentStep > 0) {
      setCurrentStep(prev => prev - 1);
    }
  }, [currentStep]);

  const goToStep = useCallback((stepIndex: number) => {
    if (stepIndex >= 0 && stepIndex < steps.length) {
      setCurrentStep(stepIndex);
    }
  }, [steps.length]);

  const skipTour = useCallback(() => {
    trackAnalytics('tour_skipped', { skipped_at_step: currentStep + 1 });
    setIsActive(false);
    setCurrentStep(0);
    setSteps([]);

    localStorage.setItem('tour_skipped', 'true');
    localStorage.setItem('tour_skipped_at', new Date().toISOString());
  }, [currentStep, trackAnalytics]);

  // Fetch tour steps from database API
  const fetchTourSteps = useCallback(async (tourName: string, variant: string = 'control') => {
    try {
      const response = await client.get(`/onboarding/steps/by_tour/?tour_name=${tourName}&variant=${variant}`);
      const stepsData = response.data;

      // Map API data to TourStep format
      const mappedSteps = stepsData.map((step: any) => ({
        id: step.id.toString(),
        target: step.target_selector || undefined,
        title: step.title,
        title_ar: step.title_ar,
        description: step.description,
        description_ar: step.description_ar,
        masarExpression: step.masar_expression as MasarExpression,
        masarGesture: step.masar_gesture as MasarGesture,
        nextTrigger: step.next_trigger as 'auto' | 'manual' | 'action_complete',
        autoAdvanceDelay: step.auto_advance_delay,
        spotlightPadding: step.spotlight_padding,
        tooltipPosition: step.tooltip_position as 'top' | 'bottom' | 'left' | 'right' | 'auto',
        canSkip: true,
        media: step.media_url ? {
          type: step.media_type as 'image' | 'video' | 'gif',
          url: step.media_url,
        } : undefined,
      }));

      return mappedSteps;
    } catch (error) {
      console.error('Failed to fetch tour steps:', error);
      return [];
    }
  }, []);

  // Start tour from database
  const startTourFromDatabase = useCallback(async (tourName: string, variant: string = 'control') => {
    const steps = await fetchTourSteps(tourName, variant);
    if (steps.length > 0) {
      startTour(steps);
    }
  }, [startTour, fetchTourSteps]);

  // Auto-advance for steps with auto trigger
  useEffect(() => {
    if (!isActive || !currentStepData) return;

    if (currentStepData.nextTrigger === 'auto') {
      const delay = currentStepData.autoAdvanceDelay || 3000;
      const timer = setTimeout(nextStep, delay);
      return () => clearTimeout(timer);
    }
  }, [isActive, currentStepData, nextStep]);

  // Keyboard navigation
  useEffect(() => {
    if (!isActive) return;

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && currentStepData?.canSkip !== false) {
        skipTour();
      } else if (e.key === 'ArrowRight' && currentStepData?.nextTrigger === 'manual') {
        nextStep();
      } else if (e.key === 'ArrowLeft') {
        prevStep();
      }
    };

    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [isActive, skipTour, nextStep, prevStep, currentStepData]);

  const value: TourContextValue = {
    isActive,
    currentStep,
    steps,
    currentStepData,
    startTour,
    nextStep,
    prevStep,
    skipTour,
    endTour,
    goToStep,
    progress,
    fetchTourSteps,
    startTourFromDatabase,
  };

  return <TourContext.Provider value={value}>{children}</TourContext.Provider>;
}

export function useTour() {
  const context = useContext(TourContext);
  if (!context) {
    throw new Error('useTour must be used within TourProvider');
  }
  return context;
}
