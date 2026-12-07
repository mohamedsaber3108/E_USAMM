# Launch state

This file did not exist on this branch (release/1.1 720f559). It was created for the 18+ ruling. Add other launch facts here as they are decided.

## Rules decided by the owner

- 18+ only (owner ruling 2026-12-06): signup age checkbox, terms clause, under-18 blocked
  - Sign-up (`/api/v1/auth/register/`) and Cognito sign-up need `age_confirmed=true`. Anything else gets 400 with an English and Arabic message.
  - A new Google or GitHub account needs `age_confirmed=true` too. Existing accounts sign in as before.
  - `age_confirmed_at` on the user profile records when it was confirmed. It is empty for older accounts. No birth date is asked or stored.
  - The Terms 18+ clause is a new DRAFT version `1.1.0-draft-18plus` (en and ar). It is not public until the owner publishes it in the Legal admin.
  - Minors support (parental consent) is later and needs legal review. See `docs/closeout/REMAINING.md`.
- Retention 400 days, approved 2026-12-06: learning-event records (LearningEvent) are kept 400 days, then deleted. The Privacy Policy clause is a new DRAFT version `1.1.0-draft-ret400` (en and ar), not public until the owner publishes it in the Legal admin. The prune command is `manage.py prune_learning_events` (`--days 400 --dry-run`); the schedule is an owner install, see `docs/closeout/REMAINING.md`.
