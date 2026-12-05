# ADR-P08-004: Model routing and AI keys belong to P18; the agent runs without keys

Status: proposed (default taken, owner may change).

## Context

Pack P08 A5 asks for a routing and provider settings page. `07_CONSISTENCY_AND_OWNERSHIP.md` gives the vault, routing (`AITaskRoute`), budgets and kill switches to P18 section 3. The P18 branches (`feat-p18-credentials-api`, PR 135; `feat-p18-model-discovery`, PR 157) already hold `AIProviderCredential`, `AITaskRoute`, `AIBudget`, a resolver, and `ai-control/*` endpoints. Owner rule: AI keys are optional and multi-provider.

## Decision

- P08 builds no A5 screen, model or endpoint. It calls `get_ai_service()` only.
- P08 tasks that call a model depend on P18 PR 157 merged first.
- Every AI tool first checks that AI is configured (the P18 resolver, or `ai_probe.ai_configured()` after P18 task 2). No key gives a plain EN/AR answer, not a 500.
- Tools that do not call a model (list, analytics, trends read model, certificate preview) work with no key.
- P08 adds no provider adapter. Today only `bedrock` routes run (`ModelRouter._route_chain` filters on `provider="bedrock"`). Other providers become usable when a P18 adapter exists.
- New code never hardcodes a model id. Task keys use `TaskType` values.

## Alternatives

- Build A5 in P08: duplicates P18 and double-writes `AITaskRoute`. Rejected.

## Risks and undo

If P18 slips, T1, T5, T6 slip with it. Undo: none needed (no code here).
