/**
 * Centralized Money formatting for the frontend — mirror of the backend
 * `api/payments/money.py`. Components must use `formatMoney` instead of
 * hardcoding currency symbols, so EGP (base) and future currencies render
 * consistently and bilingually.
 *
 * Values are integer MINOR UNITS (piastres/cents) to stay decimal-safe, exactly
 * as the backend stores them. The backend is the source of truth for amounts;
 * this is presentation only.
 */

const MINOR_UNITS: Record<string, number> = { EGP: 2, USD: 2, SAR: 2, AED: 2 };
const DISPLAY: Record<string, { en: string; ar: string }> = {
  EGP: { en: 'EGP', ar: 'ج.م' },
  USD: { en: 'USD', ar: 'دولار' },
  SAR: { en: 'SAR', ar: 'ر.س' },
  AED: { en: 'AED', ar: 'د.إ' },
};

export const BASE_CURRENCY = 'EGP';

export interface MoneyValue {
  amount_minor: number;
  currency: string;
}

function toArabicDigits(s: string): string {
  const map: Record<string, string> = {
    '0': '٠', '1': '١', '2': '٢', '3': '٣', '4': '٤',
    '5': '٥', '6': '٦', '7': '٧', '8': '٨', '9': '٩',
  };
  return s
    .replace(/,/g, '\u0000')
    .replace(/\./g, '٫')
    .replace(/\u0000/g, '٬')
    .replace(/[0-9]/g, (d) => map[d] ?? d);
}

/**
 * Format integer minor units as a localized money string.
 * `wholeIfInteger` drops the ".00" for whole amounts (course base prices are
 * whole EGP: "EGP 250" rather than "EGP 250.00"). Off by default so existing
 * callers (orders, finance) keep exact 2-decimal output.
 */
export function formatMoney(
  amountMinor: number,
  currency = BASE_CURRENCY,
  lang = 'en',
  opts: { wholeIfInteger?: boolean } = {},
): string {
  const cur = (currency || BASE_CURRENCY).toUpperCase();
  const exp = MINOR_UNITS[cur] ?? 2;
  const value = amountMinor / 10 ** exp;
  const display = DISPLAY[cur]?.[lang === 'ar' ? 'ar' : 'en'] ?? cur;
  const digits = opts.wholeIfInteger && Number.isInteger(value) ? 0 : exp;
  const formatted = value.toLocaleString('en-US', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
  if (lang === 'ar') {
    return `${toArabicDigits(formatted)} ${display}`;
  }
  return `${display} ${formatted}`;
}

/** Convenience for a {amount_minor, currency} object from the API. */
export function formatMoneyValue(money: MoneyValue, lang = 'en'): string {
  return formatMoney(money.amount_minor, money.currency, lang);
}

/**
 * Format a human DECIMAL amount (e.g. a course `price` string from the API,
 * which is NOT in minor units) in the given currency + language. Use this for
 * catalog/price surfaces where the backend sends a decimal price. Defaults to
 * the platform base currency (EGP) — never a hardcoded '$'.
 */
export function formatPriceDecimal(amount: number | string, currency = BASE_CURRENCY, lang = 'en'): string {
  const n = typeof amount === 'string' ? parseFloat(amount) : amount;
  if (Number.isNaN(n)) return '';
  return formatMoney(toMinor(n, currency), currency, lang);
}

/** Convert a human decimal amount (e.g. from an admin input) to minor units. */
export function toMinor(amount: number | string, currency = BASE_CURRENCY): number {
  const cur = (currency || BASE_CURRENCY).toUpperCase();
  const exp = MINOR_UNITS[cur] ?? 2;
  const n = typeof amount === 'string' ? parseFloat(amount) : amount;
  return Math.round(n * 10 ** exp);
}
