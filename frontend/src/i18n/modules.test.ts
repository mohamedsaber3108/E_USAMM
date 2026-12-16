import { describe, it, expect } from 'vitest';
import en from './en.json';
import ar from './ar.json';
import { mergeModules, loadModules, moduleFiles } from './modules';

const fixEn = import.meta.glob('./modules/__fixtures__/*.en.json', { eager: true, import: 'default' }) as Record<string, Record<string, unknown>>;
const fixAr = import.meta.glob('./modules/__fixtures__/*.ar.json', { eager: true, import: 'default' }) as Record<string, Record<string, unknown>>;

describe('i18n side-file loader', () => {
  it('adds top-level keys from side files and keeps the base keys', () => {
    const out = mergeModules(en as Record<string, unknown>, fixEn, 'en');
    expect((out.sampleHelp as Record<string, string>).page).toBe('Sample page help.');
    expect(Object.keys(en).every((k) => k in out)).toBe(true);
  });

  it('merges the Arabic side file', () => {
    const out = mergeModules(ar as Record<string, unknown>, fixAr, 'ar');
    expect((out.sampleHelp as Record<string, string>).page).toContain('شرح');
  });

  it('throws on a top-level key that is already in the base file', () => {
    const firstKey = Object.keys(en)[0];
    expect(() => mergeModules(en as Record<string, unknown>, { './modules/x.en.json': { [firstKey]: {} } }, 'en')).toThrow(/duplicate top-level key/);
  });

  it('throws when two side files use the same top-level key', () => {
    expect(() =>
      mergeModules({}, { './modules/a.en.json': { same: { a: '1' } }, './modules/b.en.json': { same: { a: '2' } } }, 'en'),
    ).toThrow(/a\.en\.json/);
  });

  it('the real side files load without a duplicate', () => {
    expect(() => loadModules(en as Record<string, unknown>, ar as Record<string, unknown>)).not.toThrow();
    expect(Object.keys(moduleFiles.en).every((p) => !p.includes('__fixtures__'))).toBe(true);
  });
});
