# ADR-P17-005: Guided path and explore mode sit on the P01 journey

Status: proposed (default taken, owner may change). Date: 2026-12-05.

## Context
Pack A6 and A7 name `GET /courses/<slug>/path/next`, `GET .../path/map`, `POST .../cards/<id>/beats/<i>/complete` and a `CourseNavigationPolicy(course, mode)` model. Real routes on main: `/courses/<slug>/journey/outline/`, `/journey/next/`, `/journey/card/<id>/attempt/`; PRs 119 and 121 add `/journey/card/<id>/`. `Course.unlock_policy` (free, sequential, mastery) and `mastery_threshold` exist (ADR-P01-001). Access order in pack 07: entitlement (P13B), then P01 unlock, then rate limits.

## Decision
1. Stay under `/journey/`. New routes: `GET /journey/map/` (cards with status, no bodies) and `POST /journey/card/<id>/beats/<i>/complete/`. The pack `/path/` names are not created.
2. No `CourseNavigationPolicy` model. Strict, soft, open map to `unlock_policy` sequential, mastery, free. P17 draws the map and the return pill; it never grants access. `can_access()` decides.
3. "Explored" means a card was opened out of order and its beats were seen; it does not count for mastery unless the card's own check is passed.
4. The attempt view for a card with a published scene requires all required beats first. Cards without a scene are unchanged.
5. `LearnPlayer` reads `?card=<id>`. This also repairs the P02 link `review_card_id`, which points to `/learn/<slug>?card=<id>` today and is ignored.

## Consequences
- One fewer table and migration.
- Skip rules (`skip_if_known`) and "Today's path" are slice 2.
- Entitlement checks arrive with P13B, before the unlock check, with no change here.
