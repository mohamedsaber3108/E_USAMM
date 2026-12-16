import en from '../i18n/modules/ar12a.en.json';
import ar from '../i18n/modules/ar12a.ar.json';

const MAPS: Record<string, Record<string, string>> = {
  en: en.adminErrors,
  ar: ar.adminErrors,
};

type ErrorBody = { code?: unknown; detail?: unknown; error?: unknown } | null | undefined;

/**
 * Staff-facing error text. When the API body has a known "code", show the
 * translated message. Otherwise fall back to the English detail/error text.
 * `lang` is an i18n language tag such as "ar" or "ar-EG"; anything not Arabic uses English.
 */
export function adminErrorMessage(body: ErrorBody, lang: string, fallback = ''): string {
  const map = MAPS[lang?.toLowerCase().startsWith('ar') ? 'ar' : 'en'];
  const code = typeof body?.code === 'string' ? body.code : '';
  if (code && map[code]) return map[code];
  if (typeof body?.detail === 'string' && body.detail) return body.detail;
  if (typeof body?.error === 'string' && body.error) return body.error;
  return fallback;
}
