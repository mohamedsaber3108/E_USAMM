import { useCallback, useEffect, useRef, useState } from 'react';
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion';
import { useTranslation } from 'react-i18next';
import UsamLogo from '@/components/brand/UsamLogo';
import tokens from '@/styles/motion-tokens.json';

export const INTRO_SEEN_KEY = 'usam-landing-intro-seen';
export const INTRO_MS = parseFloat(tokens.duration.hero); // 5000 ms from the kit
const ease = [0.22, 1, 0.36, 1] as const;

function alreadySeen(): boolean {
  try {
    return sessionStorage.getItem(INTRO_SEEN_KEY) === '1';
  } catch {
    return true; // storage blocked: never trap the visitor in an intro
  }
}

function markSeen() {
  try {
    sessionStorage.setItem(INTRO_SEEN_KEY, '1');
  } catch {
    /* storage blocked */
  }
}

/**
 * EDU-FE-04: a 5 s brand intro over the landing page, once per browser session.
 * Beats: 0-1.5 s the USAM mark appears, 1.5-3.5 s the headline words rise, 3.5-5 s the line and Skip settle.
 * Skip button, Escape or a click ends it. Under reduced motion it never plays (the page is the final frame).
 */
export default function LandingIntro() {
  const { t } = useTranslation();
  const reduced = useReducedMotion();
  const [open, setOpen] = useState(() => !reduced && !alreadySeen());
  const skipRef = useRef<HTMLButtonElement>(null);

  const close = useCallback(() => {
    markSeen();
    setOpen(false);
  }, []);

  useEffect(() => {
    if (!open) return;
    if (reduced) {
      close();
      return;
    }
    skipRef.current?.focus();
    const timer = window.setTimeout(close, INTRO_MS);
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') close();
    };
    window.addEventListener('keydown', onKey);
    return () => {
      window.clearTimeout(timer);
      window.removeEventListener('keydown', onKey);
    };
  }, [open, reduced, close]);

  const words = t('landing.intro.headline').split(' ');

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          key="landing-intro"
          role="dialog"
          aria-modal="true"
          aria-label={t('landing.intro.label')}
          data-testid="landing-intro"
          className="fixed inset-0 z-[70] flex flex-col items-center justify-center gap-6 bg-background text-foreground px-6"
          initial={{ opacity: 1 }}
          exit={{ opacity: 0, transition: { duration: 0.25, ease } }}
          onClick={close}
        >
          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 1.2, ease }}
          >
            <UsamLogo height={96} />
          </motion.div>
          <p className="flex flex-wrap justify-center gap-x-3 text-3xl md:text-5xl font-heading font-bold text-center max-w-3xl">
            {words.map((w, i) => (
              <motion.span
                key={i}
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 1.5 + (i * 2) / Math.max(words.length, 1), duration: 0.5, ease }}
              >
                {w}
              </motion.span>
            ))}
          </p>
          <motion.p
            className="text-muted-foreground text-center"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 3.5, duration: 0.6, ease }}
          >
            {t('landing.intro.line')}
          </motion.p>
          <button
            ref={skipRef}
            type="button"
            onClick={(e) => {
              e.stopPropagation();
              close();
            }}
            className="absolute top-6 end-6 rounded-full border border-border px-4 py-2 text-sm hover:bg-muted transition-colors duration-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
          >
            {t('landing.intro.skip')}
          </button>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
