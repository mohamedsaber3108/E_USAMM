import { useCallback, useEffect, useRef, useState } from 'react';
import * as DialogPrimitive from '@radix-ui/react-dialog';
import { motion } from 'framer-motion';
import { useReducedMotion } from '@/lib/motionData';
import { useTranslation } from 'react-i18next';
import UsamLogo from '@/components/brand/UsamLogo';
import tokens from '@/styles/motion-tokens.json';

export const INTRO_SEEN_KEY = 'usam-landing-intro-seen';
export const INTRO_MS = parseFloat(tokens.duration.hero); // 5000 ms from the kit
export const RETURN_FOCUS_ID = 'landing-hero-title';
export const CTA_MS = 3500; // third beat starts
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
 * Beats: 0-1.5 s the USAM mark appears, 1.5-3.5 s the headline words rise, 3.5-5 s the line and the main CTA settle.
 * Radix Dialog: portal, focus trapped inside, page behind hidden from screen readers, Escape closes.
 * Skip, Escape or a click ends it; focus then moves to the page heading. Under reduced motion it never opens.
 */
interface LandingIntroProps {
  /** The landing page main call to action, offered in the last beat. */
  onStart?: () => void;
}

export default function LandingIntro({ onStart }: LandingIntroProps) {
  const { t } = useTranslation();
  const reduced = useReducedMotion();
  const [open, setOpen] = useState(() => !reduced && !alreadySeen());
  // The CTA is not focusable until its beat shows it (3.5 s), so Tab never lands on an invisible button.
  const [ctaReady, setCtaReady] = useState(false);
  const ctaRef = useRef<HTMLButtonElement>(null);
  // Focus goes to the page heading only when the visitor was not using the CTA.
  const returnFocus = useRef(true);

  const close = useCallback(() => {
    markSeen();
    setOpen(false);
  }, []);

  useEffect(() => {
    if (!open) return;
    const ready = window.setTimeout(() => setCtaReady(true), CTA_MS);
    // The 5 s close never pulls focus away from the CTA: if the visitor is on it, the intro waits for them.
    const timer = window.setTimeout(() => {
      if (document.activeElement !== ctaRef.current || !ctaRef.current) close();
    }, INTRO_MS);
    return () => {
      window.clearTimeout(ready);
      window.clearTimeout(timer);
    };
  }, [open, close]);

  if (!open) return null;
  const words = t('landing.intro.headline').split(' ');

  return (
    <DialogPrimitive.Root open onOpenChange={(next) => { if (!next) close(); }}>
      <DialogPrimitive.Portal>
        <DialogPrimitive.Content
          data-testid="landing-intro"
          aria-describedby={undefined}
          onOpenAutoFocus={(e) => {
            e.preventDefault();
            document.querySelector<HTMLElement>('[data-intro-skip]')?.focus();
          }}
          onCloseAutoFocus={(e) => {
            e.preventDefault();
            if (returnFocus.current) document.getElementById(RETURN_FOCUS_ID)?.focus();
          }}
          onClick={close}
          className="fixed inset-0 z-[70] flex flex-col items-center justify-center gap-6 bg-background text-foreground px-6 focus:outline-none"
        >
          <DialogPrimitive.Title className="sr-only">{t('landing.intro.label')}</DialogPrimitive.Title>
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
          <motion.div
            className="flex flex-col items-center gap-4"
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 3.5, duration: 0.6, ease }}
          >
            <p className="text-muted-foreground text-center">{t('landing.intro.line')}</p>
            {onStart && (
              <button
                ref={ctaRef}
                type="button"
                tabIndex={ctaReady ? 0 : -1}
                aria-hidden={ctaReady ? undefined : true}
                onClick={(e) => {
                  e.stopPropagation();
                  returnFocus.current = false;
                  close();
                  onStart();
                }}
                className="rounded-xl bg-primary text-primary-foreground px-6 py-3 font-semibold transition-colors duration-hover hover:bg-primary/90 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
              >
                {t('landing.hero.cta')}
              </button>
            )}
          </motion.div>
          <DialogPrimitive.Close
            data-intro-skip
            onClick={(e) => e.stopPropagation()}
            className="absolute top-6 end-6 rounded-full border border-border px-4 py-2 text-sm hover:bg-muted transition-colors duration-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
          >
            {t('landing.intro.skip')}
          </DialogPrimitive.Close>
        </DialogPrimitive.Content>
      </DialogPrimitive.Portal>
    </DialogPrimitive.Root>
  );
}
