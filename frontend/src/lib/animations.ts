/**
 * Animation utilities using Framer Motion
 * All animations are designed to be subtle and fast (< 300ms)
 */

import { Variants, Transition } from 'framer-motion';

// Default transition for all animations
export const defaultTransition: Transition = {
  duration: 0.25,
  ease: [0.4, 0, 0.2, 1], // ease-out cubic
};

// Faster transition for micro-interactions
export const fastTransition: Transition = {
  duration: 0.15,
  ease: [0.4, 0, 0.2, 1],
};

// ═══════════════════════════════════════════════════════════
// PAGE TRANSITIONS
// ═══════════════════════════════════════════════════════════

export const pageTransition: Variants = {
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
export const fadeTransition: Variants = {
  initial: { opacity: 0 },
  animate: {
    opacity: 1,
    transition: defaultTransition,
  },
  exit: {
    opacity: 0,
    transition: { ...defaultTransition, duration: 0.1 },
  },
};

// ═══════════════════════════════════════════════════════════
// MODAL ANIMATIONS
// ═══════════════════════════════════════════════════════════

export const modalOverlay: Variants = {
  initial: { opacity: 0 },
  animate: {
    opacity: 1,
    transition: { duration: 0.2 },
  },
  exit: {
    opacity: 0,
    transition: { duration: 0.15 },
  },
};

export const modalContent: Variants = {
  initial: {
    opacity: 0,
    scale: 0.95,
    y: 10,
  },
  animate: {
    opacity: 1,
    scale: 1,
    y: 0,
    transition: {
      type: 'spring',
      duration: 0.25,
      bounce: 0.1,
    },
  },
  exit: {
    opacity: 0,
    scale: 0.95,
    y: 10,
    transition: { duration: 0.15 },
  },
};

// ═══════════════════════════════════════════════════════════
// BUTTON HOVER ANIMATIONS
// ═══════════════════════════════════════════════════════════

export const buttonHover: Variants = {
  initial: { scale: 1 },
  hover: {
    scale: 1.02,
    transition: fastTransition,
  },
  tap: {
    scale: 0.98,
    transition: { duration: 0.1 },
  },
};

// Subtle button hover (for less prominent buttons)
export const buttonHoverSubtle: Variants = {
  initial: { scale: 1 },
  hover: {
    scale: 1.01,
    transition: fastTransition,
  },
  tap: {
    scale: 0.99,
    transition: { duration: 0.1 },
  },
};

// ═══════════════════════════════════════════════════════════
// CARD ANIMATIONS
// ═══════════════════════════════════════════════════════════

export const cardHover: Variants = {
  initial: {
    y: 0,
    boxShadow: '0 1px 3px rgba(0,0,0,0.1)',
  },
  hover: {
    y: -4,
    boxShadow: '0 10px 25px rgba(0,0,0,0.15)',
    transition: defaultTransition,
  },
};

// Certificate card with more prominent hover effect
export const certificateCardHover: Variants = {
  initial: {
    y: 0,
    scale: 1,
    boxShadow: '0 1px 3px rgba(0,0,0,0.1)',
  },
  hover: {
    y: -6,
    scale: 1.02,
    boxShadow: '0 15px 30px rgba(0,0,0,0.2)',
    transition: defaultTransition,
  },
};

// ═══════════════════════════════════════════════════════════
// LOADING ANIMATIONS
// ═══════════════════════════════════════════════════════════

export const loadingSpinner: Variants = {
  animate: {
    rotate: 360,
    transition: {
      duration: 1,
      repeat: Infinity,
      ease: 'linear',
    },
  },
};

export const loadingPulse: Variants = {
  initial: { opacity: 0.4 },
  animate: {
    opacity: [0.4, 1, 0.4],
    transition: {
      duration: 1.5,
      repeat: Infinity,
      ease: 'easeInOut',
    },
  },
};

export const loadingDots: Variants = {
  initial: { opacity: 0.3, y: 0 },
  animate: (i: number) => ({
    opacity: [0.3, 1, 0.3],
    y: [0, -4, 0],
    transition: {
      duration: 0.6,
      repeat: Infinity,
      delay: i * 0.15,
      ease: 'easeInOut',
    },
  }),
};

// Skeleton loading animation
export const skeletonShimmer: Variants = {
  initial: { backgroundPosition: '-200% 0' },
  animate: {
    backgroundPosition: '200% 0',
    transition: {
      duration: 1.5,
      repeat: Infinity,
      ease: 'linear',
    },
  },
};

// ═══════════════════════════════════════════════════════════
// SUCCESS/TOAST ANIMATIONS
// ═══════════════════════════════════════════════════════════

export const successMessage: Variants = {
  initial: {
    opacity: 0,
    y: -10,
    scale: 0.95,
  },
  animate: {
    opacity: 1,
    y: 0,
    scale: 1,
    transition: {
      type: 'spring',
      duration: 0.3,
      bounce: 0.2,
    },
  },
  exit: {
    opacity: 0,
    y: -10,
    scale: 0.95,
    transition: { duration: 0.15 },
  },
};

export const toastSlideIn: Variants = {
  initial: {
    opacity: 0,
    x: 100,
  },
  animate: {
    opacity: 1,
    x: 0,
    transition: {
      type: 'spring',
      duration: 0.3,
      bounce: 0.1,
    },
  },
  exit: {
    opacity: 0,
    x: 100,
    transition: { duration: 0.2 },
  },
};

// ═══════════════════════════════════════════════════════════
// LIST STAGGER ANIMATIONS
// ═══════════════════════════════════════════════════════════

export const staggerContainer: Variants = {
  initial: {},
  animate: {
    transition: {
      staggerChildren: 0.05,
    },
  },
};

export const staggerItem: Variants = {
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

// Faster stagger for larger lists
export const staggerItemFast: Variants = {
  initial: {
    opacity: 0,
    y: 8,
  },
  animate: {
    opacity: 1,
    y: 0,
    transition: { duration: 0.2 },
  },
};

// ═══════════════════════════════════════════════════════════
// SPECIAL ANIMATIONS
// ═══════════════════════════════════════════════════════════

// Scale up animation (for modals, popups)
export const scaleIn: Variants = {
  initial: {
    opacity: 0,
    scale: 0.9,
  },
  animate: {
    opacity: 1,
    scale: 1,
    transition: {
      type: 'spring',
      duration: 0.25,
      bounce: 0.15,
    },
  },
  exit: {
    opacity: 0,
    scale: 0.9,
    transition: { duration: 0.15 },
  },
};

// Slide up from bottom (for mobile sheets)
export const slideUp: Variants = {
  initial: {
    y: '100%',
  },
  animate: {
    y: 0,
    transition: {
      type: 'spring',
      duration: 0.3,
      bounce: 0.05,
    },
  },
  exit: {
    y: '100%',
    transition: { duration: 0.2 },
  },
};

// Fade and scale for icons
export const iconPop: Variants = {
  initial: { scale: 0 },
  animate: {
    scale: 1,
    transition: {
      type: 'spring',
      duration: 0.3,
      bounce: 0.4,
    },
  },
};

// Checkmark animation
export const checkmarkDraw: Variants = {
  initial: { pathLength: 0 },
  animate: {
    pathLength: 1,
    transition: {
      duration: 0.3,
      ease: 'easeOut',
    },
  },
};

// ═══════════════════════════════════════════════════════════
// HOVER EFFECTS FOR INTERACTIVE ELEMENTS
// ═══════════════════════════════════════════════════════════

export const linkHover: Variants = {
  initial: { x: 0 },
  hover: {
    x: 2,
    transition: fastTransition,
  },
};

export const iconHover: Variants = {
  initial: { rotate: 0 },
  hover: {
    rotate: 5,
    scale: 1.1,
    transition: fastTransition,
  },
};

// Dropdown menu animation
export const dropdownMenu: Variants = {
  initial: {
    opacity: 0,
    y: -5,
    scale: 0.95,
  },
  animate: {
    opacity: 1,
    y: 0,
    scale: 1,
    transition: {
      duration: 0.15,
    },
  },
  exit: {
    opacity: 0,
    y: -5,
    scale: 0.95,
    transition: { duration: 0.1 },
  },
};

// Accordion/collapsible animation
export const accordionContent: Variants = {
  initial: { height: 0, opacity: 0 },
  animate: {
    height: 'auto',
    opacity: 1,
    transition: {
      height: { duration: 0.25 },
      opacity: { duration: 0.2, delay: 0.05 },
    },
  },
  exit: {
    height: 0,
    opacity: 0,
    transition: {
      height: { duration: 0.2 },
      opacity: { duration: 0.1 },
    },
  },
};