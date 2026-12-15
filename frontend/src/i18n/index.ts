import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import LanguageDetector from 'i18next-browser-languagedetector';
import en from './en.json';
import ar from './ar.json';
import { logger } from '@/lib/logger';
import { loadModules } from './modules';

const merged = loadModules(en as Record<string, unknown>, ar as Record<string, unknown>);

const RTL_LANGUAGES = ['ar'];

const reportedMissing = new Set<string>();

/**
 * A key missing in every language never shows as raw text. Show the default text if the call
 * gave one, else the last part of the key as words. Logs one event per key.
 */
export function parseMissingKeyHandler(key: string, defaultValue?: string): string {
  if (!reportedMissing.has(key)) {
    reportedMissing.add(key);
    logger.warn(`[i18n] missing key: ${key}`);
    if (typeof window !== 'undefined') {
      window.dispatchEvent(new CustomEvent('i18n:missing-key', { detail: { key } }));
    }
  }
  if (typeof defaultValue === 'string' && defaultValue) return defaultValue;
  const last = key.split('.').pop() ?? key;
  return last.replace(/([a-z])([A-Z])/g, '$1 $2').replace(/[_-]+/g, ' ');
}

function applyDirection(lng: string) {
  const dir = RTL_LANGUAGES.includes(lng) ? 'rtl' : 'ltr';
  document.documentElement.dir = dir;
  document.documentElement.lang = lng;
}

i18n
  .use(LanguageDetector)
  .use(initReactI18next)
  .init({
    resources: {
      en: { translation: merged.en },
      ar: { translation: merged.ar },
    },
    fallbackLng: 'en',
    parseMissingKeyHandler,
    interpolation: {
      escapeValue: false,
    },
    detection: {
      order: ['localStorage', 'navigator'],
      caches: ['localStorage'],
    },
  });

applyDirection(i18n.language);
i18n.on('languageChanged', applyDirection);

export default i18n;
