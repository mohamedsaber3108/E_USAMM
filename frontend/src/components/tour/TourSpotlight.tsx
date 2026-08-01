import { useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useTour } from '@/contexts/TourContext';

interface SpotlightPosition {
  top: number;
  left: number;
  width: number;
  height: number;
  borderRadius: number;
}

export default function TourSpotlight() {
  const { isActive, currentStepData } = useTour();
  const [spotlightPos, setSpotlightPos] = useState<SpotlightPosition | null>(null);

  useEffect(() => {
    if (!isActive || !currentStepData?.target) {
      setSpotlightPos(null);
      return;
    }

    const updateSpotlight = () => {
      const element = document.querySelector(currentStepData.target!);
      if (!element) {
        setSpotlightPos(null);
        return;
      }

      const rect = element.getBoundingClientRect();
      const padding = currentStepData.spotlightPadding || 8;

      setSpotlightPos({
        top: rect.top - padding + window.scrollY,
        left: rect.left - padding + window.scrollX,
        width: rect.width + padding * 2,
        height: rect.height + padding * 2,
        borderRadius: 8,
      });
    };

    // Initial position
    updateSpotlight();

    // Update on scroll/resize
    window.addEventListener('scroll', updateSpotlight);
    window.addEventListener('resize', updateSpotlight);

    // Retry if element not immediately found (for dynamic content)
    const retryTimer = setTimeout(updateSpotlight, 100);

    return () => {
      window.removeEventListener('scroll', updateSpotlight);
      window.removeEventListener('resize', updateSpotlight);
      clearTimeout(retryTimer);
    };
  }, [isActive, currentStepData]);

  if (!isActive) return null;

  // Full-screen overlay for steps without target
  if (!currentStepData?.target) {
    return (
      <AnimatePresence>
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.3 }}
          className="fixed inset-0 bg-black/60 backdrop-blur-sm z-[9998]"
          style={{ pointerEvents: 'none' }}
        />
      </AnimatePresence>
    );
  }

  // Spotlight with cutout
  if (!spotlightPos) return null;

  return (
    <AnimatePresence>
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        transition={{ duration: 0.4 }}
        className="fixed inset-0 z-[9998]"
        style={{ pointerEvents: 'none' }}
      >
        {/* Overlay with SVG cutout */}
        <svg
          width="100%"
          height="100%"
          style={{
            position: 'absolute',
            top: 0,
            left: 0,
            pointerEvents: 'none',
          }}
        >
          <defs>
            <mask id="spotlight-mask">
              {/* White background (opaque) */}
              <rect x="0" y="0" width="100%" height="100%" fill="white" />
              {/* Black cutout (transparent) */}
              <motion.rect
                initial={{
                  x: spotlightPos.left,
                  y: spotlightPos.top,
                  width: spotlightPos.width,
                  height: spotlightPos.height,
                }}
                animate={{
                  x: spotlightPos.left,
                  y: spotlightPos.top,
                  width: spotlightPos.width,
                  height: spotlightPos.height,
                }}
                transition={{ duration: 0.5, ease: 'easeInOut' }}
                fill="black"
                rx={spotlightPos.borderRadius}
              />
            </mask>
          </defs>
          {/* Darkened overlay with mask */}
          <rect
            x="0"
            y="0"
            width="100%"
            height="100%"
            fill="rgba(0, 0, 0, 0.7)"
            mask="url(#spotlight-mask)"
          />
        </svg>

        {/* Pulsing border around spotlight */}
        <motion.div
          initial={{
            top: spotlightPos.top,
            left: spotlightPos.left,
            width: spotlightPos.width,
            height: spotlightPos.height,
          }}
          animate={{
            top: spotlightPos.top,
            left: spotlightPos.left,
            width: spotlightPos.width,
            height: spotlightPos.height,
          }}
          transition={{ duration: 0.5, ease: 'easeInOut' }}
          className="absolute pointer-events-none"
          style={{
            borderRadius: spotlightPos.borderRadius,
            boxShadow: '0 0 0 4px rgba(99, 102, 241, 0.4), 0 0 20px rgba(99, 102, 241, 0.3)',
          }}
        >
          <motion.div
            animate={{
              boxShadow: [
                '0 0 0 0 rgba(99, 102, 241, 0.4)',
                '0 0 0 8px rgba(99, 102, 241, 0)',
              ],
            }}
            transition={{
              duration: 2,
              repeat: Infinity,
              ease: 'easeOut',
            }}
            className="absolute inset-0"
            style={{ borderRadius: spotlightPos.borderRadius }}
          />
        </motion.div>
      </motion.div>
    </AnimatePresence>
  );
}
