# ADR-P04-001: Expression language, linter and seeded RNG

Status: proposed. Phase P04 (Part B 4).

## Context
Definitions (S3) hold equations written by authors and by AI. They must run safely, give the same result for the same seed, and never call arbitrary code. No expression library is in the repo. `numpy` is not installed.

## Options
1. Python `eval` with filtered globals. Rejected: not safe.
2. A third-party expression library. New dependency, new attack surface, license review (rule 8).
3. Own evaluator: parse with the standard `ast` module, walk only whitelisted node types.

## Decision
Option 3. Allowed nodes: numbers, names that are declared variables or parameters, `+ - * / **`, comparisons, `and or not`, `if` expressions, and calls to a fixed table: `min max clamp abs lookup sigmoid log exp delay1 smooth`. Everything else (attributes, subscripts, lambdas, comprehensions, other calls, strings) is rejected at load time, not at run time. Division by zero and overflow return a clamped value and log a definition warning. Limits: expression length 500 characters, depth 20.

RNG: `random.Random` from the standard library. Session seed is stored; each stream (events, noise, npc) uses a derived seed from the session seed and the stream name. Same seed and same actions give identical states.

Author spec and linter: a short authoring guide with examples and a `lint_definition` function that runs the same parser and reports unknown names, unit mismatches that can be seen from declared units, and unreachable events. Guide and linter come after T4, not in slice 1.

## Consequences
- No new dependency. Float math only; results are stable on one platform. Cross-platform float drift is not tested; replays run on the server only.
- Authors learn a small language. The lookup table covers curves.
- Property tests must show no NaN or inf over 1,000 random action sequences.
