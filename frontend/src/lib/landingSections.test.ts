import { describe, it, expect } from 'vitest';
import { resolveLandingLayout, LANDING_SECTION_KEYS } from './landingSections';

const row = (key: string, position: number, visible = true) => ({
  key, position, visible, title_en: '', title_ar: '', cta_url: '',
});

describe('resolveLandingLayout', () => {
  it('gives the static layout when there are no rows', () => {
    for (const rows of [undefined, [], null as never]) {
      const l = resolveLandingLayout(rows);
      expect(l.hidden.size).toBe(0);
      const sorted = [...LANDING_SECTION_KEYS].sort((a, b) => l.order[a] - l.order[b]);
      expect(sorted).toEqual([...LANDING_SECTION_KEYS]);
    }
  });

  it('reorders and hides from rows, ignores unknown keys, never hides the hero', () => {
    const l = resolveLandingLayout([row('final_cta', 5), row('stats', 99, false), row('hero', 1, false), row('bogus', 2, false)]);
    expect(l.order.final_cta).toBe(5);
    expect(l.order.stats).toBe(99);
    expect([...l.hidden]).toEqual(['stats']);
    expect('bogus' in l.order).toBe(false);
  });

  it('puts sections with no slot after the slotted ones, never above the hero', () => {
    const l = resolveLandingLayout([row('hero', 100), row('stats', 110)]);
    expect(l.order.hero).toBe(100);
    const rest = LANDING_SECTION_KEYS.filter((k) => k !== 'hero' && k !== 'stats');
    for (const k of rest) expect(l.order[k]).toBeGreaterThan(l.order.stats);
    const sorted = [...LANDING_SECTION_KEYS].sort((a, b) => l.order[a] - l.order[b]);
    expect(sorted[0]).toBe('hero');
  });

  it('keeps the hero first when the hero row has no slot', () => {
    const l = resolveLandingLayout([{ key: 'hero', visible: false } as never, row('stats', 5)]);
    const sorted = [...LANDING_SECTION_KEYS].sort((a, b) => l.order[a] - l.order[b]);
    expect(sorted[0]).toBe('hero');
  });
});
