import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion, AnimatePresence } from 'framer-motion';
import { useReducedMotion } from '@/lib/motionData';
import { Cookie, X } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Switch } from '@/components/ui/switch';
import { useCookieConsent } from '@/contexts/CookieConsentContext';

/**
 * First-visit cookie banner + reopenable preferences modal.
 * - Accept All and Reject Optional have EQUAL visual weight (no dark pattern).
 * - Strictly-necessary is always on and disabled.
 * - Choices are enforced by CookieConsentContext (gates optional trackers).
 * - Bilingual EN/AR, RTL-safe, reduced-motion aware.
 */
export function CookieConsentBanner() {
  const { t } = useTranslation();
  const prefersReduced = useReducedMotion();
  const {
    decided, prefs, acceptAll, rejectOptional, save,
    preferencesOpen, openPreferences, closePreferences,
  } = useCookieConsent();

  const [draft, setDraft] = useState(prefs);
  useEffect(() => setDraft(prefs), [prefs, preferencesOpen]);

  const showBanner = !decided && !preferencesOpen;

  return (
    <>
      {/* First-visit banner */}
      <AnimatePresence>
        {showBanner && (
          <motion.div
            initial={prefersReduced ? false : { y: 100, opacity: 0 }}
            animate={{ y: 0, opacity: 1 }}
            exit={{ y: 100, opacity: 0 }}
            transition={{ duration: 0.3, ease: [0.22, 1, 0.36, 1] }}
            role="dialog"
            aria-label={t('cookies.bannerTitle')}
            className="fixed inset-x-3 bottom-3 z-[80] mx-auto max-w-3xl rounded-2xl border border-border bg-card p-5 shadow-2xl md:inset-x-auto md:end-6 md:bottom-6 md:w-[min(92vw,540px)]"
          >
            <div className="flex items-start gap-3">
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-primary/10 text-primary">
                <Cookie className="h-5 w-5" aria-hidden="true" />
              </span>
              <div className="min-w-0">
                <h2 className="text-sm font-semibold text-foreground">{t('cookies.bannerTitle')}</h2>
                <p className="mt-1 text-sm leading-relaxed text-muted-foreground">
                  {t('cookies.bannerBody')}{' '}
                  <Link to="/legal/cookies" className="text-primary underline-offset-2 hover:underline">
                    {t('cookies.cookiePolicy')}
                  </Link>
                </p>
              </div>
            </div>
            <div className="mt-4 flex flex-wrap gap-2">
              <Button size="sm" onClick={acceptAll} className="flex-1 min-w-[120px]">
                {t('cookies.acceptAll')}
              </Button>
              <Button size="sm" variant="outline" onClick={rejectOptional} className="flex-1 min-w-[120px]">
                {t('cookies.rejectOptional')}
              </Button>
              <Button size="sm" variant="ghost" onClick={openPreferences} className="flex-1 min-w-[120px]">
                {t('cookies.customize')}
              </Button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Preferences modal (reopenable any time) */}
      <AnimatePresence>
        {preferencesOpen && (
          <div className="fixed inset-0 z-[90] flex items-center justify-center p-4" onClick={closePreferences}>
            <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" />
            <motion.div
              initial={prefersReduced ? false : { opacity: 0, scale: 0.96, y: 10 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.96, y: 10 }}
              transition={{ duration: 0.18 }}
              role="dialog"
              aria-modal="true"
              aria-label={t('cookies.preferencesTitle')}
              className="relative w-full max-w-lg rounded-2xl border border-border bg-card p-6 shadow-2xl max-h-[85vh] overflow-y-auto"
              onClick={(e) => e.stopPropagation()}
            >
              <div className="flex items-start justify-between gap-4">
                <h2 className="text-lg font-bold text-foreground">{t('cookies.preferencesTitle')}</h2>
                <button onClick={closePreferences} aria-label={t('common.close', 'Close')} className="text-muted-foreground hover:text-foreground">
                  <X className="h-5 w-5" />
                </button>
              </div>
              <p className="mt-1 text-sm text-muted-foreground">{t('cookies.preferencesBody')}</p>

              <div className="mt-5 space-y-3">
                <CategoryRow
                  title={t('cookies.cat.necessary')}
                  desc={t('cookies.cat.necessaryDesc')}
                  checked
                  disabled
                />
                <CategoryRow
                  title={t('cookies.cat.preferences')}
                  desc={t('cookies.cat.preferencesDesc')}
                  checked={draft.preferences}
                  onChange={(v) => setDraft((d) => ({ ...d, preferences: v }))}
                />
                <CategoryRow
                  title={t('cookies.cat.analytics')}
                  desc={t('cookies.cat.analyticsDesc')}
                  checked={draft.analytics}
                  onChange={(v) => setDraft((d) => ({ ...d, analytics: v }))}
                />
                <CategoryRow
                  title={t('cookies.cat.marketing')}
                  desc={t('cookies.cat.marketingDesc')}
                  checked={draft.marketing}
                  onChange={(v) => setDraft((d) => ({ ...d, marketing: v }))}
                />
              </div>

              <div className="mt-6 flex flex-wrap gap-2">
                <Button size="sm" onClick={async () => { await save(draft); closePreferences(); }} className="flex-1 min-w-[120px]">
                  {t('cookies.savePreferences')}
                </Button>
                <Button size="sm" variant="outline" onClick={async () => { await rejectOptional(); closePreferences(); }} className="flex-1 min-w-[120px]">
                  {t('cookies.rejectOptional')}
                </Button>
                <Button size="sm" variant="ghost" onClick={async () => { await acceptAll(); closePreferences(); }} className="flex-1 min-w-[120px]">
                  {t('cookies.acceptAll')}
                </Button>
              </div>
            </motion.div>
          </div>
        )}
      </AnimatePresence>
    </>
  );
}

function CategoryRow({
  title, desc, checked, disabled, onChange,
}: {
  title: string;
  desc: string;
  checked: boolean;
  disabled?: boolean;
  onChange?: (v: boolean) => void;
}) {
  return (
    <div className="flex items-start justify-between gap-4 rounded-xl border border-border bg-background/50 p-3">
      <div className="min-w-0">
        <p className="text-sm font-medium text-foreground">{title}</p>
        <p className="mt-0.5 text-xs leading-relaxed text-muted-foreground">{desc}</p>
      </div>
      <Switch checked={checked} disabled={disabled} onCheckedChange={onChange} className="mt-0.5 shrink-0" />
    </div>
  );
}

export default CookieConsentBanner;
