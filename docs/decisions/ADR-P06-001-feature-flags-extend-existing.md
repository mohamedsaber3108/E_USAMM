# ADR-P06-001: Extend `admin_ai.FeatureFlag`, do not add `ops.FeatureFlag`

Status: proposed (slice 1).

## Context
Pack A10 asks for `ops.FeatureFlag`. `admin_ai.FeatureFlag` already exists with rows, an API and the
`/admin/feature-flags` page (`backend/api/admin_ai/flags.py`). `PlatformSettings.feature_*` is a
third place for switches (P18 bridges it).

## Options
1. New `ops.FeatureFlag`, copy rows. Two tables for a while, risk of drift.
2. Extend the existing table with nullable or defaulted columns. One table.

## Decision
Option 2. Add description, rollout_pct, environment, expires_at, kill_switch (additive migration).
Module key list stays the source of valid keys until `AdminModule` exists.

## Consequences
Rollback is a reverse migration of added columns only. The app label stays `admin_ai` even though the
pack calls it `ops`; an alias import can be added later.
