import { describe, it, expect } from 'vitest';
import { getCardRenderer } from './registry';
import McqCard from './McqCard';
import DefaultCard from './DefaultCard';

describe('card registry', () => {
  it('returns the mcq renderer for quiz:mcq', () => {
    expect(getCardRenderer('quiz', 'mcq')).toBe(McqCard);
  });
  it('falls back to the family default for a blank or unknown variant', () => {
    expect(getCardRenderer('quiz', '')).toBe(McqCard);
    expect(getCardRenderer('quiz', null)).toBe(McqCard);
    expect(getCardRenderer('quiz', 'not_a_variant')).toBe(McqCard);
  });
  it('uses the generic renderer for other families', () => {
    expect(getCardRenderer('knowledge', 'worked_example')).toBe(DefaultCard);
    expect(getCardRenderer('action')).toBe(DefaultCard);
    expect(getCardRenderer('unknown_type', 'x')).toBe(DefaultCard);
  });
});
