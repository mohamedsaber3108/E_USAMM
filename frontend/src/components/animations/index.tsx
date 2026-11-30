/**
 * Reusable animation components using Framer Motion
 */

import { AnimatePresence, HTMLMotionProps } from 'framer-motion';
import { motion } from '@/lib/motion';
import { ReactNode, forwardRef } from 'react';
import { useTranslation } from 'react-i18next';
import {
  pageTransition,
  fadeTransition,
  modalOverlay,
  modalContent,
  buttonHover,
  buttonHoverSubtle,
  cardHover,
  certificateCardHover,
  loadingSpinner,
  loadingPulse,
  successMessage,
  staggerContainer,
  staggerItem,
  staggerItemFast,
  scaleIn,
  slideUp,
  iconPop,
} from '@/lib/animations';

// ═══════════════════════════════════════════════════════════
// PAGE TRANSITION WRAPPER
// ═══════════════════════════════════════════════════════════

interface PageTransitionProps {
  children: ReactNode;
  className?: string;
}

export function PageTransition({ children, className }: PageTransitionProps) {
  return (
    <motion.div
      variants={pageTransition}
      initial="initial"
      animate="animate"
      exit="exit"
      className={className}
    >
      {children}
    </motion.div>
  );
}

export function PageFade({ children, className }: PageTransitionProps) {
  return (
    <motion.div
      variants={fadeTransition}
      initial="initial"
      animate="animate"
      exit="exit"
      className={className}
    >
      {children}
    </motion.div>
  );
}

// ═══════════════════════════════════════════════════════════
// MODAL COMPONENTS
// ═══════════════════════════════════════════════════════════

interface ModalProps {
  isOpen: boolean;
  onClose: () => void;
  children: ReactNode;
}

export function Modal({ isOpen, onClose, children }: ModalProps) {
  return (
    <AnimatePresence>
      {isOpen && (
        <motion.div
          variants={modalOverlay}
          initial="initial"
          animate="animate"
          exit="exit"
          className="fixed inset-0 bg-black/50 backdrop-blur-sm z-[70] flex items-center justify-center p-4"
          onClick={onClose}
        >
          <motion.div
            variants={modalContent}
            initial="initial"
            animate="animate"
            exit="exit"
            onClick={(e) => e.stopPropagation()}
          >
            {children}
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

// ═══════════════════════════════════════════════════════════
// ANIMATED BUTTON
// ═══════════════════════════════════════════════════════════

interface AnimatedButtonProps extends Omit<HTMLMotionProps<'button'>, 'children'> {
  children: ReactNode;
  variant?: 'default' | 'subtle';
}

export const AnimatedButton = forwardRef<HTMLButtonElement, AnimatedButtonProps>(
  ({ children, variant = 'default', className = '', ...props }, ref) => {
    const hoverVariants = variant === 'subtle' ? buttonHoverSubtle : buttonHover;
    
    return (
      <motion.button
        ref={ref}
        variants={hoverVariants}
        initial="initial"
        whileHover="hover"
        whileTap="tap"
        className={className}
        {...props}
      >
        {children}
      </motion.button>
    );
  }
);

AnimatedButton.displayName = 'AnimatedButton';

// ═══════════════════════════════════════════════════════════
// ANIMATED CARD
// ═══════════════════════════════════════════════════════════

interface AnimatedCardProps {
  children: ReactNode;
  className?: string;
  onClick?: () => void;
  isCertificate?: boolean;
}

export function AnimatedCard({ 
  children, 
  className = '', 
  onClick,
  isCertificate = false 
}: AnimatedCardProps) {
  const hoverVariants = isCertificate ? certificateCardHover : cardHover;
  
  return (
    <motion.div
      variants={hoverVariants}
      initial="initial"
      whileHover="hover"
      className={className}
      onClick={onClick}
      style={{ cursor: onClick ? 'pointer' : undefined }}
    >
      {children}
    </motion.div>
  );
}

// ═══════════════════════════════════════════════════════════
// LOADING COMPONENTS
// ═══════════════════════════════════════════════════════════

export function AnimatedSpinner({ size = 40, className = '' }: { size?: number; className?: string }) {
  const { t } = useTranslation();
  return (
    // Under reduced motion the rotation stops; the static ring and arc remain as the loading cue.
    <motion.div
      role="status"
      aria-label={t('common.loading')}
      variants={loadingSpinner}
      animate="animate"
      className={`inline-block ${className}`}
      style={{ width: size, height: size }}
    >
      <svg
        width={size}
        height={size}
        viewBox="0 0 40 40"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        <circle
          cx="20"
          cy="20"
          r="16"
          stroke="currentColor"
          strokeOpacity="0.2"
          strokeWidth="4"
        />
        <path
          d="M36 20c0-8.837-7.163-16-16-16"
          stroke="currentColor"
          strokeWidth="4"
          strokeLinecap="round"
        />
      </svg>
    </motion.div>
  );
}

export function LoadingDots({ className = '' }: { className?: string }) {
  return (
    <div className={`flex items-center gap-1 ${className}`}>
      {[0, 1, 2].map((i) => (
        <motion.div
          key={i}
          variants={loadingPulse}
          initial="initial"
          animate="animate"
          custom={i}
          className="w-2 h-2 rounded-full bg-current"
          style={{ animationDelay: `${i * 0.15}s` }}
        />
      ))}
    </div>
  );
}

// ═══════════════════════════════════════════════════════════
// SUCCESS MESSAGE
// ═══════════════════════════════════════════════════════════

interface SuccessMessageProps {
  show: boolean;
  children: ReactNode;
  className?: string;
}

export function SuccessMessage({ show, children, className = '' }: SuccessMessageProps) {
  return (
    <AnimatePresence>
      {show && (
        <motion.div
          variants={successMessage}
          initial="initial"
          animate="animate"
          exit="exit"
          className={className}
        >
          {children}
        </motion.div>
      )}
    </AnimatePresence>
  );
}

// ═══════════════════════════════════════════════════════════
// STAGGER LIST
// ═══════════════════════════════════════════════════════════

interface StaggerListProps {
  children: ReactNode;
  className?: string;
  fast?: boolean;
}

export function StaggerList({ children, className = '', fast = false }: StaggerListProps) {
  return (
    <motion.div
      variants={staggerContainer}
      initial="initial"
      animate="animate"
      className={className}
    >
      {children}
    </motion.div>
  );
}

interface StaggerItemProps {
  children: ReactNode;
  className?: string;
  fast?: boolean;
}

export function StaggerItem({ children, className = '', fast = false }: StaggerItemProps) {
  return (
    <motion.div
      variants={fast ? staggerItemFast : staggerItem}
      className={className}
    >
      {children}
    </motion.div>
  );
}

// ═══════════════════════════════════════════════════════════
// SCALE IN (for popups, tooltips)
// ═══════════════════════════════════════════════════════════

interface ScaleInProps {
  show: boolean;
  children: ReactNode;
  className?: string;
}

export function ScaleIn({ show, children, className = '' }: ScaleInProps) {
  return (
    <AnimatePresence>
      {show && (
        <motion.div
          variants={scaleIn}
          initial="initial"
          animate="animate"
          exit="exit"
          className={className}
        >
          {children}
        </motion.div>
      )}
    </AnimatePresence>
  );
}

// ═══════════════════════════════════════════════════════════
// SLIDE UP (for mobile sheets)
// ═══════════════════════════════════════════════════════════

interface SlideUpProps {
  show: boolean;
  children: ReactNode;
  className?: string;
  onClose?: () => void;
}

export function SlideUp({ show, children, className = '', onClose }: SlideUpProps) {
  return (
    <AnimatePresence>
      {show && (
        <>
          {/* Backdrop */}
          <motion.div
            variants={modalOverlay}
            initial="initial"
            animate="animate"
            exit="exit"
            className="fixed inset-0 bg-black/50 z-40"
            onClick={onClose}
          />
          {/* Sheet */}
          <motion.div
            variants={slideUp}
            initial="initial"
            animate="animate"
            exit="exit"
            className={`fixed bottom-0 left-0 right-0 z-[70] bg-background rounded-t-2xl ${className}`}
          >
            {children}
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}

// ═══════════════════════════════════════════════════════════
// ANIMATED ICON
// ═══════════════════════════════════════════════════════════

interface AnimatedIconProps {
  children: ReactNode;
  className?: string;
  delay?: number;
}

export function AnimatedIcon({ children, className = '', delay = 0 }: AnimatedIconProps) {
  return (
    <motion.div
      variants={iconPop}
      initial="initial"
      animate="animate"
      transition={{ delay }}
      className={className}
    >
      {children}
    </motion.div>
  );
}

// ═══════════════════════════════════════════════════════════
// FADE IN ON MOUNT
// ═══════════════════════════════════════════════════════════

interface FadeInProps {
  children: ReactNode;
  className?: string;
  delay?: number;
}

export function FadeIn({ children, className = '', delay = 0 }: FadeInProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25, delay }}
      className={className}
    >
      {children}
    </motion.div>
  );
}

// ═══════════════════════════════════════════════════════════
// HOVER SCALE WRAPPER
// ═══════════════════════════════════════════════════════════

interface HoverScaleProps {
  children: ReactNode;
  className?: string;
  scale?: number;
}

export function HoverScale({ children, className = '', scale = 1.02 }: HoverScaleProps) {
  return (
    <motion.div
      whileHover={{ scale }}
      whileTap={{ scale: scale - 0.02 }}
      transition={{ duration: 0.15 }}
      className={className}
    >
      {children}
    </motion.div>
  );
}

// ═══════════════════════════════════════════════════════════
// CHECKMARK ANIMATION
// ═══════════════════════════════════════════════════════════

export function AnimatedCheckmark({ 
  size = 24, 
  className = '' 
}: { 
  size?: number; 
  className?: string;
}) {
  return (
    <motion.svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      className={className}
    >
      <motion.path
        d="M5 13l4 4L19 7"
        stroke="currentColor"
        strokeWidth="3"
        strokeLinecap="round"
        strokeLinejoin="round"
        initial={{ pathLength: 0 }}
        animate={{ pathLength: 1 }}
        transition={{ duration: 0.3, ease: 'easeOut' }}
      />
    </motion.svg>
  );
}

// ═══════════════════════════════════════════════════════════
// NUMBER COUNTER ANIMATION
// ═══════════════════════════════════════════════════════════

interface CounterProps {
  value: number;
  duration?: number;
  className?: string;
}

export function AnimatedCounter({ value, duration = 0.5, className = '' }: CounterProps) {
  return (
    <motion.span
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      key={value}
      className={className}
    >
      <motion.span
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration }}
      >
        {value}
      </motion.span>
    </motion.span>
  );
}

// Export all components
export {
  motion,
  AnimatePresence,
};