# ADR-P03-006: Leaderboard privacy, opt-out and league plan

Status: proposed. Phase P03 (A4, decision D11). Default taken, owner may change.

## Context
Verified in `gamification/leaderboard_view.py`:
- Any signed-in user can list up to `limit` users (query param, no upper bound seen) ranked by `Sum(XPTransaction.amount)` for all time, daily, weekly or monthly.
- Each row has `user.id`, `username` (the part of the e-mail before `@`), `first_name`, XP, level and badge count.
- `badges_count` is `Sum("id")` of `UserBadge`. This adds row ids, not a count.
- `level = total_xp // 100`. `LEVEL_SYSTEM` in the service uses thresholds 0, 500, 1500 and so on. The two disagree.
- The cache key is `leaderboard:<period>:<limit>`; no opt-out can be honoured because none exists.
D11: relative (±5), weekly leagues, opt-out; simulation boards compare the same seed and difficulty only; no absolute global list for beginners.

## Options
1. Fix privacy and correctness first (T8), add the neighbour view (T9), and plan leagues for slice 2.
2. Hide the page until leagues exist. Removes a working feature.
3. Build leagues first. Leaves the e-mail part exposed meanwhile.

## Decision
Option 1.
- `LeaderboardPreference(user, opted_out, display_name)`. Default: visible. Opted-out users are absent from every list and from other users' ranks. The learner still sees their own rank.
- Output: no user id, no e-mail text. Name shown is `display_name`, else first name, else "Learner". (Input 8 in the plan: needs a legal and privacy review.)
- `limit` is capped (default 100, max 100).
- `badges_count` uses `Count`. `level` comes from `LEVEL_SYSTEM`, one function shared with the profile.
- Neighbour view: 5 above and 5 below the caller in the same period; tie order by user id; only non-opted-out users.
- Cache: key includes a version number that changes on any preference save, so an opt-out shows within the cache time at most; the neighbour view is not cached.
- Slice 2 (not built now): `League` and `LeagueMembership` (weekly, groups of about 30 by recent XP band, promotion and relegation), simulation boards keyed by (scenario seed, difficulty) after P04/P05. The weekly reset runs as an rq job.
- Anti-gaming for boards (Part B 4) is in ADR-P03-007.

## Consequences
- A learner who was visible with an e-mail based name now sees a different label. The label change is visible; announce it in the release note.
- Minors: unknown. The age and consent rule is an open owner input; no default is invented.
- Existing front end (`Leaderboard.tsx`) reads `user.username` and `user.id`. It must change in the same release as T8 (T18) or the page breaks. Order: backend keeps `username` as the safe display name for one release, then drops `id`.
