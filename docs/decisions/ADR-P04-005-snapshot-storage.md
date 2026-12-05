# ADR-P04-005: Tick snapshot storage

Status: proposed. Phase P04 (Part B 5).

## Context
Replay, rewind, attribution and the debrief need state per tick (S8, S9). Size is not measured yet; no engine exists.

## Options
1. Snapshot every tick, compressed JSON, one row per tick.
2. Snapshot every N ticks and replay the rest from seed and action log.
3. Action log only.

## Decision
Option 1 in slice 1: model `SimulationTickSnapshot(session, tick, state, events)`, unique on (session, tick), state stored as zlib-compressed JSON bytes. Because the engine is deterministic, the log of actions plus the seed can always rebuild any tick, so option 2 can be added later without a data change.

Measure before changing: in T5, record the compressed size per snapshot for the reference scenario. Switch to every-N when the average session exceeds 2 MB, or when snapshot rows exceed 5 million. These two numbers are starting guesses, not measurements.

Retention: keep snapshots for completed sessions 90 days, then keep only checkpoints and the final tick. Cleanup is a later rq job. Needs owner or P09 confirmation before it deletes anything.

## Consequences
- Simple replay and rewind now. Storage grows with sessions.
- No deletion is built in slice 1.
