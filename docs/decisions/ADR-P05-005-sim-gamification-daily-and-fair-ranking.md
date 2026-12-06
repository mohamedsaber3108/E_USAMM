# ADR-P05-005: Simulation gamification, Daily Challenge and fair ranking

Status: proposed (default taken, owner may change). Date: 2026-12-05.

## Context

The pack lists 15 gamification items "on top of P03 systems (no parallel systems)". Decisions D7 (XP only for real learning evidence) and D11 (simulation leaderboards compare the same seed and difficulty only; relative view, opt-out). On main: `Badge`, `UserBadge`, `XPTransaction`, `Challenge`, `UserChallenge`, `GlobalChallenge`, `ChallengeParticipant`, `DailyStreak`, `WeeklyGoal`. A grep for "seed" and "difficulty" in gamification models and views finds nothing. `GlobalChallenge` and `Challenge` have a `daily` type. P03 (rules engine, `LearningEvent`) is not on main. Template `difficulty` exists on `SimulationTemplate` (a field per template); the v2 session has no difficulty field on the T5 branch.

## Decision

1. **No parallel XP system.** P05 emits one event shape, `sim.run.completed` (user, scenario, seed, difficulty, definition version, composite, evidence ids), through an adapter. The adapter writes nothing until P03 exists. No XP or badge in slice 1.
2. **Ranking** has its own model, `SimulationRunRank`, unique per (user, scenario, seed, difficulty, definition version). The rank value is the Performance Profile composite, not a raw KPI. Display: neighbours within 5, opt-out per user, hidden by default (owner input 5). A leaderboard query without all three keys is rejected.
3. **Daily Challenge**: one row per date (`DailyChallenge`), same seed for everyone, chosen by a management command from a pool of short or tutorial scenarios. Free tier always has it (pack A2b). Day boundary: Africa/Cairo (default taken).
4. **Difficulty** is stored on the session by P05 only after P04 defines difficulty profiles. Until then the only difficulty in slice 1 is `standard`, and the leaderboard key holds that value.
5. **Not in slice 1**: weekly challenge, tournaments, skill trees, career paths, boss challenges, team missions, unlockable tools, learning-agility badge. Each is named in the plan and needs P03 and P13B data.
6. **Anti-cheat basics**: the rank row is written by the server from the finished session; a client never posts a score. A run counts once per key; the best result is kept.

## Consequences

- Fair boards are possible from day one of the Daily Challenge, with a small data model.
- XP stays quiet until P03; this avoids rewarding clicks (D7).
- `SimulationRunRank` and `DailyChallenge` are add-only tables (T14; migration number from the Lead).
