import { describe, it, expect } from 'vitest';
import { contrastText, contrastRatio } from './contrastText';

describe('contrastText', () => {
  it('uses white on dark and black on light colours', () => {
    expect(contrastText('#0a3835')).toBe('#ffffff');
    expect(contrastText('#1d4ed8')).toBe('#ffffff');
    expect(contrastText('#fde047')).toBe('#000000');
    expect(contrastText('#10b981')).toBe('#000000');
    expect(contrastText('#fff')).toBe('#000000');
  });

  it('falls back to white for invalid input', () => {
    expect(contrastText('not-a-colour')).toBe('#ffffff');
    expect(contrastText('')).toBe('#ffffff');
  });

  it('reaches 4.5:1 for a spread of brand-like colours', () => {
    const samples = ['#3b82f6', '#ef4444', '#f59e0b', '#10b981', '#8b5cf6', '#06b6d4', '#ec4899', '#22c55e', '#64748b', '#0d9488', '#111827', '#e5e7eb'];
    for (const bg of samples) {
      expect(contrastRatio(bg, contrastText(bg))).toBeGreaterThanOrEqual(4.5);
    }
  });

  it('matches the known black/white ratio of 21', () => {
    expect(contrastRatio('#000000', '#ffffff')).toBeCloseTo(21, 5);
  });
});
