import { useEffect, useRef, useCallback } from 'react';
import { driver, type DriveStep, type Config } from 'driver.js';
import 'driver.js/dist/driver.css';
import { useTour } from '@/contexts/TourContext';
import { useTranslation } from 'react-i18next';

export interface TourStep {
  id: string;
  target?: string;
  title: string;
  title_ar?: string;
  description: string;
  description_ar?: string;
  page?: string; // route to navigate to before showing this step
  masarExpression?: string;
  masarGesture?: string;
  action?: 'click' | 'hover' | 'type' | 'navigate';
  nextTrigger: 'auto' | 'manual' | 'action_complete';
  autoAdvanceDelay?: number;
  spotlightPadding?: number;
  tooltipPosition?: 'top' | 'bottom' | 'left' | 'right' | 'auto';
  canSkip?: boolean;
  media?: {
    type: 'image' | 'video' | 'gif';
    url: string;
  };
}

export function TourEngine() {
  const { i18n } = useTranslation();
  const { isActive, steps, currentStep, endTour, goToStep } = useTour();
  const driverRef = useRef<ReturnType<typeof driver> | null>(null);
  const isRTL = i18n.language === 'ar';

  const destroyDriver = useCallback(() => {
    if (driverRef.current) {
      driverRef.current.destroy();
      driverRef.current = null;
    }
  }, []);

  useEffect(() => {
    if (!isActive || steps.length === 0) {
      destroyDriver();
      return;
    }

    // Convert our steps to driver.js format
    const driveSteps: DriveStep[] = steps.map((step) => {
      const title = isRTL && step.title_ar ? step.title_ar : step.title;
      const description = isRTL && step.description_ar ? step.description_ar : step.description;

      const popover: DriveStep['popover'] = {
        title: `<div style="display:flex;align-items:center;gap:8px;">
          <span style="font-size:20px;">🧭</span>
          <span>${title}</span>
        </div>`,
        description: `<p style="margin:0;line-height:1.6;color:#374151;">${description}</p>`,
        side: step.tooltipPosition === 'auto' ? undefined : step.tooltipPosition,
        align: 'center',
      };

      if (step.target) {
        return { element: step.target, popover };
      }
      return { popover };
    });

    // Create driver instance
    const driverInstance = driver({
      showProgress: true,
      animate: true,
      smoothScroll: true,
      allowClose: true,
      overlayColor: 'rgba(0, 0, 0, 0.65)',
      stagePadding: 12,
      stageRadius: 12,
      popoverClass: 'eusam-tour-popover',
      progressText: isRTL ? '{{current}} من {{total}}' : '{{current}} of {{total}}',
      nextBtnText: isRTL ? 'التالي ←' : 'Next →',
      prevBtnText: isRTL ? '→ السابق' : '← Prev',
      doneBtnText: isRTL ? 'تم ✓' : 'Done ✓',
      steps: driveSteps,
      onHighlightStarted: (_el, step) => {
        const idx = driveSteps.indexOf(step);
        if (idx >= 0) goToStep(idx);
      },
      onDestroyStarted: () => {
        driverRef.current?.destroy();
        driverRef.current = null;
      },
      onDestroyed: () => {
        endTour();
      },
    } as Config);

    driverRef.current = driverInstance;

    // Small delay to ensure DOM is ready
    requestAnimationFrame(() => {
      driverInstance.drive(currentStep);
    });

    return () => {
      destroyDriver();
    };
  }, [isActive, steps, isRTL]);

  // Sync external step changes
  useEffect(() => {
    if (driverRef.current && isActive && driverRef.current.getActiveIndex() !== currentStep) {
      driverRef.current.drive(currentStep);
    }
  }, [currentStep, isActive]);

  return null;
}

export default TourEngine;
