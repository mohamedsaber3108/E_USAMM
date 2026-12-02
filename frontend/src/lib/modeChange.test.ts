import { describe, it, expect } from 'vitest';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import { modeChangeNotice, readAndRememberMode } from './modeChange';

function memoryStore(): Storage {
  const m = new Map<string, string>();
  return {
    getItem: (k) => (m.has(k) ? m.get(k)! : null),
    setItem: (k, v) => void m.set(k, String(v)),
    removeItem: (k) => void m.delete(k),
    clear: () => m.clear(),
    key: (i) => [...m.keys()][i] ?? null,
    get length() { return m.size; },
  };
}

describe('mode change notice (O19-3.2b)', () => {
  it('no notice on a first visit or when the mode is the same', () => {
    const s = memoryStore();
    expect(modeChangeNotice(readAndRememberMode(1, 'browse', s), 'browse')).toBeNull();
    expect(modeChangeNotice(readAndRememberMode(1, 'browse', s), 'browse')).toBeNull();
  });

  it('a notice once after the course switched, per course', () => {
    const s = memoryStore();
    readAndRememberMode(1, 'browse', s);
    readAndRememberMode(2, 'guided', s);
    expect(modeChangeNotice(readAndRememberMode(1, 'guided', s), 'guided')).toBe('nowGuided');
    expect(modeChangeNotice(readAndRememberMode(1, 'guided', s), 'guided')).toBeNull();
    expect(modeChangeNotice(readAndRememberMode(2, 'browse', s), 'browse')).toBe('nowBrowse');
  });

  it('blocked storage gives no notice and does not throw', () => {
    const broken = { ...memoryStore(), getItem: () => { throw new Error('blocked'); } } as Storage;
    expect(readAndRememberMode(1, 'guided', broken)).toBeNull();
    expect(readAndRememberMode(1, 'guided', null)).toBeNull();
    const noWrite = { ...memoryStore(), setItem: () => { throw new Error('full'); } } as Storage;
    expect(readAndRememberMode(1, 'guided', noWrite)).toBeNull();
  });

  it('a bad stored value counts as a first visit', () => {
    const s = memoryStore();
    s.setItem('usam.courseMode.9', 'strange');
    expect(readAndRememberMode(9, 'guided', s)).toBeNull();
  });

  it('has the notice text in English and Arabic', () => {
    for (const lang of [en, ar] as unknown as { player: { guided: Record<string, string> } }[]) {
      for (const k of ['nowGuided', 'nowBrowse', 'dismiss']) expect(lang.player.guided[k]).toBeTruthy();
    }
  });
});
