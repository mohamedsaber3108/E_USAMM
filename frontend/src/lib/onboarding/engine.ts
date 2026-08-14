/**
 * E-USAM Onboarding Engine
 *
 * Cross-page tour orchestrator powered by driver.js.
 * - Navigates between pages automatically
 * - Persists progress in localStorage
 * - Resumes from where the user left off
 * - Waits for target elements to appear before highlighting
 */

import { driver, type DriveStep, type Driver } from 'driver.js';
import 'driver.js/dist/driver.css';
import { ONBOARDING_STEPS, type OnboardingStep } from './steps';
import client from '@/api/client';

const STORAGE_KEY = 'eusam_onboarding';
const WAIT_TIMEOUT = 4000; // ms to wait for element

// Award completion rewards
async function awardTourCompletion() {
  try {
    const response = await client.post('/gamification/onboarding/complete/');
    return response.data;
  } catch (error) {
    console.error('Failed to award tour completion:', error);
    return null;
  }
}

interface OnboardingState {
  currentIndex: number;
  completed: boolean;
  skipped: boolean;
  startedAt: string;
  lastPage: string;
}

function getState(): OnboardingState | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

function setState(partial: Partial<OnboardingState>) {
  const current = getState() || {
    currentIndex: 0,
    completed: false,
    skipped: false,
    startedAt: new Date().toISOString(),
    lastPage: '/dashboard',
  };
  localStorage.setItem(STORAGE_KEY, JSON.stringify({ ...current, ...partial }));
}

export function isOnboardingComplete(): boolean {
  const state = getState();
  return state?.completed === true || state?.skipped === true;
}

export function resetOnboarding() {
  localStorage.removeItem(STORAGE_KEY);
}

function waitForElement(selector: string, timeout = WAIT_TIMEOUT): Promise<Element | null> {
  return new Promise((resolve) => {
    const el = document.querySelector(selector);
    if (el) return resolve(el);

    const observer = new MutationObserver(() => {
      const el = document.querySelector(selector);
      if (el) {
        observer.disconnect();
        resolve(el);
      }
    });

    observer.observe(document.body, { childList: true, subtree: true });

    setTimeout(() => {
      observer.disconnect();
      resolve(document.querySelector(selector));
    }, timeout);
  });
}

let activeDriver: Driver | null = null;
let navigateFn: ((path: string) => void) | null = null;

export function setNavigate(fn: (path: string) => void) {
  navigateFn = fn;
}

export function stopOnboarding() {
  if (activeDriver) {
    activeDriver.destroy();
    activeDriver = null;
  }
}

export async function startOnboarding(
  fromIndex = 0,
  lang: 'en' | 'ar' = 'en',
  navigate?: (path: string) => void
) {
  if (navigate) navigateFn = navigate;
  if (!navigateFn) return;

  stopOnboarding();

  const isRTL = lang === 'ar';
  let currentIndex = fromIndex;

  async function showStep(index: number) {
    if (index >= ONBOARDING_STEPS.length) {
      setState({ completed: true, currentIndex: index });
      return;
    }

    const step = ONBOARDING_STEPS[index];
    currentIndex = index;
    setState({ currentIndex: index, lastPage: step.page });

    // Navigate to the correct page if needed
    const currentPath = window.location.pathname;
    if (currentPath !== step.page) {
      navigateFn!(step.page);
      // Wait for page transition
      await new Promise(r => setTimeout(r, 800));
    }

    // Wait for element if specified
    if (step.element) {
      await waitForElement(step.element);
      // Extra settle time for animations
      await new Promise(r => setTimeout(r, 300));
    }

    // Build driver step
    const driveStep: DriveStep = {
      popover: {
        title: isRTL ? step.title_ar : step.title,
        description: buildDescription(step, isRTL, index),
        side: step.side,
        align: step.align || 'center',
      },
    };

    if (step.element) {
      const el = document.querySelector(step.element);
      if (el) {
        driveStep.element = step.element;
      }
    }

    // Create single-step driver for maximum control over cross-page nav
    stopOnboarding();

    activeDriver = driver({
      showProgress: false,
      animate: true,
      smoothScroll: true,
      allowClose: true,
      overlayColor: 'rgba(0, 0, 0, 0.6)',
      stagePadding: 14,
      stageRadius: 12,
      popoverClass: 'eusam-onboarding-popover',
      steps: [driveStep],
      showButtons: ['next', 'previous', 'close'],
      nextBtnText: index < ONBOARDING_STEPS.length - 1
        ? (isRTL ? 'التالي →' : 'Next →')
        : (isRTL ? 'إنهاء 🎉' : 'Finish 🎉'),
      prevBtnText: isRTL ? '← السابق' : '← Back',
      onNextClick: async () => {
        stopOnboarding();
        if (index < ONBOARDING_STEPS.length - 1) {
          showStep(index + 1);
        } else {
          // Tour completed!
          setState({ completed: true });

          // Award completion rewards
          const reward = await awardTourCompletion();

          // Show celebration message
          if (reward && !reward.already_claimed) {
            const xpMsg = isRTL
              ? `🎉 أحسنت! حصلت على ${reward.xp_awarded} نقطة XP`
              : `🎉 Well done! You earned ${reward.xp_awarded} XP`;

            const badgeMsg = reward.badge_awarded && reward.badge_name
              ? (isRTL ? ` وشارة ${reward.badge_name}!` : ` and the ${reward.badge_name} badge!`)
              : '!';

            setTimeout(() => {
              alert(xpMsg + badgeMsg);
            }, 500);
          }
        }
      },
      onPrevClick: () => {
        if (index > 0) {
          stopOnboarding();
          showStep(index - 1);
        }
      },
      onCloseClick: () => {
        stopOnboarding();
        setState({ skipped: true, currentIndex: index });
      },
      onDestroyStarted: () => {
        // Don't mark as skipped on programmatic destroy
      },
    });

    activeDriver.drive();
  }

  await showStep(currentIndex);
}

function buildDescription(step: OnboardingStep, isRTL: boolean, index: number): string {
  const text = isRTL ? step.description_ar : step.description;
  const progressPercent = ((index + 1) / ONBOARDING_STEPS.length) * 100;
  const isMilestone = (index + 1) % 5 === 0 && index + 1 < ONBOARDING_STEPS.length;

  const milestoneMessage = isMilestone
    ? `<div style="margin-top:8px;padding:8px 12px;background:linear-gradient(135deg,#0d9488,#14b8a6);border-radius:8px;color:white;font-size:12px;font-weight:600;text-align:center;box-shadow:0 2px 8px rgba(13,148,136,0.3);">
        ${isRTL ? `🎯 رائع! وصلت إلى ${index + 1} خطوة!` : `🎯 Awesome! ${index + 1} steps down!`}
      </div>`
    : '';

  const progress = `<div style="margin-top:12px;">
    <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:6px;">
      <span style="font-size:12px;font-weight:600;color:#0d9488;">${isRTL ? 'تقدم الجولة' : 'Tour Progress'}</span>
      <span style="font-size:12px;font-weight:700;color:#0d9488;">${Math.round(progressPercent)}%</span>
    </div>
    <div style="height:6px;background:rgba(13,148,136,0.1);border-radius:8px;overflow:hidden;box-shadow:inset 0 1px 3px rgba(0,0,0,0.1);">
      <div style="height:100%;width:${progressPercent}%;background:linear-gradient(90deg,#0d9488,#14b8a6);border-radius:8px;transition:width 0.4s cubic-bezier(0.4, 0, 0.2, 1);box-shadow:0 0 8px rgba(13,148,136,0.4);"></div>
    </div>
    <div style="margin-top:4px;text-align:center;">
      <span style="font-size:11px;color:#6b7280;">${isRTL ? `الخطوة ${index + 1} من ${ONBOARDING_STEPS.length}` : `Step ${index + 1} of ${ONBOARDING_STEPS.length}`}</span>
    </div>
  </div>`;

  return `<p style="margin:0 0 4px;line-height:1.6;">${text}</p>${progress}${milestoneMessage}`;
}

export function resumeOnboarding(lang: 'en' | 'ar' = 'en', navigate?: (path: string) => void) {
  const state = getState();
  if (!state || state.completed || state.skipped) return;
  startOnboarding(state.currentIndex, lang, navigate);
}

export function shouldShowOnboarding(): boolean {
  return !isOnboardingComplete();
}
