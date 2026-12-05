# P03 Slice 1 Plan: Retention (FSRS), AI Companion, Gamification v2, Learner Analytics

Base: main 6ac52b4. Branch: eusam/docs-p03-plan. Docs only: no code, tests, migrations or dependencies were changed.

Method: read the pack files (01, 02, 07, P03) and the real code. Status docs were not trusted. Nothing was run: no tests, no Postgres, no browser. Read in full or in large part: `backend/api/gamification/{models,signals,views,leaderboard_view,urls}.py`, `backend/services/gamification_service.py` (first 260 lines), `backend/tasks/gamification_tasks.py` (to line 310), `backend/api/notifications/models.py`, `backend/tasks/notification_tasks.py` (streak and digest parts), `backend/api/ai_coach/{models,views,urls}.py`, `backend/api/ai_workspace/views.py` (chat, hint, evaluate), `backend/services/ai_budget.py` (names only), `backend/api/courses/views.py` (`CardActionView`), `backend/api/courses/models.py` (`CardAttempt`), `backend/api/admin_ai/flags.py`, `backend/api/analytics/models.py` (class list), `frontend/src/components/MasarCompanion.tsx` (state names and imports), `frontend/src/pages/LearningAnalytics.tsx` (headers). Read by name or grep only: `AIWorkspace.tsx`, `Leaderboard.tsx`, `Dashboard.tsx`, `Badges.tsx`, `challenge_views.py`, `ai_service.py` bodies other than `tutor_respond` and `evaluate_submission`.

Unmerged work was read with `git show` from `origin/eusam/feat-p02-concept-mastery` (the `api.learning` app and `ConceptMastery`) and the P02, P08, P13B, P10, P04, P07 plans on main. P13B and P06 approvals are not on main. `eusam/feat-p02-concept-mastery` is a stacked branch (it carries P06, P07, P15 and P04 files); only `backend/api/learning/` was used from it.

## 1. Facts that change the plan (code against pack)

| # | Pack says | Code says | Effect |
|---|---|---|---|
| 1 | `analytics.LearningEvent` is the foundation | No `LearningEvent` anywhere on main (grep). `analytics` has `UserActivity`, `CourseAnalytics`, `UserLearningStats`, `PlatformMetrics`. `ai_coach` has its own `UserLearningPattern`, `StudySession`, `SmartNudge`. | New model, additive. Home is `analytics` (ADR-P03-001). P04, P07 and P10 plans already wait for it. |
| 2 | FSRS review queue, `learning.ReviewItem` | No `fsrs` in `pyproject.toml` or code. No `learning` app on main. `ConceptMastery` and `api.learning` exist only on `eusam/feat-p02-concept-mastery` (migration 0001 there). | FSRS models go in `api.learning` after the P02 task 8 PR lands. Do not create a second `learning` app (ADR-P03-002). |
| 3 | "XP no longer awarded for reveals" | `CardActionView._reveal` gives no XP (verified). But `_complete` gives 10 XP for a knowledge card and 5 for a power card, and `user_answer` only has to be non-null (only quiz and action cards get extra checks). So a client call with any value earns XP. How the legacy player calls it was not read. There are also 4 more XP paths: `GamificationEngine`, `tasks/gamification_tasks.award_card_xp`, practice and simulation views. | The reveal rule is half true. Rules table must wrap all paths through one function (ADR-P03-003). |
| 4 | XP rules table `XPRule`, editable in admin | XP amounts are two hard-coded dicts: `XP_REWARDS` in `services/gamification_service.py` and `xp_map` inside `CardActionView._complete`. Streak milestone amounts sit in a third place (`tasks/gamification_tasks.update_daily_streak`). | One new table, old dicts stay as fallback. |
| 5 | Idempotent XP | `XPTransaction` has a unique key (user, source, source_type, source_id). `award_xp` is idempotent on it. But `update_streak` and `update_daily_streak` call `award_xp` with source `streak_7` etc. and no `source_id`, so the key is (user, `streak_7`, "", 0). A streak milestone pays once in a lifetime, and the second time a learner reaches day 7 pays 0. | Bug found. Fix inside the streak task (ADR-P03-005). |
| 6 | Streak = review streak, 1 freeze a week | Two streak stores: `gamification.DailyStreak` (updated by `tasks.update_daily_streak`) and `UserProfile.current_streak` (updated by `services.update_streak` and mirrored from `DailyStreak`). `CardActionView._complete` calls the service one, `DailyStreakUpdateView` calls the task one. `POST /gamification/streak/update/` extends the streak with no proof of learning. No freeze. Streak warning cron reads `profile.current_streak`. | Pick one reader (ADR-P03-005). Server proof for the update endpoint. |
| 7 | Leaderboard: relative, weekly leagues, opt-out | `LeaderboardView` ranks every user by `Sum(amount)` for all time, daily, weekly or monthly. It returns `user.id`, the email local part as `username`, and first name for every row. No opt-out field exists (grep in users models and gamification models). `badges_count` is `Sum("id")`, which adds badge row ids and is wrong. `level` is `total_xp // 100`, while `LEVEL_SYSTEM` uses 0, 500, 1500 and so on, so the page and the profile disagree. | Privacy and correctness fixes come first (ADR-P03-006). |
| 8 | AI companion: 4 modes, hint ladder, full solution after 2 failed attempts | `ai_workspace` has chat, hint, evaluate. `WorkspaceHintView` takes `level` from the client (1 to 3), so a learner can ask level 3 first. The hint prompt contains `card.details` as JSON, which holds `correctAnswer` for quiz cards. `WorkspaceChatView` and hint have no enrollment check and no `ai_budget` call. The system prompt only says "never give away answers". `ai_coach` `CoachChatView` has the cap (`ai_budget.for_user`). `TutorHelpView` takes `card_content` from the client body. `SubmissionEvaluationView` takes the rubric from the client body. | Companion rules must move server-side (ADR-P03-004). The answer leak in the hint prompt is a P1 follow-up. |
| 9 | `services/ai_context.py` is the context builder | `services/ai_context.py` already exists (course catalog and user progress for Masar chat, Redis cache). | New file `services/companion_context.py`. Do not edit `ai_context.py`. |
| 10 | Every call logged (`AIUsageLog` + LearningEvent) | `core.AIUsageLog` has no writer (grep). P08 ADR-P08-007 owns the writer. Counting today is `AIUsageDay` through `ai_budget`. | P03 adds only the LearningEvent `asked_ai` row. It does not write `AIUsageLog`. |
| 11 | Limits from `entitlements.consume()` and `ai.masar.*` | Neither exists on main. P13B plan seeds `ai.masar.messages_per_day` at 50 to match `AI_USER_DAILY_CALL_MAX`. | Slice 1 keeps `ai_budget`. One seam function `companion_quota.check(user)`; P13B swaps it later (ADR-P03-004). |
| 12 | Reminders for reviews with frequency caps | `NotificationPreference` stores `quiet_hours_start/end`, `digest_frequency` and per-type email toggles. No task reads `quiet_hours`. Streak warning emails run from cron `scheduled_streak_warnings` (daily 08:00), capped at 100 users per run, no per-user daily cap, no send log check. `EmailLog` exists. | A caps service is needed before any review reminder (ADR-P03-007). |
| 13 | Skill tree from `knowledge.Concept` + `ConceptMastery` | `Concept` exists. `@xyflow/react` is installed. No skill tree page. `ConceptMastery` is not on main (fact 2). | Slice 2, after P02 task 8. |
| 14 | Career ladder from `ProfessionProfile` / `careers` | `simulations.ProfessionProfile` and `CareerJourney` exist. `careers` has `CareerGoal`. `simulation-verified competencies` come from P04 (not on main). | Slice 2 or later. |
| 15 | Achievements as evidence rules | `Badge.criteria_type` is a fixed list of counters (courses, XP, streak, cards, level, simulation counts). `check_all_badges` loops over every active badge and runs one query per badge for every XP award. | Counters stay. Evidence rules are slice 2 (needs LearningEvent). |
| 16 | `discussions` app | No `discussions` app. `Card` type `discussion` exists. `XP_REWARDS` has keys `discussion_answer_accepted` and `first_discussion_post` that nothing awards. | Slice 3. Needs P06 moderation and P02 discussion cards. |
| 17 | Retention test 30 days after completion | No such job. `CourseEnrollment` completion time field not checked here. | Slice 2. Needs FSRS (T10 to T13). |
| 18 | Learner analytics page | `LearningAnalytics.tsx` already reads `learningAnalyticsApi` and `smartNudgeApi` (patterns, sessions, nudges). It has no concept, retention or competency data. | Extend later from LearningEvent and mastery aggregates. |
| 19 | Masar roles Guide / Tutor / Career Coach | Frontend `MasarCompanion.tsx` is a floating character with modes `minimized`, `faq`, `nudge`, `celebration`. It is not the chat. The chat is `AIWorkspace.tsx` (per card) and the coach page (`CoachChatView`). No role concept in code. | Role = a P13B feature value. Slice 1 stays with one default role. |

## 2. PART A classification

| Task | Status | Evidence |
|---|---|---|
| A1 `LearningEvent` model | MISSING | Fact 1. |
| A1 Emit from card attempts | PARTIAL | `CardAttempt` rows exist (`JourneyAttemptView`, `views_journey.py` line 101) and `CardProgress`. No event row. |
| A1 Emit from lesson, module completion | PARTIAL | `LessonProgress` and `ModuleProgress` are on main (`courses/models.py` lines 950 and 975). No event. |
| A1 Emit from reviews, companion, simulation | MISSING | No reviews. Companion has `WorkspaceSession` only. Simulation emit is P04/P05 (adapter later). |
| A1 No free text in events | MISSING | New rule; no model yet. |
| A2 FSRS dependency `py-fsrs` | MISSING | Fact 2. Needs an entry in `docs/decisions/DEPENDENCIES.md` (global rule 8). |
| A2 `ReviewItem`, `ReviewLog` | MISSING | Not in code. |
| A2 Items from takeaways, wrong answers, low mastery | MISSING | Takeaways need the P01 lesson model (on main); wrong answers need `CardAttempt.is_correct` (on main); low mastery needs `ConceptMastery` (not on main). |
| A2 `GET /review/today`, `POST /review/<id>/grade` | MISSING | Not in `urls.py` files. |
| A2 Today's Review UI | MISSING | Not in `Dashboard.tsx` by name. |
| A2 30-day retention challenge | MISSING | Fact 17. |
| A3 Hint ladder | PARTIAL | `WorkspaceHintView` has 3 levels in the prompt. Level comes from the client. No attempt rule. Leaks the key (fact 8). |
| A3 Explain mode | PARTIAL | `WorkspaceChatView` is a free chat. No mode field. |
| A3 Socratic coach | MISSING | Not in code. |
| A3 Grader | PARTIAL | `WorkspaceEvaluateView` scores 0 to 100 against the card. `SubmissionEvaluationView` uses a client rubric. `_update_progress` sets `is_correct = score >= 70`. No anchored rubric. |
| A3 Context builder with answer key server-only, mastery, last 3 attempts | MISSING | Chat builds context in `ai_workspace.templates.build_context_prompt` (not read in depth). |
| A3 Answers under 120 words, learner language | PARTIAL | Hint prompt says 2 to 3 sentences. Chat says 2 to 4 paragraphs and `max_tokens=1500`. Arabic is handled by language hint. |
| A3 Cap per user per day | PARTIAL | `CoachChatView` uses `ai_budget.for_user` (verified). `ai_workspace/views.py` does not (grep: only `ai_coach`, `admin_ai` use it). The branch `eusam/fix-ai-per-user-budget` is not merged. |
| A3 Hint use reduces XP, never blocks | MISSING | `CardAttempt.hint_level_used` exists (client-sent). XP map ignores it. |
| A4 XP rules table | MISSING | Fact 4. |
| A4 XP defaults per pack | PARTIAL | Reveal gives 0 (REAL). Knowledge click gives 10 (fact 3). Module and course XP exist in `XP_REWARDS`. |
| A4 Skill tree | MISSING | Fact 13. |
| A4 Career ladder | MISSING | Fact 14. |
| A4 Achievements as evidence | PARTIAL | `Badge`, `UserBadge`, 8 counter types, rarity, seed command for simulation badges. No evidence rules. |
| A4 Streak with freeze | PARTIAL | Streak REAL (twice). Freeze MISSING. Review streak MISSING. |
| A4 Daily and weekly challenges | PARTIAL | `Challenge`, `UserChallenge`, `GlobalChallenge` with recurrence and signals exist. Action types do not include review, seeded sim or boss. Progress counts by XP source mapping (`signals.py`). |
| A4 Leaderboard relative, league, opt-out | PARTIAL | Global list with periods REAL. Rest MISSING. Privacy problem (fact 7). |
| A4b Discussions | MISSING | Fact 16. |
| A5 Learner analytics page | PARTIAL | Fact 18. |
| Gate: review queue daily for pilot learners | MISSING | After T13 and T14. |
| Gate: skill tree and ladder render from real data | MISSING | Slice 2. |

## 3. Pack versus code conflicts and the rule taken

1. **Where `LearningEvent` lives.** Pack: `analytics`. ADR-P02-003 says P03 may put events beside FSRS in `api.learning`. Rule taken: `analytics` (app exists on main, no wait on the unmerged P02 branch). FSRS models go in `api.learning`.
2. **Two creators of `api.learning`.** P02 task 8 owns the app shell and `ConceptMastery`. Rule: no P03 task creates the app. Tasks T10 to T13 depend on that PR. If it slips, T10 may add only the app shell in the same shape and P02 task 8 rebases; the Lead decides before T10 starts.
3. **`services/ai_context.py` name clash.** New file `services/companion_context.py`. Existing file untouched.
4. **Companion limits.** Pack says never hard-code limits and call `entitlements.consume()`. P13B is not on main. Rule: reuse `ai_budget` (already atomic, fails closed). All new call sites go through `companion_quota.check(user)` so P13B swaps one function. No new number is invented. The daily 50 calls stay.
5. **AIUsageLog.** Pack A3 wants every call logged there. P08 owns the writer (ADR-P08-007). Rule: P03 emits the LearningEvent row and `hint_level_used`; it does not write `AIUsageLog`.
6. **XP reveal rule (D7) versus "Got it" click.** D7 says never XP for reveal. A knowledge card has nothing to retrieve, so XP for a click rewards clicking. Rule: under flag `gamification_v2` a knowledge, power or discussion card with no graded answer gives 0 XP. Existing XP rows are never changed. Legacy behaviour stays when the flag is off.
7. **Streak = review streak (D8) before reviews exist.** Rule: streak stays "any real learning event today" until T13 lands, then a review session counts as activity too. A pure review streak is the owner's call (section 6).
8. **Leaderboard "no absolute global list for beginners" (D11).** The page exists and is open to all signed-in users. Rule: first hide identifiers and add opt-out (T8). Relative window (T9) comes next. The absolute list stays for opted-in users until leagues exist; owner may switch it off.
9. **Flags.** Pack gives none. Global rule 1 asks for flags on behavioural change. Rule: flags live in the existing `admin_ai/flags.py` `MODULES` list (the only valid key list, ADR-P06-006): `learning_events` (default on, write-only), `review_queue` (default off), `gamification_v2` (default off), `companion_v2` (default off). The P06 evaluator is used when it lands.
10. **Pack says `learning.ReviewItem` has `source_type card|concept|takeaway|missed_question`.** Rule: use those four values and no other; one unique key (user, source_type, source_id) so seeding twice does nothing.
11. **XP for hints.** Pack: "hint usage reduces XP for that item but never blocks progress." Rule: a multiplier per hint level (default 1.0, 0.75, 0.5, 0.25), stored in `XPRule.conditions`, never below 0, never blocks. Numbers are "default taken, owner may change".

## 4. Ordered small tasks (each one branch, one PR, one day at most)

Flags default off unless stated. "Dep" names what must be on main first. Migration numbers come from the Lead; none is fixed here.

### Layer 1: model and migration

| # | Task | Files (new unless marked) | Migration | Tests | Dep |
|---|---|---|---|---|---|
| T1 | `LearningEvent` model and `services/learning_events.py` `emit()`. Fields per pack plus nullable `dedupe_key` (unique when set). `context` and `result` pass a validator that allows only ids, numbers, booleans and short enum strings; free text keys are refused. Flag `learning_events`. | edit `api/analytics/models.py`; new `services/learning_events.py`; new `api/analytics/tests_learning_events.py` | yes (number from the Lead) | free text refused; dedupe key makes the second emit a no-op; indexes exist; emit never raises into the caller | none |
| T3 | `XPRule` model (verb, conditions JSON, xp, active, order) and a seed command that writes today's amounts from `XP_REWARDS` and `xp_map`. No behaviour change yet. | edit `api/gamification/models.py`, `admin.py`; new `management/commands/seed_xp_rules.py` | yes (number from the Lead) | seed equals today's dicts; unique (verb, conditions hash); inactive rule ignored | none |
| T7 | Streak freeze fields on `DailyStreak` (`freezes_available`, `freeze_week_start`, `last_freeze_date`). Weekly refill rule in the service, not in cron. | edit `api/gamification/models.py` | yes (number from the Lead; nullable or defaulted) | one freeze a week, refill by week start, freeze does not add a day | T6 |
| T8a | `LeaderboardPreference` (user one-to-one, `opted_out`, `display_name` optional). | new model in `api/gamification/models.py` | yes (number from the Lead) | default is visible with a safe display name; opt-out row | none |
| T10 | `learning.ReviewItem` and `ReviewLog`, `py-fsrs` added to `pyproject.toml` and `uv.lock`, entry in `docs/decisions/DEPENDENCIES.md` (name, version, MIT, why, alternatives). | `api/learning/models.py` (edit), `pyproject.toml`, `uv.lock`, docs | yes (number from the Lead) | unique (user, source_type, source_id); due index; log row per grade | P02 task 8 PR (learning app) merged; owner OK on the new dependency |

### Layer 2: services and API

| # | Task | Files | Migration | Tests | Dep |
|---|---|---|---|---|---|
| T2 | Emit `LearningEvent` after a graded card attempt (`JourneyAttemptView`), after the legacy `CardActionView._complete`, and after lesson and module completion. Verbs `attempted`, `answered`, `completed`. Context holds ids only. | edit `courses/views_journey.py`, `courses/views.py`; edit the progress completion code for `LessonProgress` and `ModuleProgress` (find callers first) | no | row per attempt; no answer text stored; a failing emit does not fail the attempt; query count unchanged by more than 1 | T1 |
| T4 | One XP entry point `xp_for_event(user, verb, ctx)` that looks up `XPRule`, falls back to the old dicts, applies the hint multiplier, then calls `GamificationService.award_xp`. `CardActionView._complete` and `tasks.award_card_xp` call it. Under flag `gamification_v2`: no XP for knowledge, power and discussion clicks. | new `services/xp_rules.py`; edit `courses/views.py`, `tasks/gamification_tasks.py`; new tests | no | flag off equals today; flag on gives 0 for a knowledge click; hint level 2 gives the multiplier; idempotency unchanged | T3 |
| T5 | Admin API for `XPRule` (list, create, update, deactivate; no delete). Permission and an audit row on each write. Range check (0 to 1000 XP). | new `api/gamification/admin_views.py`, urls | no | permission 403; audit row; out-of-range 400; deactivate keeps the row | T3; P06 permission class (use the existing staff check until P06 merges) |
| T6 | Streak single source. `streak_service.touch(user, activity_date)` updates `DailyStreak` and mirrors to `UserProfile`. Both old entry points call it. `POST /gamification/streak/update/` counts only when a `LearningEvent` or `CardProgress` exists for today. Milestone XP gets `source_id` = the milestone number plus a `streak_cycle` so a second cycle pays (fact 5). | new `services/streak_service.py`; edit `services/gamification_service.py` (`update_streak`), `tasks/gamification_tasks.py`, `gamification/views.py` | no | two paths give the same number; the endpoint without activity gives 400; day 7 pays once per cycle; timezone day is one rule | T1 (for the proof), flag `gamification_v2` |
| T8 | Leaderboard fixes. Output drops `id` and the email local part; shows `display_name` or first name only. Skips opted-out users. `badges_count` uses `Count`. `level` uses `LEVEL_SYSTEM`. `GET`/`PUT /gamification/leaderboard/preference/`. Cache key includes the opt-out version. | edit `gamification/leaderboard_view.py`, `urls.py`; new serializer | no | no email text in the response; opted-out user absent from list and neighbour list; count is right with 3 badges; own rank still shown | T8a |
| T9 | `GET /gamification/leaderboard/nearby/` (5 above, 5 below the caller, same period). Only users not opted out. | edit `leaderboard_view.py`, `urls.py` | no | window at rank 1 and at the last rank; ties stable by user id | T8 |
| T11 | `services/fsrs_scheduler.py`: wraps `fsrs` (`new_item`, `review(item, rating, now)`), maps Again/Hard/Good/Easy, stores state as JSON, never calls the clock itself (time passed in). | new `services/fsrs_scheduler.py`, tests | no | fixed times give fixed due dates; rating order; round trip of state JSON; unknown rating refused | T10 |
| T12 | Review seeding: from lesson key takeaways, wrong graded attempts, and concepts with `p_mastery` below a setting. Idempotent. Called after a graded attempt and after lesson completion. Flag `review_queue`. | new `services/review_seeding.py`; edit `courses/views_journey.py` (one call) | no | twice gives one row; correct attempt makes none; low mastery makes a concept item; flag off makes none | T10, T11, T2; P02 task 4 and 8 |
| T13 | Review API: `GET /api/v1/review/today` (max N from a setting, default 10, interleaved across courses, enrolled courses only) and `POST /api/v1/review/<id>/grade`. Emits `reviewed`. A review session counts for the streak. Throttle. | new `api/learning/views.py`, `urls.py`, `serializers.py`; edit root `urls` | no | owner only (404 for another user's item); over-cap request limited; interleave order; grade updates `due_at` and writes `ReviewLog`; suspended skipped | T11, T12, T6 |
| T15 | `services/companion_context.py` `build(user, card)`: current card, objective, concept, answer key (kept in a field that never reaches the client and is stripped from the prompt unless the mode needs it), mastery if present, last 3 attempts. Course-scoped only. Pure function plus one query set. | new `services/companion_context.py`, tests | no | answer key not in the public payload; other course card refused; N+1 count bounded | T2 (attempts), P02 task 8 optional |
| T16 | Hint ladder on the server. `WorkspaceHintView` ignores the client `level`; the server picks the next level from the learner's hint count on this card; level 3 and "worked step" only after 2 failed attempts; no answer key in the prompt; enrollment check; `companion_quota.check`. Flag `companion_v2`. | edit `ai_workspace/views.py`, `ai_workspace/templates.py`; new `services/companion_quota.py` | no | level 3 first request gives level 1; after 2 wrong attempts level 3 allowed; key text never in prompt (assert on the built prompt); not enrolled gives 403; cap reached gives 429 | T15; the answer leak PR from P02 task 15 is not required |
| T17 | Companion logging and XP link. Emit `asked_ai` and `hinted` events with ids only; set `CardAttempt.hint_level_used` from the server count (not from the client); the hint multiplier in T4 reads it. Never writes `AIUsageLog` (P08). | edit `ai_workspace/views.py`, `courses/views_journey.py` | no | event has no message text; client-sent `hint_level_used` is ignored when the server has a count | T4, T16 |

### Layer 3: frontend

| # | Task | Files | Migration | Tests | Dep |
|---|---|---|---|---|---|
| T14 | "Today's Review" card on `Dashboard.tsx`: due count, start, flashcard mode (reveal then Again/Hard/Good/Easy), completion summary, empty state. EN and AR strings, RTL check. Hidden when flag off. | new `components/review/ReviewSession.tsx`, `TodayReviewCard.tsx`; edit `pages/Dashboard.tsx`, `api/index.ts`, `i18n/en.json`, `ar.json` | no | vitest: render, grade call, keyboard, empty and error states; RTL class guard | T13 |
| T18 | Leaderboard page: opt-out switch, "around you" view, no ids. Strings in both languages. | edit `pages/Leaderboard.tsx`, `api/index.ts`, i18n | no | vitest: opt-out call, nearby list renders; Arabic snapshot | T8, T9 |
| T19 | Companion hint button reads the server level and shows "hint 2 of 3" and the attempt rule text; no client level sent. | edit `components/AIWorkspace.tsx`, i18n | no | vitest: level not sent; locked state text | T16 |

### Layer 4: admin

| # | Task | Files | Migration | Tests | Dep |
|---|---|---|---|---|---|
| T20 | Admin page "XP rules": table, edit XP and conditions, activate or deactivate, preview of the amount for a sample event. Extends `AdminChallenges` area nav; no new framework. | new `pages/AdminXpRules.tsx`; edit admin nav config, `api/index.ts`, i18n | no | vitest: list, edit, validation error; permission hidden for non-staff | T5 |

### Layer 5: tests that guard the whole slice

| # | Task | Files | Migration | Tests | Dep |
|---|---|---|---|---|---|
| T21 | Regression pack: existing `gamification` and `ai_coach` tests pass unchanged with all flags off; one end-to-end test (attempt, event, XP, review item, review grade) with flags on. | new `api/learning/tests_slice1_flow.py` | no | the flow test itself | T2, T4, T12, T13 |

Recommended order for the Lead: T1, T3, T2, T4, T6, T8a, T8, T5, T9, T16 first (none needs the P02 `learning` app), then T10, T11, T12, T13, T14 after P02 task 8 lands, then T17, T7, T15, T18 to T21.

Slice 2 and later (named, not planned in detail): skill tree page (React Flow) and API, career ladder, achievements as evidence rules, challenge types for daily review and seeded simulation, weekly leagues model, 30-day retention test, learner analytics extension, discussions app and moderation queue, AI helper in threads, team missions. See ADR-P03-007 for the Part B items.

ADRs (same folder): ADR-P03-001 learning event model and emit rules, 002 FSRS dependency and review models, 003 XP rules over the existing service, 004 companion rules on the server, 005 streak single source and freeze, 006 leaderboard privacy and league plan, 007 reminders, caps and Part B items.

## 5. What will not change

- No existing model, field, endpoint or route is removed. `Badge`, `UserBadge`, `XPTransaction`, `Challenge`, `GlobalChallenge`, `DailyStreak`, `WeeklyGoal`, `NotificationPreference`, `EmailLog`, `CoachSession`, `TutorSession`, `WorkspaceSession` stay.
- `XPTransaction` rows are never rewritten or deleted. Past XP stays. The unique key stays.
- `GamificationService.award_xp` keeps its signature and its idempotency. New code calls it.
- `XP_REWARDS` and `xp_map` stay as the fallback when no rule exists.
- `ai_budget` (1500 a day for all, 50 per user) stays and is not raised or lowered. No new limit number is invented.
- `services/ai_context.py`, `CoachChatView` and `MasarCompanion.tsx` are not edited in slice 1.
- Course player behaviour and the card unlock policy (P01) stay.
- `PAYMENTS_ENABLED` is not touched. No pricing or checkout change. No real e-mail is sent by any slice 1 task (T13 and T14 add no reminder).
- No deploy, no data migration of old XP or streaks, no change to level thresholds.
- AI content stays draft. No secret values in code, docs or env files.

## 6. Owner inputs

| # | Input | Status |
|---|---|---|
| 1 | New dependency `py-fsrs` (MIT) | Needs a yes before T10. Pack D8 already names it. Default taken: yes. |
| 2 | Daily review cap N and the 5 to 10 minute target | Default taken: 10 items a day, owner may change. |
| 3 | Hint XP multipliers (1.0, 0.75, 0.5, 0.25) | Default taken, owner may change. |
| 4 | XP numbers per verb (module, lesson mastered, review session, artifact) | Default taken: today's `XP_REWARDS` values; new verbs set to the nearest existing value. Real values need the owner. |
| 5 | Streak: pure review streak, or any learning activity | Default taken: any real learning event or review (fact 6 and conflict 7). |
| 6 | Streak freeze: 1 per week, refill on Monday | From the pack. Week start day: default Monday (matches `WeeklyGoal`). |
| 7 | Leaderboard: keep the absolute list for opted-in users until leagues exist, or hide it now | Default taken: keep, no identifiers, opt-out on. |
| 8 | Show real first name by default, or a display name the learner picks | Default taken: first name only until the learner sets a display name. Needs a privacy review by the legal owner. Legal text is a hard stop; none is written here. |
| 9 | Reminder channels (e-mail, in-app) and daily cap | See ADR-P03-007. Default: in-app first, e-mail at most 1 a day. |
| 10 | Masar as narrator of the journey (Part B 3) | Open. Recommendation in ADR-P03-007: motivational copy only, no fake urgency. |
| 11 | Companion role (Guide, Tutor, Career Coach) per package | Waits on P13B and P13A values. Slice 1 uses one default role. |
| 12 | Age and consent rule for leaderboards and AI chat logs (minors) | Open. Needs legal. Not decided here. |

## 7. Not checked

Tests, migrations, Postgres, browser, `ai_workspace/templates.py` (`build_context_prompt` body), `AIWorkspace.tsx`, `Leaderboard.tsx`, `Dashboard.tsx` bodies, `challenge_views.py`, `AdminChallenges.tsx`, the code that sets `CourseEnrollment` completion (needed for the 30-day retention test), `tasks/notification_tasks.py` send paths beyond the streak and digest scans, and whether `UserProfile` has a time zone. P13B and P06 approvals were read from plans only (not on main). The `ConceptMastery` rule was read from the branch, not run. Whether `check_all_badges` is slow at scale was not measured (it runs one query per active badge on every XP award).

Risks: T1, T3, T7, T8a and T10 add migrations; each needs an up/down/up check on Postgres before merge. T6 changes how streaks are counted: run a read-only count of users whose `DailyStreak` and `UserProfile` streak differ on staging before the flag turns on. T4 changes XP for knowledge clicks: flag off by default, owner decides when to turn on. The answer-key leak in the hint prompt (fact 8) is live today and is a P1 row for REMAINING.md; T16 fixes it behind a flag, so a one-line prompt change that drops `correctAnswer` from `card.details` may be worth shipping first as its own PR.
