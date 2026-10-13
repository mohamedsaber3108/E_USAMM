import { createContext, useContext, useEffect, useState, useCallback, type ReactNode } from 'react';
import { legalApi, type CookiePrefsDTO } from '@/api';
import { setAnalyticsConsent } from '@/lib/analytics';

/**
 * Real cookie consent management (not just a banner).
 *
 * - Generates/persists an anonymous `consent_id` in localStorage so a visitor's
 *   choice survives refresh and is linkable to their account on login.
 * - Persists choices to the backend (/legal/cookie-preferences/) AND mirrors
 *   them locally for instant, offline-safe gating.
 * - Exposes `hasConsent(category)` — any optional tracker/SDK MUST check this
 *   before initializing. 'necessary' is always true.
 * - `decided` is false until the visitor makes a choice (controls the banner).
 */

export type CookieCategory = 'necessary' | 'preferences' | 'analytics' | 'marketing';

interface CookiePrefs {
  preferences: boolean;
  analytics: boolean;
  marketing: boolean;
}

interface CookieConsentValue {
  decided: boolean;
  prefs: CookiePrefs;
  hasConsent: (category: CookieCategory) => boolean;
  acceptAll: () => Promise<void>;
  rejectOptional: () => Promise<void>;
  save: (prefs: CookiePrefs) => Promise<void>;
  openPreferences: () => void;
  closePreferences: () => void;
  preferencesOpen: boolean;
  consentId: string;
}

const STORAGE_KEY = 'usam_cookie_consent_v1';
const ID_KEY = 'usam_cookie_consent_id';
const COOKIE_POLICY_VERSION = '1.0.0-draft';

const DEFAULT_PREFS: CookiePrefs = { preferences: false, analytics: false, marketing: false };

const CookieConsentContext = createContext<CookieConsentValue | null>(null);

function readLocal(): { decided: boolean; prefs: CookiePrefs } {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw);
      return { decided: true, prefs: { ...DEFAULT_PREFS, ...parsed } };
    }
  } catch { /* ignore */ }
  return { decided: false, prefs: DEFAULT_PREFS };
}

function ensureConsentId(): string {
  let id = '';
  try {
    id = localStorage.getItem(ID_KEY) || '';
    if (!id) {
      id = `anon-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
      localStorage.setItem(ID_KEY, id);
    }
  } catch {
    id = `anon-${Date.now()}`;
  }
  return id;
}

export function CookieConsentProvider({ children }: { children: ReactNode }) {
  const initial = readLocal();
  const [decided, setDecided] = useState(initial.decided);
  const [prefs, setPrefs] = useState<CookiePrefs>(initial.prefs);
  const [preferencesOpen, setPreferencesOpen] = useState(false);
  const [consentId] = useState(ensureConsentId);

  // Reconcile with the backend once on mount (best-effort; local wins for UX).
  useEffect(() => {
    let cancelled = false;
    legalApi
      .getCookiePreferences(consentId)
      .then((res) => {
        if (cancelled || !res.data?.set) return;
        if (!initial.decided) {
          const serverPrefs = {
            preferences: !!res.data.preferences,
            analytics: !!res.data.analytics,
            marketing: !!res.data.marketing,
          };
          setPrefs(serverPrefs);
          setDecided(true);
          localStorage.setItem(STORAGE_KEY, JSON.stringify(serverPrefs));
        }
      })
      .catch(() => { /* offline / anon — local state is fine */ });
    return () => { cancelled = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const persist = useCallback(async (next: CookiePrefs) => {
    setPrefs(next);
    setDecided(true);
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
    } catch { /* ignore */ }
    const payload: CookiePrefsDTO = {
      consent_id: consentId,
      preferences: next.preferences,
      analytics: next.analytics,
      marketing: next.marketing,
      policy_version: COOKIE_POLICY_VERSION,
    };
    try {
      await legalApi.saveCookiePreferences(payload);
    } catch { /* best-effort; local choice already applied */ }
  }, [consentId]);

  const acceptAll = useCallback(
    () => persist({ preferences: true, analytics: true, marketing: true }),
    [persist],
  );
  const rejectOptional = useCallback(
    () => persist({ preferences: false, analytics: false, marketing: false }),
    [persist],
  );
  const save = useCallback((p: CookiePrefs) => persist(p), [persist]);

  const hasConsent = useCallback(
    (category: CookieCategory) => (category === 'necessary' ? true : !!prefs[category]),
    [prefs],
  );

  // Keep the framework-agnostic analytics module in sync with the live
  // analytics-consent decision. Analytics stays OFF until explicitly granted.
  useEffect(() => {
    setAnalyticsConsent(!!prefs.analytics);
  }, [prefs.analytics]);

  const value: CookieConsentValue = {
    decided,
    prefs,
    hasConsent,
    acceptAll,
    rejectOptional,
    save,
    openPreferences: () => setPreferencesOpen(true),
    closePreferences: () => setPreferencesOpen(false),
    preferencesOpen,
    consentId,
  };

  return <CookieConsentContext.Provider value={value}>{children}</CookieConsentContext.Provider>;
}

export function useCookieConsent(): CookieConsentValue {
  const ctx = useContext(CookieConsentContext);
  if (!ctx) throw new Error('useCookieConsent must be used within CookieConsentProvider');
  return ctx;
}
