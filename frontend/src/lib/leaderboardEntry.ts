import type { LeaderboardEntry } from '@/api';

/** Name shown for a leaderboard row. Display name only: never an id or an email. */
export function entryDisplayName(entry: LeaderboardEntry): string {
  return entry.user.display_name || entry.user.username || `#${entry.rank}`;
}

/** The server marks the signed-in learner's own row; other users' ids are not sent. */
export function isSelfEntry(entry: LeaderboardEntry): boolean {
  return entry.is_self === true;
}
