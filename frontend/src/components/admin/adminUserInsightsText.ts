// EDU-ADM-22 part 2: text helpers for AdminUserInsights (codes from the API -> translation keys).
import type { UserTimelineEvent } from '@/api/admin';

export const NS = 'adminUserInsights';
const KNOWN_EVENTS = new Set([
  'joined', 'last_login', 'enrolled', 'completed', 'order',
  'admin_update', 'admin_create', 'admin_delete', 'admin_note_added', 'admin_grant_added', 'admin_grant_revoked',
]);

type T = (key: string, opts?: Record<string, unknown>) => string;

/** Error code from an API reply ({code}) or the HTTP status, mapped to a translated message. */
export function insightError(err: unknown, t: T): string {
  const r = (err as { response?: { status?: number; data?: { code?: string } } })?.response;
  const code = r?.data?.code;
  const known = ['invalid_text', 'invalid_key', 'invalid_reason', 'invalid_days', 'self_grant', 'grant_exists'];
  if (code && known.includes(code)) return t(`${NS}.error.${code}`);
  if (r?.status === 403) return t(`${NS}.error.forbidden`);
  return t(`${NS}.error.generic`);
}

/**
 * Wrap a value that comes from data (email, name, title) in Unicode isolate marks
 * (FIRST STRONG ISOLATE ... POP DIRECTIONAL ISOLATE), so English text inside an
 * Arabic sentence keeps its own direction and does not scramble the word order.
 */
export function iso(value: string | null | undefined): string {
  return value ? `\u2068${value}\u2069` : '';
}

export function eventLabel(ev: UserTimelineEvent, t: T): string {
  const kind = KNOWN_EVENTS.has(ev.kind) ? ev.kind : ev.kind.startsWith('admin_') ? 'admin_other' : ev.kind;
  const status = ev.status ? t(`${NS}.orderStatus.${ev.status}`, { defaultValue: ev.status }) : '';
  return t(`${NS}.event.${kind}`, { course: iso(ev.course), status });
}

