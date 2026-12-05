# ADR-P03-005: Streak single source and weekly freeze

Status: proposed. Phase P03 (A4, decision D8). Default taken, owner may change.

## Context
Verified on main:
- Two stores: `gamification.DailyStreak` (updated by `tasks.gamification_tasks.update_daily_streak`) and `UserProfile.current_streak`, `longest_streak`, `last_activity_date` (updated by `GamificationService.update_streak`). The task copies its values to the profile; the service does not write `DailyStreak`.
- `CardActionView._complete` calls the service. `POST /gamification/streak/update/` calls the task. The streak warning cron (`scheduled_streak_warnings`) reads `profile.current_streak`; `check_streak_warnings` in the tasks file reads `DailyStreak`. Two different readers.
- Both paths award milestone XP through `award_xp` with source `streak_7`, `streak_14`... and no `source_id`. The unique key (user, source, "", 0) means a milestone pays once in a lifetime. After a break, reaching day 7 again pays 0.
- `DailyStreakUpdateView` extends the streak for any signed-in user with no proof of activity. A script can raise a streak (and the milestone XP, once) by calling it once a day.
- The service uses `date.today()` (server local date); the model method uses `timezone.now().date()` (UTC date). `TIME_ZONE` is Africa/Cairo (P13B plan fact 6). Near midnight the two can disagree.
- D8: streak = review streak, 1 freeze a week.

## Options
1. One `streak_service.touch(user, activity_date)`; `DailyStreak` is the store; the profile fields are a mirror. Both old entry points call it.
2. Keep both and sync. Already what the task does; it still has two day rules.
3. Move to the profile only. Loses the existing `DailyStreak` rows and its API.

## Decision
Option 1.
- One day rule: the learner's day in Africa/Cairo until a per-user time zone exists (owner input). One helper returns the date.
- `touch` is called by: card completion, lesson completion, review session completion (after T13). The update endpoint calls it only when a `LearningEvent` or `CardProgress` row exists for that day; otherwise it returns 400 and does not extend.
- Milestone XP uses `source_id` = milestone number times 1000 plus a `streak_cycle` counter (number of times the streak was reset to 1), so a second cycle pays. Existing rows are untouched. Amounts stay as today (50, 100, 250, 500, 1000).
- Freeze: `freezes_available` (max 1), refilled when the week changes (Monday start, same as `WeeklyGoal`). A missed single day uses a freeze automatically; the streak does not grow that day. Two missed days break the streak. Freeze use is visible in the API.
- Under flag `gamification_v2`. Off equals today.
- Warnings: one reader (`DailyStreak`), later task (ADR-P03-007).

## Consequences
- Streak numbers can change for some users when the flag turns on (day rule). Before that, run a read-only count on staging of users whose two stores differ.
- Migration for freeze fields is additive with defaults.
- "Pure review streak" (D8 text) is the owner's call; default is any real learning event or review.
