import { describe, it, expect } from 'vitest';
import { experienceReducer, initialExperienceState, isLastBeat, reachedEnd } from './experienceReducer';

const run = (total: number, ...actions: Parameters<typeof experienceReducer>[1][]) =>
  actions.reduce(experienceReducer, initialExperienceState(total));

describe('experienceReducer', () => {
  it('next advances and stops at the last beat', () => {
    const s = run(3, { type: 'next' }, { type: 'next' }, { type: 'next' });
    expect(s.index).toBe(2);
    expect(isLastBeat(s)).toBe(true);
    expect(reachedEnd(s)).toBe(true);
  });

  it('back at beat 0 is a no-op', () => {
    expect(run(3, { type: 'back' })).toEqual(initialExperienceState(3));
  });

  it('back keeps the furthest beat', () => {
    const s = run(4, { type: 'next' }, { type: 'next' }, { type: 'back' });
    expect([s.index, s.furthest]).toEqual([1, 2]);
  });

  it('goto goes back freely and forward only one beat past the furthest', () => {
    const s = run(5, { type: 'next' });
    expect(experienceReducer(s, { type: 'goto', index: 2 }).index).toBe(2);
    expect(experienceReducer(s, { type: 'goto', index: 3 })).toBe(s);
    expect(experienceReducer(s, { type: 'goto', index: 0 }).index).toBe(0);
  });

  it('replay returns to beat 0, counts, and keeps the furthest beat', () => {
    const s = run(3, { type: 'next' }, { type: 'next' }, { type: 'replay' });
    expect([s.index, s.furthest, s.replays]).toEqual([0, 2, 1]);
  });
});
