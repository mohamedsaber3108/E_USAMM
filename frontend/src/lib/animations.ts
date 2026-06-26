/**
 * Animation utilities and variants for Framer Motion
 * All animations are designed to be subtle and fast (< 300ms)
 */

import { Variants, Transition } from "framer-motion";

// Default transition for all animations
export const defaultTransition: Transition = {
  duration: 0.25,
  ease: [0.4, 0, 0.2, 1], // ease-out-cubic
};

// Faster transition for micro-interactions
export const fastTransition: Transition = {
  duration: 0.15,
  ease: [0.4, 0, 0.2, 1],
};

// Spring transition for bouncy effects
export const springTransition: Transition = {
  type: "spring",
  stiffness: 400,
  damping: 30,
};

// ─── Page Transitions ───────────────────────────────────────────────────

export const pageVariants: Variants = {
  initial: {
    opacity: 0,
    y: 8,
  },
  animate: {
    opacity: 1,
    y: 0,
    transition: defaultTransition,
  },
  exit: {
    opacity: 0,
    y: -8,
    transition: { ...defaultTransition, duration: 0.15 },
  },
};

// Fade only (no y translation)
export const fadeVariants: Variants = {
  initial: {
    opacity: 0,
  },
  animate: {
    opacity: 1,
    transition: defaultTransition,
  },
  exit: {
    opacity: 0,
    transition: { ...defaultTransition, duration: 0.15 },
  },
};

// ─── Modal Animations ───────────────────────────────────────────────────

export const modalOverlayVariants: Variants = {
  initial: {
    opacity: 0,
  },
  animate: {
    opacity: 1,
    transition: defaultTransition,
  },
  exit: {
    opacity: 0,
    transition: { ...defaultTransition, duration: 0.2 },
  },
};

export const modalContentVariants: Variants = {
  initial: {
    opacity: 0,
    scale: 0.95,
    y: 10,
  },
  animate: {
    opacity: 1,
    scale: 1,
    y: 0,
    transition: springTransition,
  },
  exit: {
    opacity: 0,
    scale: 0.95,
    y: 10,
    transition: { ...defaultTransition, duration: 0.2 },
  },
};

// Slide up modal (for bottom sheets)
export const slideUpModalVariants: Variants = {
  initial: {
    y: "100%",
  },
  animate: {
    y: 0,
    transition: {
      type: "spring",
      stiffness: 300,
      damping: 30,
    },
  },
  exit: {
    y: "100%",
    transition: defaultTransition,
  },
};

// ─── Card Animations ───────────────────────────────────────────────────

export const cardHoverVariants: Variants = {
  initial: {
    scale: 1,
    y: 0,
  },
  hover: {
    scale: 1.02,
    y: -4,
    transition: fastTransition,
  },
  tap: {
    scale: 0.98,
    transition: fastTransition,
  },
};

// Certificate card with more prominent hover
export const certificateCardVariants: Variants = {
  initial: {
    scale: 1,
    y: 0,
    boxShadow: "0 1px 3px rgba(0, 0, 0, 0.1)",
  },
  hover: {
    scale: 1.02,
    y: -6,
    boxShadow: "0 12px 24px rgba(0, 0, 0, 0.15)",
    transition: defaultTransition,
  },
  tap: {
    scale: 0.98,
    transition: fastTransition,
  },
};

// Game card flip animation
export const gameCardVariants: Variants = {
  front: {
    rotateY: 0,
    transition: defaultTransition,
  },
  back: {
    rotateY: 180,
    transition: defaultTransition,
  },
};

// ─── Button Animations ───────────────────────────────────────────────────

export const buttonHoverVariants: Variants = {
  initial: {
    scale: 1,
  },
  hover: {
    scale: 1.02,
    transition: fastTransition,
  },
  tap: {
    scale: 0.98,
    transition: fastTransition,
  },
};

// Subtle button hover (for text/ghost buttons)
export const subtleButtonVariants: Variants = {
  initial: {
    scale: 1,
  },
  hover: {
    scale: 1.01,
    transition: fastTransition,
  },
  tap: {
    scale: 0.99,
    transition: fastTransition,
  },
};

// ─── Loading Animations ───────────────────────────────────────────────────

export const loadingSpinnerVariants: Variants = {
  animate: {
    rotate: 360,
    transition: {
      duration: 1,
      repeat: Infinity,
      ease: "linear",
    },
  },
};

export const loadingPulseVariants: Variants = {
  initial: {
    opacity: 0.4,
    scale: 0.95,
  },
  animate: {
    opacity: 1,
    scale: 1,
    transition: {
      duration: 0.6,
      repeat: Infinity,
      repeatType: "reverse",
      ease: "easeInOut",
    },
  },
};

// Skeleton shimmer effect
export const shimmerVariants: Variants = {
  initial: {
    backgroundPosition: "-200% 0",
  },
  animate: {
    backgroundPosition: "200% 0",
    transition: {
      duration: 1.5,
      repeat: Infinity,
      ease: "linear",
    },
  },
};

// ─── Success/Error Message Animations ─────────────────────────────────────

export const successMessageVariants: Variants = {
  initial: {
    opacity: 0,
    scale: 0.9,
    y: -10,
  },
  animate: {
    opacity: 1,
    scale: 1,
    y: 0,
    transition: springTransition,
  },
  exit: {
    opacity: 0,
    scale: 0.9,
    y: -10,
    transition: { ...defaultTransition, duration: 0.2 },
  },
};

export const errorMessageVariants: Variants = {
  initial: {
    opacity: 0,
    x: -10,
  },
  animate: {
    opacity: 1,
    x: 0,
    transition: springTransition,
  },
  exit: {
    opacity: 0,
    x: 10,
    transition: { ...defaultTransition, duration: 0.2 },
  },
};

// Toast notification
export const toastVariants: Variants = {
  initial: {
    opacity: 0,
    y: 50,
    scale: 0.9,
  },
  animate: {
    opacity: 1,
    y: 0,
    scale: 1,
    transition: springTransition,
  },
  exit: {
    opacity: 0,
    y: 20,
    scale: 0.9,
    transition: { ...defaultTransition, duration: 0.2 },
  },
};

// ─── List Stagger Animations ─────────────────────────────────────────────

export const staggerContainerVariants: Variants = {
  initial: {},
  animate: {
    transition: {
      staggerChildren: 0.05,
    },
  },
};

export const staggerItemVariants: Variants = {
  initial: {
    opacity: 0,
    y: 10,
  },
  animate: {
    opacity: 1,
    y: 0,
    transition: defaultTransition,
  },
};

// Faster stagger for smaller lists
export const fastStaggerContainerVariants: Variants = {
  initial: {},
  animate: {
    transition: {
      staggerChildren: 0.03,
    },
  },
};

// ─── Dropdown/Menu Animations ─────────────────────────────────────────────

export const dropdownVariants: Variants = {
  initial: {
    opacity: 0,
    scale: 0.95,
    y: -5,
  },
  animate: {
    opacity: 1,
    scale: 1,
    y: 0,
    transition: fastTransition,
  },
  exit: {
    opacity: 0,
    scale: 0.95,
    y: -5,
    transition: { duration: 0.1 },
  },
};

// ─── Accordion/Collapse Animations ───────────────────────────────────────

export const accordionVariants: Variants = {
  initial: {
    height: 0,
    opacity: 0,
  },
  animate: {
    height: "auto",
    opacity: 1,
    transition: {
      height: {
        duration: 0.3,
      },
      opacity: {
        duration: 0.2,
        delay: 0.1,
      },
    },
  },
  exit: {
    height: 0,
    opacity: 0,
    transition: {
      height: {
        duration: 0.3,
      },
      opacity: {
        duration: 0.1,
      },
    },
  },
};

// ─── Tooltip Animations ───────────────────────────────────────────────────

export const tooltipVariants: Variants = {
  initial: {
    opacity: 0,
    scale: 0.9,
  },
  animate: {
    opacity: 1,
    scale: 1,
    transition: fastTransition,
  },
  exit: {
    opacity: 0,
    scale: 0.9,
    transition: { duration: 0.1 },
  },
};

// ─── Confetti/Celebration Animations ──────────────────────────────────────

export const confettiVariants: Variants = {
  initial: {
    scale: 0,
    rotate: 0,
  },
  animate: {
    scale: [0, 1.2, 1],
    rotate: [0, 10, -10, 0],
    transition: {
      duration: 0.5,
      ease: "easeOut",
    },
  },
};

// ─── Helper function to check for reduced motion preference ───────────────

export const shouldReduceMotion = (): boolean => {
  if (typeof window === "undefined") return false;
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
};

// Get appropriate transition based on user preference
export const getAccessibleTransition = (
  transition: Transition = defaultTransition,
): Transition => {
  if (shouldReduceMotion()) {
    return { duration: 0.01 };
  }
  return transition;
};
