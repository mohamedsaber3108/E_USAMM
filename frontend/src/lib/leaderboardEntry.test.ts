import { describe, it, expect } from 'vitest';
import { entryDisplayName, isSelfEntry } from './leaderboardEntry';
import type { LeaderboardEntry } from '@/api';

const base = {
  rank: 3,
  total_xp: 10,
  current_level: 1,
  level_title: 'Level 1',
  badges_count: 0,
  courses_completed: 0,
};

describe('leaderboard entry privacy helpers', () => {
  it('shows the display name', () => {
    const e: LeaderboardEntry = { ...base, user: { display_name: 'Alice', username: 'Alice' } };
    expect(entryDisplayName(e)).toBe('Alice');
  });

  it('keeps the server fallback name (EN and AR)', () => {
    const en: LeaderboardEntry = { ...base, user: { display_name: 'Learner #3' } };
    const ar: LeaderboardEntry = { ...base, user: { display_name: 'متعلم رقم 3' } };
    expect(entryDisplayName(en)).toBe('Learner #3');
    expect(entryDisplayName(ar)).toBe('متعلم رقم 3');
  });

  it('never invents an email-like name', () => {
    const e: LeaderboardEntry = { ...base, user: {} };
    expect(entryDisplayName(e)).toBe('#3');
  });

  it('marks own row from is_self, not from an id', () => {
    expect(isSelfEntry({ ...base, user: {}, is_self: true })).toBe(true);
    expect(isSelfEntry({ ...base, user: {} })).toBe(false);
  });
});
