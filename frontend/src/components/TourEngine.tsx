import { useEffect, useRef, useState, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useTranslation } from 'react-i18next';
import { X, ChevronLeft, ChevronRight, Play, Pause, SkipForward, Info } from 'lucide-react';
import { useTour } from '@/contexts/TourContext';
import { MasarCharacter, type MasarExpression, type MasarGesture } from './MasarCharacter';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';

// ─── Types ─────────────────────────────────────────────────────────────────────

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

// ─── Spotlight Overlay Component ─────────────────────────────────────────────

function SpotlightOverlay({ 
  targetSelector, 
  padding = 16,
  isActive 
}: { 
  targetSelector?: string; 
  padding?: number;
  isActive: boolean;
}) {
  const [position, setPosition] = useState<{ x: number; y: number; width: number; height: number } | null>(null);

  useEffect(() => {
    if (!targetSelector || !isActive) {
      setPosition(null);
      return;
    }

    const updatePosition = () => {
      const element = document.querySelector(targetSelector);
      if (element) {
        const rect = element.getBoundingClientRect();
        setPosition({
          x: rect.left - padding,
          y: rect.top - padding,
          width: rect.width + padding * 2,
          height: rect.height + padding * 2,
        });
      } else {
        // If element not found, show full screen spotlight
        setPosition({
          x: 0,
          y: 0,
          width: window.innerWidth,
          height: window.innerHeight,
        });
      }
    };

    updatePosition();
    window.addEventListener('resize', updatePosition);
    window.addEventListener('scroll', updatePosition, { passive: true });
    
    return () => {
      window.removeEventListener('resize', updatePosition);
      window.removeEventListener('scroll', updatePosition);
    };
  }, [targetSelector, padding, isActive]);

  if (!position || !isActive) return null;

  return (
    <div className="fixed inset-0 z-[9998] pointer-events-none overflow-hidden">
      {/* Dark overlay */}
      <div className="absolute inset-0 bg-black/60 backdrop-blur-[2px]" />
      
      {/* Spotlight cutout */}
      <div 
        className="absolute bg-white dark:bg-gray-900 rounded-xl shadow-2xl transition-all duration-500 ease-out"
        style={{
          left: position.x,
          top: position.y,
          width: position.width,
          height: position.height,
          borderRadius: 12,
        }}
      >
        {/* Inner glow for spotlight effect */}
        <div className="absolute inset-0 rounded-xl shadow-[inset_0_0_40px_rgba(20,184,166,0.3)]" />
      </div>
    </div>
  );
}

// ─── Tooltip Component ───────────────────────────────────────────────────────

function TourTooltip({ 
  step, 
  position = 'auto',
  isRTL
}: { 
  step: TourStep; 
  position?: 'top' | 'bottom' | 'left' | 'right' | 'auto';
  isRTL: boolean;
}) {
  const [actualPosition, setActualPosition] = useState<'top' | 'bottom' | 'left' | 'right'>('bottom');

  useEffect(() => {
    if (position !== 'auto') {
      setActualPosition(position);
      return;
    }

    // Auto-detect best position based on viewport
    const checkPosition = () => {
      const element = step.target ? document.querySelector(step.target) : null;
      if (!element) {
        setActualPosition('bottom');
        return;
      }

      const rect = element.getBoundingClientRect();
      const viewportHeight = window.innerHeight;
      const viewportWidth = window.innerWidth;

      if (rect.top > 300) {
        setActualPosition('bottom');
      } else if (rect.bottom < viewportHeight - 300) {
        setActualPosition('top');
      } else if (rect.left > 300) {
        setActualPosition('right');
      } else if (rect.right < viewportWidth - 300) {
        setActualPosition('left');
      } else {
        setActualPosition('bottom');
      }
    };

    checkPosition();
    window.addEventListener('resize', checkPosition);
    return () => window.removeEventListener('resize', checkPosition);
  }, [step.target, position]);

  const content = isRTL ? step.description_ar || step.description : step.description;
  const title = isRTL ? step.title_ar || step.title : step.title;

  const isMobile = window.innerWidth < 768;

  // On mobile, always anchor to bottom for better thumb reach
  const positionClasses = {
    top: isMobile ? 'bottom-4 left-1/2 -translate-x-1/2' : 'bottom-full mb-4 left-1/2 -translate-x-1/2',
    bottom: isMobile ? 'bottom-4 left-1/2 -translate-x-1/2' : 'top-full mt-4 left-1/2 -translate-x-1/2',
    left: isMobile ? 'bottom-4 left-1/2 -translate-x-1/2' : 'right-full mr-4 top-1/2 -translate-y-1/2',
    right: isMobile ? 'bottom-4 left-1/2 -translate-x-1/2' : 'left-full ml-4 top-1/2 -translate-y-1/2',
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20, scale: 0.95 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      exit={{ opacity: 0, y: 20, scale: 0.95 }}
      transition={{ type: 'spring', stiffness: 300, damping: 24 }}
      className={cn(
        "fixed z-[9999] max-w-[calc(100vw-2rem)]",
        isMobile ? "w-[calc(100vw-2rem)]" : "w-[340px]",
        positionClasses[actualPosition]
      )}
      dir={isRTL ? 'rtl' : 'ltr'}
    >
      {/* Tooltip arrow */}
      <div 
        className={cn(
          "absolute w-4 h-4 bg-white dark:bg-gray-800 rotate-45",
          actualPosition === 'top' && '-bottom-2 left-1/2 -translate-x-1/2',
          actualPosition === 'bottom' && '-top-2 left-1/2 -translate-x-1/2',
          actualPosition === 'left' && '-right-2 top-1/2 -translate-y-1/2',
          actualPosition === 'right' && '-left-2 top-1/2 -translate-y-1/2'
        )} 
      />

      <div className="bg-white dark:bg-gray-800 rounded-2xl shadow-2xl shadow-teal-900/10 border border-teal-100 dark:border-teal-900/50 overflow-hidden">
        {/* Header */}
        <div className="bg-gradient-to-r from-teal-600 to-teal-700 px-4 py-3 flex items-center gap-3">
          <MasarCharacter size={42} expression={step.masarExpression} gesture={step.masarGesture} />
          <div className="flex-1 min-w-0">
            <p className="text-white text-sm font-bold">{title}</p>
            <p className="text-teal-100 text-[10px]">{isRTL ? 'رفيقك في التعلم' : 'Your learning companion'}</p>
          </div>
        </div>

        {/* Content */}
        <div className="p-4">
          <p className="text-sm text-gray-800 dark:text-gray-200 leading-relaxed mb-4">
            {content}
          </p>

          {/* Media if available */}
          {step.media && (
            <div className="mb-4 rounded-xl overflow-hidden bg-gray-100 dark:bg-gray-900">
              {step.media.type === 'image' && (
                <img 
                  src={step.media.url} 
                  alt="Tour media" 
                  className="w-full h-32 object-cover"
                  onError={(e) => {
                    (e.target as HTMLImageElement).style.display = 'none';
                  }}
                />
              )}
            </div>
          )}

          {/* Action hint */}
          {step.action && (
            <div className="flex items-center gap-2 text-xs text-teal-600 dark:text-teal-400 bg-teal-50 dark:bg-teal-900/20 px-3 py-2 rounded-lg">
              <Info className="w-3.5 h-3.5" />
              <span>
                {isRTL 
                  ? `اضغط على العنصر للانتقال: ${step.action}`
                  : `Click the highlighted element to advance: ${step.action}`
                }
              </span>
            </div>
          )}
        </div>
      </div>
    </motion.div>
  );
}

// ─── Masar Narrator Component ────────────────────────────────────────────────

function MasarNarrator({ 
  step, 
  isRTL 
}: { 
  step: TourStep; 
  isRTL: boolean;
}) {
  const [showNarrator, setShowNarrator] = useState(true);

  useEffect(() => {
    // Show narrator for 3 seconds, then auto-hide
    const timer = setTimeout(() => {
      setShowNarrator(false);
    }, 3000);
    return () => clearTimeout(timer);
  }, [step.id]);

  if (!showNarrator) return null;

  const content = isRTL ? step.description_ar || step.description : step.description;
  const title = isRTL ? step.title_ar || step.title : step.title;

  return (
    <motion.div
      initial={{ opacity: 0, y: 20, scale: 0.95 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      exit={{ opacity: 0, y: 20, scale: 0.95 }}
      transition={{ type: 'spring', stiffness: 300, damping: 24 }}
      className="fixed bottom-6 start-6 z-[10000] w-[300px] max-w-[calc(100vw-2rem)]"
      dir={isRTL ? 'rtl' : 'ltr'}
    >
      <div className="bg-white dark:bg-gray-800 rounded-2xl shadow-2xl shadow-teal-900/10 border border-teal-100 dark:border-teal-900/50 p-4 flex items-start gap-3">
        <motion.div
          animate={{
            scale: [1, 1.05, 1],
          }}
          transition={{
            duration: 2,
            repeat: Infinity,
            ease: 'easeInOut',
          }}
        >
          <MasarCharacter size={52} expression={step.masarExpression} gesture={step.masarGesture} />
        </motion.div>
        <div className="flex-1 pt-0.5 min-w-0">
          <p className="text-sm font-semibold text-gray-800 dark:text-gray-200 leading-relaxed mb-1">
            {title}
          </p>
          <p className="text-xs text-gray-600 dark:text-gray-400 leading-relaxed">
            {content}
          </p>
        </div>
        <button 
          onClick={() => setShowNarrator(false)}
          className="text-gray-400 hover:text-gray-600 p-0.5"
        >
          <X className="w-3.5 h-3.5" />
        </button>
      </div>
    </motion.div>
  );
}

// ─── Tour Controls Component ─────────────────────────────────────────────────

function TourControls({ 
  currentStep, 
  totalSteps, 
  canSkip, 
  onNext, 
  onPrev, 
  onSkip, 
  isRTL 
}: { 
  currentStep: number; 
  totalSteps: number; 
  canSkip?: boolean; 
  onNext: () => void; 
  onPrev: () => void; 
  onSkip: () => void; 
  isRTL: boolean;
}) {
  const [isAutoPlaying, setIsAutoPlaying] = useState(false);

  return (
    <div className="fixed bottom-6 end-6 z-[10000] flex items-center gap-2">
      {/* Progress indicator */}
      <div className="flex items-center gap-2 bg-white dark:bg-gray-800 rounded-full px-4 py-2 shadow-lg border border-teal-100 dark:border-teal-900/50">
        <span className="text-xs font-semibold text-teal-700 dark:text-teal-300">
          {currentStep + 1} / {totalSteps}
        </span>
        <div className="w-24 h-1.5 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
          <div 
            className="h-full bg-gradient-to-r from-teal-500 to-teal-600 transition-all duration-300 ease-out"
            style={{ width: `${((currentStep + 1) / totalSteps) * 100}%` }}
          />
        </div>
      </div>

      {/* Navigation buttons */}
      <div className="flex items-center gap-1 bg-white dark:bg-gray-800 rounded-full px-2 py-2 shadow-lg border border-teal-100 dark:border-teal-900/50">
        <button
          onClick={onPrev}
          disabled={currentStep === 0}
          className={cn(
            "p-2 rounded-full transition-colors",
            currentStep === 0 
              ? "text-gray-300 dark:text-gray-600 cursor-not-allowed" 
              : "text-teal-600 dark:text-teal-400 hover:bg-teal-50 dark:hover:bg-teal-900/30"
          )}
          aria-label={isRTL ? 'السابق' : 'Previous'}
        >
          <ChevronRight className={cn("w-5 h-5", isRTL && "rotate-180")} />
        </button>

        <button
          onClick={onNext}
          className="p-2 rounded-full bg-teal-600 text-white hover:bg-teal-700 transition-colors shadow-md shadow-teal-600/20"
          aria-label={isRTL ? 'التالي' : 'Next'}
        >
          <ChevronLeft className={cn("w-5 h-5", isRTL && "rotate-180")} />
        </button>

        {canSkip !== false && (
          <button
            onClick={onSkip}
            className="p-2 rounded-full text-gray-500 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
            aria-label={isRTL ? 'تخطي' : 'Skip'}
          >
            <SkipForward className="w-5 h-5" />
          </button>
        )}
      </div>
    </div>
  );
}

// ─── Tour Engine Component ───────────────────────────────────────────────────

export function TourEngine() {
  const { t, i18n } = useTranslation();
  const { isActive, currentStep, steps, currentStepData, nextStep, prevStep, skipTour, endTour, goToStep } = useTour();
  const isRTL = i18n.language === 'ar';
  const dialogRef = useRef<HTMLDivElement>(null);
  const touchStartX = useRef<number>(0);
  const touchEndX = useRef<number>(0);

  // Focus trap: keep focus within the tour dialog
  useEffect(() => {
    if (!isActive || !dialogRef.current) return;
    dialogRef.current.focus();
  }, [isActive, currentStep]);

  // Touch gesture handlers for mobile swipe
  const handleTouchStart = useCallback((e: TouchEvent) => {
    touchStartX.current = e.touches[0].clientX;
  }, []);

  const handleTouchEnd = useCallback((e: TouchEvent) => {
    touchEndX.current = e.changedTouches[0].clientX;
    const swipeDistance = touchEndX.current - touchStartX.current;
    const minSwipeDistance = 50;

    if (Math.abs(swipeDistance) > minSwipeDistance) {
      if (swipeDistance > 0) {
        // Swipe right
        if (isRTL) {
          nextStep();
        } else {
          prevStep();
        }
      } else {
        // Swipe left
        if (isRTL) {
          prevStep();
        } else {
          nextStep();
        }
      }
    }
  }, [isRTL, nextStep, prevStep]);

  // Add touch event listeners
  useEffect(() => {
    if (!isActive) return;

    document.addEventListener('touchstart', handleTouchStart);
    document.addEventListener('touchend', handleTouchEnd);

    return () => {
      document.removeEventListener('touchstart', handleTouchStart);
      document.removeEventListener('touchend', handleTouchEnd);
    };
  }, [isActive, handleTouchStart, handleTouchEnd]);

  // Prevent body scroll when tour is active
  useEffect(() => {
    if (isActive) {
      document.body.style.overflow = 'hidden';
    } else {
      document.body.style.overflow = 'unset';
    }
    return () => {
      document.body.style.overflow = 'unset';
    };
  }, [isActive]);

  // Handle keyboard navigation
  useEffect(() => {
    if (!isActive) return;

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        skipTour();
      } else if (e.key === 'ArrowRight') {
        if (isRTL) {
          prevStep();
        } else {
          nextStep();
        }
      } else if (e.key === 'ArrowLeft') {
        if (isRTL) {
          nextStep();
        } else {
          prevStep();
        }
      } else if (e.key === 'Tab') {
        // Trap focus within the tour
        const focusable = dialogRef.current?.querySelectorAll<HTMLElement>(
          'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
        );
        if (!focusable || focusable.length === 0) return;
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      }
    };

    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [isActive, nextStep, prevStep, skipTour, isRTL]);

  // Auto-advance for steps with auto trigger
  useEffect(() => {
    if (!isActive || !currentStepData) return;

    if (currentStepData.nextTrigger === 'auto') {
      const delay = currentStepData.autoAdvanceDelay || 3000;
      const timer = setTimeout(nextStep, delay);
      return () => clearTimeout(timer);
    }
  }, [isActive, currentStepData, nextStep]);

  if (!isActive || !currentStepData) return null;

  const title = isRTL && currentStepData.title_ar ? currentStepData.title_ar : currentStepData.title;

  return (
    <div
      ref={dialogRef}
      role="dialog"
      aria-modal="true"
      aria-label={title}
      tabIndex={-1}
      className="contents"
    >
      {/* Live region for screen reader announcements */}
      <div aria-live="polite" aria-atomic="true" className="sr-only">
        {isRTL ? `الخطوة ${currentStep + 1} من ${steps.length}: ${title}` : `Step ${currentStep + 1} of ${steps.length}: ${title}`}
      </div>

      {/* Spotlight overlay */}
      <SpotlightOverlay
        targetSelector={currentStepData.target}
        padding={currentStepData.spotlightPadding || 16}
        isActive={isActive}
      />

      {/* Masar narrator (top-left corner) */}
      <MasarNarrator step={currentStepData} isRTL={isRTL} />

      {/* Tooltip (positioned relative to target) */}
      <TourTooltip
        step={currentStepData}
        position={currentStepData.tooltipPosition}
        isRTL={isRTL}
      />

      {/* Tour controls (bottom-right corner) */}
      <TourControls
        currentStep={currentStep}
        totalSteps={steps.length}
        canSkip={currentStepData.canSkip}
        onNext={nextStep}
        onPrev={prevStep}
        onSkip={skipTour}
        isRTL={isRTL}
      />

      {/* Full-screen overlay for click-to-advance */}
      {currentStepData.nextTrigger === 'action_complete' && (
        <div
          className="fixed inset-0 z-[9997] cursor-pointer"
          onClick={nextStep}
          role="button"
          tabIndex={0}
          aria-label={isRTL ? 'انقر للمتابعة' : 'Click to continue tour'}
          onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') nextStep(); }}
        />
      )}
    </div>
  );
}

// ─── Tour Provider Wrapper Component ─────────────────────────────────────────

export function TourProviderWrapper({ children }: { children: React.ReactNode }) {
  return (
    <>
      {children}
      <TourEngine />
    </>
  );
}

export default TourEngine;