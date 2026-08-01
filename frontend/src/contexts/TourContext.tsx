import { createContext, useContext, useState, useCallback, useEffect, ReactNode } from 'react';
import { MasarExpression, MasarGesture } from '@/components/MasarCharacter';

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
}

const TourContext = createContext<TourContextValue | undefined>(undefined);

interface TourProviderProps {
  children: ReactNode;
}

export function TourProvider({ children }: TourProviderProps) {
  const [isActive, setIsActive] = useState(false);
  const [currentStep, setCurrentStep] = useState(0);
  const [steps, setSteps] = useState<TourStep[]>([]);

  const currentStepData = steps[currentStep] || null;
  const progress = steps.length > 0 ? ((currentStep + 1) / steps.length) * 100 : 0;

  const startTour = useCallback((tourSteps: TourStep[]) => {
    setSteps(tourSteps);
    setCurrentStep(0);
    setIsActive(true);

    // Emit analytics event
    try {
      // Track tour start
      console.log('Tour started with', tourSteps.length, 'steps');
    } catch (e) {
      // Silent fail
    }
  }, []);

  const nextStep = useCallback(() => {
    if (currentStep < steps.length - 1) {
      setCurrentStep(prev => prev + 1);
    } else {
      endTour();
    }
  }, [currentStep, steps.length]);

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
    // Track skip event
    console.log('Tour skipped at step', currentStep + 1);
    setIsActive(false);
    setCurrentStep(0);
    setSteps([]);

    // Store skip preference
    localStorage.setItem('tour_skipped', 'true');
    localStorage.setItem('tour_skipped_at', new Date().toISOString());
  }, [currentStep]);

  const endTour = useCallback(() => {
    // Track completion
    console.log('Tour completed');
    setIsActive(false);
    setCurrentStep(0);
    setSteps([]);

    // Mark tour as completed
    localStorage.setItem('tour_completed', 'true');
    localStorage.setItem('tour_completed_at', new Date().toISOString());
  }, []);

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
