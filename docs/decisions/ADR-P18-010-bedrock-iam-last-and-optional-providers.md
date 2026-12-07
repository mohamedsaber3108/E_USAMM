# ADR-P18-010: Bedrock IAM role last; every provider key optional

Status: accepted as owner rule (2026-12-05, repeated in this task). Details are defaults, owner may change.

## Context
The pack recommends an IAM role for production Bedrock. The owner rule says AI keys are optional and multi-provider, managed from the admin dashboard, and the IAM role comes last. Resolver order today (`services/ai_credentials.py`, release 1): for Bedrock, the vault credential (only if `AI_VAULT_ENABLED`), then env keys, then the boto3 default chain (which includes an instance role), else none. With `AI_VAULT_STRICT` on and no usable vault credential, Bedrock resolves to none: the env keys and the role are not tried. Other providers use the vault only, never env or the chain.

## Decision
1. No key means that provider is off. The platform must run with zero keys: AI features show the plain EN/AR "not configured" message (ADR-P08-004), learning keeps working.
2. Until the last step, Bedrock keeps working from env keys or from a vault credential. Nothing forces the role.
3. IAM role step (S18) happens after the vault, other providers, budgets and strict mode are stable for 7 days: the owner attaches a role with InvokeModel and ListFoundationModels in the Bedrock region; on staging disable the vault Bedrock row, unset env keys, set `AI_VAULT_STRICT=false`, check that the probe shows `source: default_chain`, discovery lists models and one call answers; then production.
4. `AI_VAULT_STRICT` and the role do not mix: strict means "vault or nothing" for Bedrock. So the role step sets strict to false. Non-Bedrock providers are unaffected because they never fall back anyway.
5. Role credentials are never copied into the vault. The vault keeps only provider keys the owner pastes.
6. Non-Bedrock adapters (T31 to T35) ship behind `AI_MULTI_PROVIDER_ENABLED`. Each adapter resolves DNS again at call time, checks the address with `ai_providers.ip_blocked`, pins it and refuses redirects (ADR-P18-005 rule). Providers are added one per task and only when the owner asks for them.
7. Pack part B item 1 (Secrets Manager for AWS keys) is not planned; the role makes it unnecessary. Part B items 2 and 3 (bring-your-own key per organisation, cost anomaly) are later.

## Consequences
- Route rows for non-Bedrock providers are accepted by the API but ignored at runtime until T31 and the flag. The UI says so.
- A server with the role and no env keys passes `ai_probe.ai_configured()` only after T11.

## Risks and undo
Removing env keys before the role works would turn AI off. Verify on staging first. Undo: restore the env keys or re-enable the vault credential, then set `AI_VAULT_STRICT` as before.
