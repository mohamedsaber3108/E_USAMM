import { useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { X, ArrowRight, ArrowLeft, SkipForward } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { useTour } from '@/contexts/TourContext';
import { useTranslation } from 'react-i18next';
import { MasarCharacter } from '@/components/MasarCharacter';

interface TooltipPosition {
  top: number;
  left: number;
  placement: 'top' | 'bottom' | 'left' | 'right';
}

export default function TourTooltip() {
  const { isActive, currentStepData, currentStep, nextStep, prevStep, skipTour, progress } = useTour();
  const { i18n } = useTranslation();
  const isAr = i18n.language?.startsWith('ar');
  const [tooltipPos, setTooltipPos] = useState<TooltipPosition | null>(null);

  useEffect(() => {
    if (!isActive || !currentStepData) {
      setTooltipPos(null);
      return;
    }

    const calculatePosition = () => {
      // If no target, center the tooltip
      if (!currentStepData.target) {
        setTooltipPos({
          top: window.innerHeight / 2,
          left: window.innerWidth / 2,
          placement: 'bottom',
        });
        return;
      }

      const element = document.querySelector(currentStepData.target);
      if (!element) {
        setTooltipPos(null);
        return;
      }

      const rect = element.getBoundingClientRect();
      const tooltipWidth = 400;
      const tooltipHeight = 250; // estimated
      const gap = 16;

      let placement: 'top' | 'bottom' | 'left' | 'right' =
        currentStepData.tooltipPosition || 'auto';

      let top = 0;
      let left = 0;

      // Auto-detect best position if not specified
      if (placement === 'auto') {
        const spaceAbove = rect.top;
        const spaceBelow = window.innerHeight - rect.bottom;
        const spaceLeft = rect.left;
        const spaceRight = window.innerWidth - rect.right;

        if (spaceBelow > tooltipHeight + gap) {
          placement = 'bottom';
        } else if (spaceAbove > tooltipHeight + gap) {
          placement = 'top';
        } else if (spaceRight > tooltipWidth + gap) {
          placement = 'right';
        } else {
          placement = 'left';
        }
      }

      // Calculate position based on placement
      switch (placement) {
        case 'bottom':
          top = rect.bottom + gap + window.scrollY;
          left = rect.left + rect.width / 2 + window.scrollX;
          break;
        case 'top':
          top = rect.top - tooltipHeight - gap + window.scrollY;
          left = rect.left + rect.width / 2 + window.scrollX;
          break;
        case 'right':
          top = rect.top + rect.height / 2 + window.scrollY;
          left = rect.right + gap + window.scrollX;
          break;
        case 'left':
          top = rect.top + rect.height / 2 + window.scrollY;
          left = rect.left - tooltipWidth - gap + window.scrollX;
          break;
      }

      setTooltipPos({ top, left, placement });
    };

    calculatePosition();

    window.addEventListener('scroll', calculatePosition);
    window.addEventListener('resize', calculatePosition);

    const retryTimer = setTimeout(calculatePosition, 100);

    return () => {
      window.removeEventListener('scroll', calculatePosition);
      window.removeEventListener('resize', calculatePosition);
      clearTimeout(retryTimer);
    };
  }, [isActive, currentStepData]);

  if (!isActive || !currentStepData) return null;

  const title = isAr && currentStepData.title_ar ? currentStepData.title_ar : currentStepData.title;
  const description = isAr && currentStepData.description_ar ? currentStepData.description_ar : currentStepData.description;

  const tooltipStyle: React.CSSProperties = tooltipPos
    ? {
        position: 'absolute',
        top: tooltipPos.top,
        left: tooltipPos.left,
        transform:
          tooltipPos.placement === 'bottom' || tooltipPos.placement === 'top'
            ? 'translateX(-50%)'
            : tooltipPos.placement === 'right'
            ? 'translateY(-50%)'
            : 'translate(-100%, -50%)',
      }
    : {
        position: 'fixed',
        top: '50%',
        left: '50%',
        transform: 'translate(-50%, -50%)',
      };

  return (
    <AnimatePresence>
      <motion.div
        initial={{ opacity: 0, scale: 0.9, y: 10 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        exit={{ opacity: 0, scale: 0.9, y: 10 }}
        transition={{ duration: 0.3, ease: 'easeOut' }}
        style={tooltipStyle}
        className="z-[9999] w-full max-w-md"
      >
        <div className="bg-white dark:bg-gray-800 rounded-2xl shadow-2xl border border-gray-200 dark:border-gray-700 overflow-hidden">
          {/* Progress bar */}
          <div className="h-1 bg-gray-200 dark:bg-gray-700">
            <motion.div
              initial={{ width: 0 }}
              animate={{ width: `${progress}%` }}
              transition={{ duration: 0.3 }}
              className="h-full bg-gradient-to-r from-indigo-500 to-purple-500"
            />
          </div>

          {/* Content */}
          <div className="p-6">
            {/* Header with Masar */}
            <div className="flex items-start gap-4 mb-4">
              <div className="flex-shrink-0">
                <MasarCharacter
                  size={64}
                  expression={currentStepData.masarExpression}
                  gesture={currentStepData.masarGesture}
                />
              </div>
              <div className="flex-1">
                <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">
                  {title}
                </h3>
                <p className="text-sm text-gray-600 dark:text-gray-300 leading-relaxed">
                  {description}
                </p>
              </div>
              {/* Close button */}
              {currentStepData.canSkip !== false && (
                <button
                  onClick={skipTour}
                  className="flex-shrink-0 p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
                  aria-label="Skip tour"
                >
                  <X className="w-5 h-5 text-gray-500" />
                </button>
              )}
            </div>

            {/* Media (if present) */}
            {currentStepData.media && (
              <div className="mb-4 rounded-lg overflow-hidden">
                {currentStepData.media.type === 'image' && (
                  <img
                    src={currentStepData.media.url}
                    alt=""
                    className="w-full h-auto"
                  />
                )}
                {currentStepData.media.type === 'video' && (
                  <video
                    src={currentStepData.media.url}
                    autoPlay
                    loop
                    muted
                    className="w-full h-auto"
                  />
                )}
                {currentStepData.media.type === 'gif' && (
                  <img
                    src={currentStepData.media.url}
                    alt=""
                    className="w-full h-auto"
                  />
                )}
              </div>
            )}

            {/* Actions */}
            <div className="flex items-center justify-between gap-3 mt-6">
              <div className="flex items-center gap-2">
                {currentStep > 0 && (
                  <Button
                    onClick={prevStep}
                    variant="outline"
                    size="sm"
                    className="gap-2"
                  >
                    <ArrowLeft className="w-4 h-4" />
                    {isAr ? 'السابق' : 'Back'}
                  </Button>
                )}
              </div>

              <div className="flex items-center gap-2">
                {currentStepData.nextTrigger === 'manual' && (
                  <Button
                    onClick={nextStep}
                    size="sm"
                    className="gap-2 bg-gradient-to-r from-indigo-500 to-purple-500 hover:from-indigo-600 hover:to-purple-600"
                  >
                    {isAr ? 'التالي' : 'Next'}
                    <ArrowRight className="w-4 h-4" />
                  </Button>
                )}

                {currentStepData.canSkip !== false && (
                  <Button
                    onClick={skipTour}
                    variant="ghost"
                    size="sm"
                    className="gap-2 text-gray-500"
                  >
                    <SkipForward className="w-4 h-4" />
                    {isAr ? 'تخطي' : 'Skip'}
                  </Button>
                )}
              </div>
            </div>

            {/* Step counter */}
            <div className="text-center mt-4 text-xs text-gray-500">
              {currentStep + 1} / {progress === 100 ? currentStep + 1 : '?'}
            </div>
          </div>
        </div>

        {/* Arrow pointing to target */}
        {tooltipPos && currentStepData.target && (
          <div
            className="absolute w-0 h-0"
            style={{
              ...(tooltipPos.placement === 'bottom' && {
                bottom: '100%',
                left: '50%',
                transform: 'translateX(-50%)',
                borderLeft: '12px solid transparent',
                borderRight: '12px solid transparent',
                borderBottom: '12px solid white',
              }),
              ...(tooltipPos.placement === 'top' && {
                top: '100%',
                left: '50%',
                transform: 'translateX(-50%)',
                borderLeft: '12px solid transparent',
                borderRight: '12px solid transparent',
                borderTop: '12px solid white',
              }),
              ...(tooltipPos.placement === 'right' && {
                right: '100%',
                top: '50%',
                transform: 'translateY(-50%)',
                borderTop: '12px solid transparent',
                borderBottom: '12px solid transparent',
                borderRight: '12px solid white',
              }),
              ...(tooltipPos.placement === 'left' && {
                left: '100%',
                top: '50%',
                transform: 'translateY(-50%)',
                borderTop: '12px solid transparent',
                borderBottom: '12px solid transparent',
                borderLeft: '12px solid white',
              }),
            }}
          />
        )}
      </motion.div>
    </AnimatePresence>
  );
}
