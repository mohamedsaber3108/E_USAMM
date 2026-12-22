/**
 * Course pricing helpers (frontend).
 *
 * The SERVER is the authority: `api/payments/pricing.py` validates every price
 * write and derives every non-EGP price. This module only mirrors the approved
 * price ladder so the admin UI can guide the user and fail fast. Never rely on
 * it for enforcement.
 *
 * Converted prices (EGP × rate + fixed USD surcharge, rounded UP) are computed
 * ONLY on the server (`convert_course_price`); the UI just formats them.
 *
 * EGP is the canonical base. Non-EGP amounts shown to users come from the
 * server-provided `price_quotes`, never from client-side math on the base price.
 */
import { formatMoney } from './money';

/** Default approved ladder (the API returns the live one as `approved_price_points`). */
export const DEFAULT_PRICE_POINTS: readonly number[] = [200, 250, 300, 350, 400, 450];

export interface PriceQuote {
  currency: string;
  /** Decimal string at the display precision, null when unavailable. */
  amount: string | null;
  amount_minor: number | null;
  /** False when no usable exchange rate exists — callers must show EGP instead. */
  available: boolean;
  converted: boolean;
  is_base: boolean;
  is_display_only: boolean;
  rate: string | null;
  rate_source: string;
  rate_timestamp: string | null;
  /** Fixed USD surcharge applied to this quote (0 for EGP). */
  surcharge_usd?: string;
  /** Surcharge converted into this currency, before rounding. */
  surcharge_amount?: string | null;
  /** Exact converted amount before the round-up. */
  unrounded_amount?: string | null;
}

export type PriceQuotes = Record<string, PriceQuote>;

export interface PriceIssue {
  code: string;
  message: string;
}

/** Minimal shape needed to display a course price. */
export interface CoursePriceSource {
  price: string | number;
  pricing_type?: string;
  is_free?: boolean;
  currency?: string;
  base_price_egp?: number | null;
  price_quotes?: PriceQuotes;
}

/** Same rule the server uses: explicit 'free' or a non-positive price. */
export function isFreeCourse(c: Pick<CoursePriceSource, 'price' | 'pricing_type' | 'is_free'>): boolean {
  if (typeof c.is_free === 'boolean') return c.is_free;
  return c.pricing_type === 'free' || !(Number(c.price) > 0);
}

/** Parse a user-entered price strictly (whole number only). Returns null if not a whole number. */
export function parseWholePrice(value: unknown): number | null {
  if (typeof value === 'number') return Number.isInteger(value) && value >= 0 ? value : null;
  if (typeof value !== 'string') return null;
  const s = value.trim();
  if (!/^\d+(\.0+)?$/.test(s)) return null;
  return parseInt(s, 10);
}

export function isApprovedPrice(
  value: unknown,
  points: readonly number[] = DEFAULT_PRICE_POINTS,
): boolean {
  const n = parseWholePrice(value);
  return n !== null && points.includes(n);
}

/**
 * Why `value` is not an acceptable price (null when it is). Mirrors the server
 * messages closely enough for inline UX; the server's answer always wins.
 */
export function explainPriceError(
  value: unknown,
  points: readonly number[] = DEFAULT_PRICE_POINTS,
): string | null {
  const n = parseWholePrice(value);
  const min = points[0];
  const max = points[points.length - 1];
  if (n === null) return 'Price must be a whole number of EGP (no decimals).';
  if (n < min) return `Price cannot be below ${min} EGP.`;
  if (n > max) return `Price cannot be above ${max} EGP.`;
  if (!points.includes(n)) return `Choose one of the approved prices: ${points.join(', ')}.`;
  return null;
}

/**
 * Free-form mode (enforce switch OFF): any whole EGP price of 1 or more is allowed;
 * the ladder is only a suggestion. The server re-validates and answers with warnings.
 */
export function explainFreeFormPriceError(value: unknown): string | null {
  const n = parseWholePrice(value);
  if (n === null) return 'Price must be a whole number of EGP (no decimals).';
  if (n < 1) return 'Price must be at least 1 EGP.';
  return null;
}

/**
 * Format a server quote. The server already applied the conversion, the fixed
 * USD surcharge and the round-UP rule, so whole amounts render without
 * decimals ("USD 7", never "USD 7.00"). Never recalculates anything.
 */
export function formatQuote(q: PriceQuote, lang = 'en'): string {
  return formatMoney(q.amount_minor as number, q.currency, lang, { wholeIfInteger: true });
}

/** The server quote for `currency`, only when it is usable (rate available). */
export function usableQuote(quotes: PriceQuotes | undefined, currency: string): PriceQuote | null {
  const q = quotes?.[currency];
  return q && q.available && q.amount_minor !== null ? q : null;
}
