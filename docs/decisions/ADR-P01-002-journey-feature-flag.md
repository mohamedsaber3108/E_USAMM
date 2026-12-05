# ADR-P01-002: Journey feature flag

Status: proposed. Phase P01.

## Context
Rule 1 of `01_GLOBAL_RULES.md` needs a flag. The P06 flag registry and `PlatformSettings.feature_*` exist only as plain booleans. P06 is built in parallel and owns the registry.

## Options
1. Add a `PlatformSettings` boolean. Touches `core` models, which P06 may change.
2. Settings value `JOURNEY_V2_ENABLED` from the environment, default off.
3. Wait for P06.

## Decision
Option 2, read through one helper `journey_enabled(course)` in `backend/api/courses/journey_flag.py`. It is true only when the setting is on AND `course.structure_version == 2`. Every journey code path calls this helper, so P06 can later swap the source in one place.

## Consequences
- Default off: no behavior change on deploy.
- Turning it on needs an env change and a restart until P06 maps it to the registry.
