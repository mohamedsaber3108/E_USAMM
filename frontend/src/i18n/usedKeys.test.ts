import { describe, it, expect } from 'vitest';
import enBase from './en.json';
import arBase from './ar.json';
import { loadModules } from './modules';
import baseline from './usedKeys.baseline.json';

// Keys in side files (src/i18n/modules/*.json) count as present, as they do at runtime.
const { en, ar } = loadModules(enBase as Record<string, unknown>, arBase as Record<string, unknown>);

/**
 * P07-S2-T09: CI fails when code calls t('some.key') and the key is missing from en.json or ar.json.
 *
 * Scope (shortcut: static keys only): string literals passed straight to t(...). Keys built with
 * a template or a variable are not seen. Keys with a default text as second argument are still
 * checked, because the default is shown only in English.
 *
 * usedKeys.baseline.json lists keys already missing when this check was added. It can only
 * shrink: a key that is now present must be removed from it (second test), and a new missing
 * key fails the first test. Fix the key or the code, never add to the baseline.
 */

const sources = import.meta.glob(['../**/*.ts', '../**/*.tsx', '!../**/*.test.*', '!../**/__tests__/**'], {
  query: '?raw',
  import: 'default',
  eager: true,
}) as Record<string, string>;

type Tree = Record<string, unknown>;
const PLURAL = ['_zero', '_one', '_two', '_few', '_many', '_other'];

function has(tree: Tree, key: string): boolean {
  let node: unknown = tree;
  for (const part of key.split('.')) {
    if (node === null || typeof node !== 'object' || !(part in (node as Tree))) {
      // the last segment may be a plural base ("count" -> "count_one" / "count_other")
      return false;
    }
    node = (node as Tree)[part];
  }
  return true;
}

function present(tree: Tree, key: string): boolean {
  return has(tree, key) || PLURAL.some((s) => has(tree, `${key}${s}`));
}

const CALL = /(?<![\w$.])t\(\s*(['"`])([A-Za-z][\w-]*(?:\.[\w-]+)+)\1/g;
const usedKeys = new Set<string>();
for (const text of Object.values(sources)) {
  for (const m of text.matchAll(CALL)) usedKeys.add(m[2]);
}

const missingIn = (tree: Tree) => [...usedKeys].filter((k) => !present(tree, k)).sort();

describe('keys used in code exist in both languages', () => {
  it('finds the call sites (guards against a broken scan)', () => {
    expect(usedKeys.size).toBeGreaterThan(200);
  });

  it('no new key is missing from en.json', () => {
    expect(missingIn(en).filter((k) => !baseline.en.includes(k))).toEqual([]);
  });

  it('no new key is missing from ar.json', () => {
    expect(missingIn(ar).filter((k) => !baseline.ar.includes(k))).toEqual([]);
  });

  it('the baseline only lists keys that are still missing', () => {
    expect(baseline.en.filter((k) => present(en, k) || !usedKeys.has(k))).toEqual([]);
    expect(baseline.ar.filter((k) => present(ar, k) || !usedKeys.has(k))).toEqual([]);
  });

  it('landing.topics.viewAll is never shown as raw text', () => {
    // Not used in code today. If it is used, both languages must have it.
    if (usedKeys.has('landing.topics.viewAll')) {
      expect(present(en, 'landing.topics.viewAll')).toBe(true);
      expect(present(ar, 'landing.topics.viewAll')).toBe(true);
    }
  });
});
