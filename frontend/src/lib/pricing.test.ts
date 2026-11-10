import { describe, expect, it } from 'vitest';
import {
  explainPriceError,
  isApprovedPrice,
  isFreeCourse,
  parseWholePrice,
  usableQuote,
  type PriceQuote,
} from './pricing';

describe('pricing helpers', () => {
  it('accepts exactly the six approved points', () => {
    for (const p of [200, 250, 300, 350, 400, 450]) expect(isApprovedPrice(p)).toBe(true);
    for (const p of [0, 199, 225, 451, 500, 249.5]) expect(isApprovedPrice(p)).toBe(false);
  });

  it('accepts numeric strings and ".00" but rejects other decimals', () => {
    expect(isApprovedPrice('300')).toBe(true);
    expect(isApprovedPrice('300.00')).toBe(true);
    expect(isApprovedPrice('300.5')).toBe(false);
    expect(isApprovedPrice('abc')).toBe(false);
    expect(parseWholePrice('')).toBeNull();
    expect(parseWholePrice(null)).toBeNull();
  });

  it('explains rejections and returns null for valid prices', () => {
    expect(explainPriceError(250)).toBeNull();
    expect(explainPriceError(150)).toMatch(/below 200/);
    expect(explainPriceError(500)).toMatch(/above 450/);
    expect(explainPriceError(275)).toMatch(/approved prices/);
    expect(explainPriceError('2.5')).toMatch(/whole number/);
  });

  it('detects free courses', () => {
    expect(isFreeCourse({ price: '0.00', pricing_type: 'free' })).toBe(true);
    expect(isFreeCourse({ price: '250', pricing_type: 'one_time' })).toBe(false);
    expect(isFreeCourse({ price: '250', is_free: true })).toBe(true);
  });

  it('only returns usable quotes', () => {
    const q = { currency: 'USD', amount: '5.00', amount_minor: 500, available: true } as PriceQuote;
    const bad = { currency: 'SAR', amount: null, amount_minor: null, available: false } as PriceQuote;
    expect(usableQuote({ USD: q, SAR: bad }, 'USD')).toBe(q);
    expect(usableQuote({ USD: q, SAR: bad }, 'SAR')).toBeNull();
    expect(usableQuote(undefined, 'USD')).toBeNull();
  });
});
