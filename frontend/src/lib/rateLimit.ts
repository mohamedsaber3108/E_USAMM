import type { TFunction } from 'i18next';

/**
 * If the error is an HTTP 429, return the one-language "too many attempts"
 * text with the wait in minutes (Retry-After seconds, rounded up, at least 1).
 * Returns null for any other error so the caller keeps its own message.
 */
export function tooManyAttemptsMessage(err: any, t: TFunction): string | null {
  if (err?.response?.status !== 429) return null;
  const headers = err.response.headers ?? {};
  const raw = Number(headers['retry-after'] ?? headers['Retry-After'] ?? err.response.data?.retry_after);
  const seconds = Number.isFinite(raw) && raw > 0 ? raw : 60;
  return t('auth.tooManyAttempts', { minutes: Math.ceil(seconds / 60) });
}
