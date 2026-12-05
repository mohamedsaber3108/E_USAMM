# ADR-P01-001: unlock_policy versus existing learning_mode

Status: proposed. Phase P01, pack decision D3.

## Context
`Course.learning_mode` (browse or guided) is live. `guided.py` locks cards in order and `CardActionView` answers 403 `card_locked`. The pack adds `unlock_policy` (free, sequential, mastery) and wants 423.

## Options
1. Replace `learning_mode` with `unlock_policy`. Breaks live courses and admin screens.
2. Keep both. `learning_mode` rules v1 courses. `unlock_policy` rules v2 courses only.
3. Map one into the other with a data migration. Risky and not needed yet.

## Decision
Option 2. `unlock_policy` is read only when `structure_version=2` and the journey flag is on. v1 behavior and the 403 code do not change. v2 journey endpoints answer 423 with a reason.

## Consequences
- Two fields exist for a while. A later removal phase may merge them.
- Order of checks stays as in `07_CONSISTENCY_AND_OWNERSHIP.md` section 2 (entitlement, then unlock).
