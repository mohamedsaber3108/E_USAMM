# ADR-P03-007: Reminder caps and the PART B items

Status: proposed. Phase P03 (PART B 1 to 4). Default taken, owner may change. Not built in slice 1.

## Context
Verified:
- `NotificationPreference` has per-type e-mail and push toggles, `quiet_hours_start/end`, `digest_enabled` and `digest_frequency`. No task reads the quiet hours (grep: only models, serializers, views, admin).
- `scheduled_streak_warnings` runs daily at 08:00 (django-crontab), takes up to 100 users per run, and queues `send_streak_reminder` for each. `PlatformSettings.email_automation_enabled` is a global switch. `EmailLog` records sends.
- Two streak warning functions exist and read different stores (ADR-P03-005).
- No cap per user per day or per week. No check of `EmailLog` before queuing.
- E-mail goes through Gmail OAuth or SES (global rules). Brevo must not return.

## Part B 1: Reminder strategy for reviews
Decision (default taken):
- In-app first: due count on the Dashboard card (T14) and the notification inbox. E-mail only when the learner has `email_reminders` on.
- Caps, enforced in one `services/reminder_policy.py` that every reminder calls: at most 1 e-mail a day, 3 a week, per learner, across all types (streak, review, digest, re-engagement). Count from `EmailLog`.
- Quiet hours are honoured (they are stored today and ignored).
- No reminder when nothing is due, and none when the learner was active in the last 12 hours.
- After 3 unopened reminders in a row, stop for 14 days (uses `EmailLog.opened_at`).
- Copy is plain: what is due and how long it takes. No fake urgency, no loss wording.
- Build as slice 2 task: policy service first (with tests), then the review reminder job. Frequency numbers are owner inputs.

## Part B 2: Team missions
Recommendation: async missions for cohorts (P10). A mission has 3 to 5 role-based steps, each owned by one member. Credit is per member from their own evidence (a `LearningEvent` they caused), not from the team total. A step that nobody finishes in 7 days is reassigned to an active member. Free-riding control: no team XP without an own event; instructors see per-member contribution. Needs P10 cohorts and P06 permissions. Not in slice 1.

## Part B 3: Masar as narrator
Recommendation: yes for motivational copy and the daily review card, no for grades, scores and anything that changes state. Text comes from fixed templates (EN and AR) chosen by rules; no model writes it live. No countdowns, no "you will lose" wording. Owner decision.

## Part B 4: Anti-gaming rules
- XP idempotency per source stays (unique key). Every new XP rule must name a stable `source_id`.
- Daily XP ceiling per verb class (owner number; default taken: none in slice 1, log only).
- A repeated correct answer on the same card gives XP once (already true through the key).
- Streak updates need server proof (ADR-P03-005).
- Review: a rating of Easy on 20 items in under 20 seconds is flagged in a rule (not a block); flagged sessions give no XP.
- Boards: only XP from rules counts; manual and admin grants are excluded from boards; same-seed boards for simulations.
- Answer sharing: server grading and per-learner variants (P02, P14) are the control; the platform does not scan chat.
- Bots: existing rate limits (P09) cover the review and update endpoints through throttles added in T13.

## Consequences
- Nothing here changes code in slice 1. The caps service must exist before any review e-mail is sent.
