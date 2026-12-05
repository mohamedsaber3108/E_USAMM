# ADR-P04-002: PySD (MIT) for Vensim and XMILE models

Status: proposed, deferred. Phase P04 (Part B 1).

## Context
PySD reads Vensim and XMILE system-dynamics models. Reusing published models would save authoring time. PySD pulls in numpy, pandas and xarray. Its solver runs its own time loop, which breaks tick-level actions, seeded events and per-tick snapshots.

## Options
1. Use PySD as the runtime for `stocks_flows`.
2. Use PySD only as an offline import tool that converts a model into our definition JSON.
3. Do not use it.

## Decision
Option 2, later. Not a runtime dependency and not in the backend requirements. If used, it runs in a separate script under `tools/` or in a developer environment, and its output is reviewed by hand. Licence must be checked and recorded in `docs/decisions/DEPENDENCIES.md` before any install. Not part of slice 1.

## Consequences
- The engine stays small and deterministic.
- Imported models need manual cleanup: unsupported Vensim functions are dropped and listed.
- Revisit when an author has a real model to import.
