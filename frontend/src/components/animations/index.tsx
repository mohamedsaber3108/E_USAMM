/**
 * Reusable animation components for Framer Motion
 * These components wrap content with common animation patterns
 */

import { motion, AnimatePresence } from "framer-motion";
import { ReactNode } from "react";
import {
  pageVariants,
  fadeVariants,
  modalOverlayVariants,
  modalContentVariants,
  cardHoverVariants,
  certificateCardVariants,
  buttonHoverVariants,
  subtleButtonVariants,
  staggerContainerVariants,
  staggerItemVariants,
  successMessageVariants,
  errorMessageVariants,
  loadingPulseVariants,
  shouldReduceMotion,
} from "@/lib/animations";

// ─── Page Transition Wrapper ─────────────────────────────────────────────

interface PageTransitionProps {
  children: ReactNode;
  className?: string;
}

export function PageTransition({ children, className }: PageTransitionProps) {
  if (shouldReduceMotion()) {
    return <div className={className}>{children}</div>;
  }

  return (
    <motion.div
      initial="initial"
      animate="animate"
      exit="exit"
      variants={pageVariants}
      className={className}
    >
      {children}
    </motion.div>
  );
}

// Fade transition (lighter than full page transition)
export function FadeTransition({ children, className }: PageTransitionProps) {
  if (shouldReduceMotion()) {
    return <div className={className}>{children}</div>;
  }

  return (
    <motion.div
      initial="initial"
      animate="animate"
      exit="exit"
      variants={fadeVariants}
      className={className}
    >
      {children}
    </motion.div>
  );
}

// ─── Modal Wrapper ───────────────────────────────────────────────────────

interface ModalProps {
  isOpen: boolean;
  onClose: () => void;
  children: ReactNode;
  className?: string;
}

export function AnimatedModal({
  isOpen,
  onClose,
  children,
  className,
}: ModalProps) {
  return (
    <AnimatePresence>
      {isOpen && (
        <motion.div
          className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-center justify-center p-4"
          initial="initial"
          animate="animate"
          exit="exit"
          variants={modalOverlayVariants}
          onClick={onClose}
        >
          <motion.div
            className={className}
            variants={modalContentVariants}
            onClick={(e) => e.stopPropagation()}
          >
            {children}
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

// ─── Animated Card ───────────────────────────────────────────────────────

interface AnimatedCardProps {
  children: ReactNode;
  className?: string;
  onClick?: () => void;
  as?: "div" | "article" | "li";
}

export function AnimatedCard({
  children,
  className,
  onClick,
  as = "div",
}: AnimatedCardProps) {
  const Component = motion[as];

  if (shouldReduceMotion()) {
    return (
      <Component className={className} onClick={onClick}>
        {children}
      </Component>
    );
  }

  return (
    <Component
      className={className}
      variants={cardHoverVariants}
      initial="initial"
      whileHover="hover"
      whileTap={onClick ? "tap" : undefined}
      onClick={onClick}
      style={{ cursor: onClick ? "pointer" : undefined }}
    >
      {children}
    </Component>
  );
}

// ─── Animated Certificate Card ───────────────────────────────────────────

export function AnimatedCertificateCard({
  children,
  className,
  onClick,
}: AnimatedCardProps) {
  if (shouldReduceMotion()) {
    return (
      <div className={className} onClick={onClick}>
        {children}
      </div>
    );
  }

  return (
    <motion.div
      className={className}
      variants={certificateCardVariants}
      initial="initial"
      whileHover="hover"
      whileTap={onClick ? "tap" : undefined}
      onClick={onClick}
      style={{ cursor: onClick ? "pointer" : undefined }}
    >
      {children}
    </motion.div>
  );
}

// ─── Animated Button ─────────────────────────────────────────────────────

interface AnimatedButtonProps {
  children: ReactNode;
  className?: string;
  onClick?: () => void;
  disabled?: boolean;
  type?: "button" | "submit" | "reset";
  variant?: "default" | "subtle";
}

export function AnimatedButton({
  children,
  className,
  onClick,
  disabled,
  type = "button",
  variant = "default",
}: AnimatedButtonProps) {
  const variants =
    variant === "subtle" ? subtleButtonVariants : buttonHoverVariants;

  if (shouldReduceMotion() || disabled) {
    return (
      <button
        className={className}
        onClick={onClick}
        disabled={disabled}
        type={type}
      >
        {children}
      </button>
    );
  }

  return (
    <motion.button
      className={className}
      variants={variants}
      initial="initial"
      whileHover="hover"
      whileTap="tap"
      onClick={onClick}
      disabled={disabled}
      type={type}
    >
      {children}
    </motion.button>
  );
}

// ─── Stagger List ───────────────────────────────────────────────────────

interface StaggerListProps {
  children: ReactNode;
  className?: string;
  as?: "div" | "ul" | "ol";
}

export function StaggerList({
  children,
  className,
  as = "div",
}: StaggerListProps) {
  const Component = motion[as];

  if (shouldReduceMotion()) {
    return <Component className={className}>{children}</Component>;
  }

  return (
    <Component
      className={className}
      variants={staggerContainerVariants}
      initial="initial"
      animate="animate"
    >
      {children}
    </Component>
  );
}

// Stagger item wrapper
interface StaggerItemProps {
  children: ReactNode;
  className?: string;
  as?: "div" | "li" | "article";
}

export function StaggerItem({
  children,
  className,
  as = "div",
}: StaggerItemProps) {
  const Component = motion[as];

  return (
    <Component className={className} variants={staggerItemVariants}>
      {children}
    </Component>
  );
}

// ─── Success Message ─────────────────────────────────────────────────────

interface SuccessMessageProps {
  isVisible: boolean;
  children: ReactNode;
  className?: string;
}

export function SuccessMessage({
  isVisible,
  children,
  className,
}: SuccessMessageProps) {
  return (
    <AnimatePresence>
      {isVisible && (
        <motion.div
          className={className}
          variants={successMessageVariants}
          initial="initial"
          animate="animate"
          exit="exit"
        >
          {children}
        </motion.div>
      )}
    </AnimatePresence>
  );
}

// ─── Error Message ───────────────────────────────────────────────────────

export function ErrorMessage({
  isVisible,
  children,
  className,
}: SuccessMessageProps) {
  return (
    <AnimatePresence>
      {isVisible && (
        <motion.div
          className={className}
          variants={errorMessageVariants}
          initial="initial"
          animate="animate"
          exit="exit"
        >
          {children}
        </motion.div>
      )}
    </AnimatePresence>
  );
}

// ─── Loading Pulse ───────────────────────────────────────────────────────

interface LoadingPulseProps {
  children: ReactNode;
  className?: string;
}

export function LoadingPulse({ children, className }: LoadingPulseProps) {
  if (shouldReduceMotion()) {
    return <div className={className}>{children}</div>;
  }

  return (
    <motion.div
      className={className}
      variants={loadingPulseVariants}
      initial="initial"
      animate="animate"
    >
      {children}
    </motion.div>
  );
}

// ─── Fade In On Mount ───────────────────────────────────────────────────

interface FadeInOnMountProps {
  children: ReactNode;
  className?: string;
  delay?: number;
}

export function FadeInOnMount({
  children,
  className,
  delay = 0,
}: FadeInOnMountProps) {
  if (shouldReduceMotion()) {
    return <div className={className}>{children}</div>;
  }

  return (
    <motion.div
      className={className}
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25, delay }}
    >
      {children}
    </motion.div>
  );
}

// ─── Scale In On Mount ───────────────────────────────────────────────────

export function ScaleInOnMount({
  children,
  className,
  delay = 0,
}: FadeInOnMountProps) {
  if (shouldReduceMotion()) {
    return <div className={className}>{children}</div>;
  }

  return (
    <motion.div
      className={className}
      initial={{ opacity: 0, scale: 0.9 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ type: "spring", stiffness: 400, damping: 30, delay }}
    >
      {children}
    </motion.div>
  );
}

// ─── Hover Scale ─────────────────────────────────────────────────────────

interface HoverScaleProps {
  children: ReactNode;
  className?: string;
  scale?: number;
  onClick?: () => void;
}

export function HoverScale({
  children,
  className,
  scale = 1.02,
  onClick,
}: HoverScaleProps) {
  if (shouldReduceMotion()) {
    return (
      <div className={className} onClick={onClick}>
        {children}
      </div>
    );
  }

  return (
    <motion.div
      className={className}
      whileHover={{ scale }}
      whileTap={onClick ? { scale: 0.98 } : undefined}
      onClick={onClick}
      transition={{ duration: 0.15 }}
      style={{ cursor: onClick ? "pointer" : undefined }}
    >
      {children}
    </motion.div>
  );
}

// ─── Slide In ───────────────────────────────────────────────────────────

interface SlideInProps {
  children: ReactNode;
  className?: string;
  direction?: "up" | "down" | "left" | "right";
  delay?: number;
}

export function SlideIn({
  children,
  className,
  direction = "up",
  delay = 0,
}: SlideInProps) {
  const directionOffset = {
    up: { y: 20 },
    down: { y: -20 },
    left: { x: 20 },
    right: { x: -20 },
  };

  if (shouldReduceMotion()) {
    return <div className={className}>{children}</div>;
  }

  return (
    <motion.div
      className={className}
      initial={{ opacity: 0, ...directionOffset[direction] }}
      animate={{ opacity: 1, x: 0, y: 0 }}
      transition={{ duration: 0.25, delay }}
    >
      {children}
    </motion.div>
  );
}

// ─── Presence Wrapper ───────────────────────────────────────────────────

interface PresenceWrapperProps {
  children: ReactNode;
  isVisible: boolean;
  className?: string;
}

export function PresenceWrapper({
  children,
  isVisible,
  className,
}: PresenceWrapperProps) {
  return (
    <AnimatePresence>
      {isVisible && (
        <motion.div
          className={className}
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.2 }}
        >
          {children}
        </motion.div>
      )}
    </AnimatePresence>
  );
}

// Export all components
export { AnimatePresence, motion };
