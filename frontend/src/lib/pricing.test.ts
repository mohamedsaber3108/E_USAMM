import { describe, expect, it } from 'vitest';
import { surchargeError } from '@/components/admin-pricing/RatesTab';
import {
  formatQuote,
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

  it('formats server quotes as whole amounts without recalculating', () => {
    const usd = { currency: 'USD', amount: '7', amount_minor: 700, available: true } as PriceQuote;
    const sar = { currency: 'SAR', amount: '25', amount_minor: 2500, available: true } as PriceQuote;
    const sar2 = { currency: 'SAR', amount: '3.08', amount_minor: 308, available: true } as PriceQuote;
    expect(formatQuote(usd)).toBe('USD 7');
    expect(formatQuote(sar)).toBe('SAR 25');
    expect(formatQuote(sar2)).toBe('SAR 3.08');
    expect(formatQuote(usd, 'ar')).toBe('٧ دولار');
  });
});

describe('surcharge input validation', () => {
  it('mirrors the server rule (0..1000, max 2 decimals)', () => {
    for (const ok of ['0', '2', '2.5', '2.50', '1000']) expect(surchargeError(ok)).toBeNull();
    for (const bad of ['', '-1', 'abc', '1.234', '1,5']) expect(surchargeError(bad)).toBe('format');
    expect(surchargeError('1000.01')).toBe('max');
  });
});

describe('free-form pricing', () => {
  it('accepts any whole price >= 1 in free-form mode', () => {
    const freeFormError = (v: unknown) => {
      const n = parseWholePrice(v);
      if (n === null) return 'Price must be a whole number of EGP (no decimals).';
      if (n < 1) return 'Price must be at least 1 EGP.';
      return null;
    };
    
    expect(freeFormError(1)).toBeNull();
    expect(freeFormError(137)).toBeNull();
    expect(freeFormError(999)).toBeNull();
    expect(freeFormError(2000)).toBeNull();
    expect(freeFormError(10000)).toBeNull();
  });

  it('rejects zero and negative prices in free-form mode', () => {
    const freeFormError = (v: unknown) => {
      const n = parseWholePrice(v);
      if (n === null) return 'Price must be a whole number of EGP (no decimals).';
      if (n < 1) return 'Price must be at least 1 EGP.';
      return null;
    };
    
    expect(freeFormError(0)).toBe('Price must be at least 1 EGP.');
    expect(freeFormError(-100)).toBe('Price must be a whole number of EGP (no decimals).');
  });

  it('rejects fractional prices in free-form mode', () => {
    const freeFormError = (v: unknown) => {
      const n = parseWholePrice(v);
      if (n === null) return 'Price must be a whole number of EGP (no decimals).';
      if (n < 1) return 'Price must be at least 1 EGP.';
      return null;
    };
    
    expect(freeFormError(137.5)).toBe('Price must be a whole number of EGP (no decimals).');
    expect(freeFormError('2.50')).toBe('Price must be a whole number of EGP (no decimals).');
  });
});
