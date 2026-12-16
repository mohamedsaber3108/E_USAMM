import { describe, it, expect } from 'vitest';
import { fmtNumber, fmtDate } from './formatAdmin';

describe('formatAdmin', () => {
  it('formats numbers with Western digits by default, also in Arabic', () => {
    expect(fmtNumber(1234.5, 'en')).toBe('1,234.5');
    expect(fmtNumber(1234, 'ar')).toMatch(/^1[,٬]234$/);
  });

  it('uses Arabic-Indic digits only when asked', () => {
    expect(fmtNumber(12, 'ar', { arabicNumerals: true })).toBe('١٢');
    expect(fmtNumber(12, 'en', { arabicNumerals: true })).toBe('12');
  });

  it('returns a dash for empty values', () => {
    expect(fmtNumber(null)).toBe('-');
    expect(fmtDate('not a date')).toBe('-');
    expect(fmtDate(undefined)).toBe('-');
  });

  it('shows dates in Africa/Cairo', () => {
    // 2026-12-31 22:30 UTC is already 1 January 2027 in Cairo (UTC+2).
    expect(fmtDate('2026-12-31T22:30:00Z', 'en')).toContain('Jan 1, 2027');
    expect(fmtDate('2026-12-31T22:30:00Z', 'en', { withTime: true })).toContain('12:30');
  });
});
