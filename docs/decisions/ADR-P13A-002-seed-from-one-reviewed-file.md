# ADR-P13A-002: Seed numbers come from one data file the owner reviews, never from code

Status: proposed (slice 1). Default taken, owner may change.

## Context
Pack P13A calls every number "initial proposal (v1 price book)", "seed data, NOT hard-coded constants". It asks for a command `seed_price_book_v1 [--dry-run]` that inserts idempotently, skips existing keys, and sets `status=draft`. The owner rule is: pricing is an owner decision, nobody else picks a price.

Code facts:
- `payments/management/commands` holds only `sync_exchange_rates`. No seed command for prices exists.
- Checkout already recomputes price on the server and ignores a client price (`payments/views.py`, edge case 2).
- Other seed commands exist in the repo (for example `courses/management/commands/seed_c27.py`); their data style was not read. Prices must not live in command code.

## Options
1. Numbers inside the command (Python literals). Hard to review, easy to mistake for a decision.
2. Numbers in one JSON file, command reads it.
3. No seed; the owner types everything in P13C. Slower; the pack asks for a seed.

## Decision
Option 2.
- File: `backend/api/billing/price_book_v1.json`. Every row carries `"source": "pack proposal, owner to confirm"`.
- The command holds no price, no percent, no quota. A test fails if a digit literal that looks like a price appears in the command file.
- The owner reads and edits the file (or says "confirmed") before the seed task (T8) is merged. Until then T8 stays unmerged.
- All rows: `status=draft`, `public=False`. Nothing is shown to learners.
- Idempotent: existing keys are skipped, never overwritten (admin edits survive).
- Whole EGP only. A fraction in the file stops the run.
- The command never opens `Course`, `Plan`, `Subscription`, `Bundle`, `CourseBundle` or `BundlePromotion`.
- Prices that need a missing engine (promo rows) are printed as "skipped" (ADR-P13A-004).

## Consequences
The owner has one file to review. A price change after launch is made in admin (P13C), not in the file.

## Rollback
Delete nothing. Draft rows are archived by status in admin. The command can be run again without effect.
