# ADR-P18-002: Model discovery with code fallback

Status: proposed. Default taken, owner may change.

## Context
Repo rule: the model list comes from the account, not a hardcoded list. Today `ModelRouter.discover_available_models()` and `validate_chains()` in `backend/services/ai_service.py` exist but nothing calls them. Routing uses `FALLBACK_CHAINS` with hardcoded ids.

## Decision
1. The admin "Test & Discover" action calls `discover_available_models(region)` with the chosen credential. The result is shown and cached for a short time (5 minutes). Nothing is written to the DB by discovery.
2. `AITaskRoute` rows hold the admin's choice. Saving a route checks the model id against the last discovery. An id that is not listed is refused, unless discovery failed. If discovery failed the save is allowed with a warning.
3. Runtime order for a task: enabled `AITaskRoute` row, then `FALLBACK_CHAINS` in code, then `DEFAULT_MODEL`.
4. If discovery fails (no rights, no network, wrong region), runtime still works from the DB or code chain. Discovery never blocks a learner call.
5. `FALLBACK_CHAINS` stays in code as the safe default and as the "Reset to code defaults" source.

## Consequences
- No new hardcoded ids are added.
- A model removed by AWS shows as missing in `validate_chains()`. The runtime fallback chain skips it on error.
- Discovery needs the `bedrock:ListFoundationModels` right on the role. Owner input.
