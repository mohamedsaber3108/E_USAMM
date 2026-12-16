/**
 * Number and date formatting for admin screens. Use these, not toLocaleString() or
 * toFixed(), so Arabic screens show the same style everywhere.
 *
 * Numbers: Western digits by default (matches the rest of the app). Pass
 * { arabicNumerals: true } for Arabic-Indic digits when the owner asks for them.
 * Dates: time zone Africa/Cairo.
 */
export const ADMIN_TZ = 'Africa/Cairo';

type Lang = string | undefined;
const loc = (lang: Lang, arabicNumerals?: boolean) => {
  const base = lang && lang.startsWith('ar') ? 'ar-EG' : 'en-US';
  return arabicNumerals && base === 'ar-EG' ? 'ar-EG-u-nu-arab' : `${base}-u-nu-latn`;
};

export function fmtNumber(
  n: number | null | undefined,
  lang?: Lang,
  opts: Intl.NumberFormatOptions & { arabicNumerals?: boolean } = {},
): string {
  if (n === null || n === undefined || Number.isNaN(n)) return '-';
  const { arabicNumerals, ...rest } = opts;
  return new Intl.NumberFormat(loc(lang, arabicNumerals), rest).format(n);
}

function toDate(v: string | number | Date | null | undefined): Date | null {
  if (v === null || v === undefined || v === '') return null;
  const d = v instanceof Date ? v : new Date(v);
  return Number.isNaN(d.getTime()) ? null : d;
}

export function fmtDate(
  v: string | number | Date | null | undefined,
  lang?: Lang,
  opts: { withTime?: boolean; arabicNumerals?: boolean } = {},
): string {
  const d = toDate(v);
  if (!d) return '-';
  return new Intl.DateTimeFormat(loc(lang, opts.arabicNumerals), {
    timeZone: ADMIN_TZ,
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    ...(opts.withTime ? { hour: '2-digit', minute: '2-digit' } : {}),
  }).format(d);
}
