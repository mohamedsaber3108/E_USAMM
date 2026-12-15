import { describe, it, expect } from 'vitest';
import en from '../i18n/modules/ar12a.en.json';
import ar from '../i18n/modules/ar12a.ar.json';
import { adminErrorMessage } from './adminErrors';

describe('adminErrorMessage', () => {
  it('shows English for a known code', () => {
    expect(adminErrorMessage({ code: 'common.not_found', detail: 'Not found.' }, 'en')).toBe('Not found.');
  });
  it('shows Arabic for a known code, including ar-EG', () => {
    expect(adminErrorMessage({ code: 'common.not_found', detail: 'Not found.' }, 'ar')).toBe('غير موجود.');
    expect(adminErrorMessage({ code: 'common.not_found' }, 'ar-EG')).toBe('غير موجود.');
  });
  it('falls back to detail, then error, then the given fallback', () => {
    expect(adminErrorMessage({ code: 'unknown.code', detail: 'Plain detail' }, 'ar')).toBe('Plain detail');
    expect(adminErrorMessage({ error: 'Plain error' }, 'ar')).toBe('Plain error');
    expect(adminErrorMessage(null, 'en', 'Try again')).toBe('Try again');
  });
});

describe('ar12a side files', () => {
  const enKeys = Object.keys(en.adminErrors).sort();
  const arKeys = Object.keys(ar.adminErrors).sort();
  it('have the same keys', () => {
    expect(arKeys).toEqual(enKeys);
  });
  it('have no empty text', () => {
    const all = [...Object.values(en.adminErrors), ...Object.values(ar.adminErrors)];
    expect(all.filter((v) => !v.trim())).toEqual([]);
  });
});
