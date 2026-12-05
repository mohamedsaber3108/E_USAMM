# ADR-P04-009: World.step error policy

Status: proposed. Default taken, owner may change. Phase P04.

## Context
The PR 138 review asked what `World.step` does when one equation fails, when an equation or noise names an unknown variable, when noise pushes a value out of range, when an action is not finite, and when the seed is null. The code had no written rule.

## Decision
- An `ExprError` in one equation logs one warning, leaves that variable unchanged, and the step continues.
- An equation for an unknown variable is a build-time config error. It is refused when the world is built, not at step time.
- Noise for an unknown variable is ignored, with a warning.
- Values are clamped again after noise is added.
- Actions must be finite. They are clamped to the allowed range.
- A null seed derives a stable seed from the session id, so the same session replays the same way.

## Consequences
- One bad equation does not end a session. The learner sees the other variables move.
- Config mistakes show up early, when the world is built.
- A broken equation stays hidden except in the log. Someone must watch the warnings.
- Replay works for sessions with no seed.

## Alternatives
- Stop the session on the first `ExprError`. Not chosen: one bad equation would kill a learner's run, and the learner cannot fix it.
- Return 0 for the failed variable. Not chosen: it moves the variable to a false value and can look like a real result. Leaving it unchanged is safer.
