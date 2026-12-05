import { describe, it, expect } from 'vitest';
import en from './en.json';
import ar from './ar.json';
import i18n from './index';

type Flat = Record<string, unknown>;

function flatten(obj: unknown, prefix = '', out: Flat = {}): Flat {
  if (obj !== null && typeof obj === 'object' && !Array.isArray(obj)) {
    for (const [k, v] of Object.entries(obj as Record<string, unknown>)) {
      flatten(v, prefix ? `${prefix}.${k}` : k, out);
    }
  } else if (Array.isArray(obj)) {
    obj.forEach((v, i) => flatten(v, `${prefix}[${i}]`, out));
  } else {
    out[prefix] = obj;
  }
  return out;
}

const enFlat = flatten(en);
const arFlat = flatten(ar);
const placeholders = (s: unknown) =>
  typeof s === 'string' ? (s.match(/\{\{\s*[\w.]+\s*\}\}/g) ?? []).map((p) => p.replace(/\s/g, '')).sort() : [];

describe('i18n parity en/ar', () => {
  it('every en key exists in ar', () => {
    expect(Object.keys(enFlat).filter((k) => !(k in arFlat))).toEqual([]);
  });
  it('every ar key exists in en (Arabic-only CLDR plural forms allowed)', () => {
    // Arabic has zero/two/few/many plural forms; English only one/other.
    const arOnlyPlural = /_(zero|two|few|many)$/;
    const missing = Object.keys(arFlat).filter((k) => {
      if (k in enFlat) return false;
      return !(arOnlyPlural.test(k) && `${k.replace(arOnlyPlural, '')}_other` in enFlat);
    });
    expect(missing).toEqual([]);
  });
  it('no empty string values', () => {
    const empty = (f: Flat) => Object.keys(f).filter((k) => typeof f[k] === 'string' && (f[k] as string).trim() === '');
    expect({ en: empty(enFlat), ar: empty(arFlat) }).toEqual({ en: [], ar: [] });
  });
  it('interpolation placeholders match', () => {
    // Arabic singular (_one) may spell out "one" instead of using {{count}}.
    const bad = Object.keys(enFlat).filter(
      (k) => k in arFlat && !(k.endsWith('_one') && placeholders(arFlat[k]).length === 0) && JSON.stringify(placeholders(enFlat[k])) !== JSON.stringify(placeholders(arFlat[k])),
    );
    expect(bad).toEqual([]);
  });
});

describe('RTL smoke', () => {
  it('language ar sets dir=rtl, en sets ltr', async () => {
    await i18n.changeLanguage('ar');
    expect(document.documentElement.dir).toBe('rtl');
    expect(document.documentElement.lang).toBe('ar');
    await i18n.changeLanguage('en');
    expect(document.documentElement.dir).toBe('ltr');
  });
});
