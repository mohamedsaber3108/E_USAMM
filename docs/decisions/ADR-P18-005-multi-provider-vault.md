# ADR-P18-005: Multi-provider vault, optional keys

Status: accepted (owner decision 2026-12-05). Builds on ADR-P18-001.

## Decision

- Every AI provider key is optional. A Super Admin adds it from the dashboard. No key means that provider is off.
- Several providers can exist at once, not only Bedrock. The Bedrock IAM role is skipped for now.
- Providers are a registry in `backend/services/ai_providers.py`. Each stores one JSON secret in `AIProviderCredential`:

| Provider | Secret JSON keys (all required inside the secret) |
|---|---|
| bedrock | access_key_id, secret_access_key |
| openai | api_key |
| anthropic | api_key |
| google_gemini | api_key |
| azure_openai | api_key, endpoint, deployment |
| openai_compatible | api_key, base_url |

- `validate_secret(provider, data)` returns errors. It rejects unknown keys, missing keys, empty values, values over 4096 characters (URLs over 500), and any URL that is not `https` or holds a user name or password. Errors never repeat values.
- `AIProviderCredential.set_secret` validates first, then encrypts. `clean()` rejects unknown providers. The `provider` column stays a plain text column, so this needs no migration.
- `AITaskRoute` gets a `provider` column (default `bedrock`) so a task picks provider and model. This is migration `0008`, additive only.
- `ai_credentials.resolve(provider=...)`: Bedrock is unchanged (vault, env, default chain). Any other provider uses the vault only, and only when `AI_VAULT_ENABLED` is on. With no active credential it returns source `none`. There is no env or chain fallback for them.

## URL rules (PR 135 review)

- `validate_secret` checks URLs by string and literal IP only. It makes no DNS call.
- `azure_openai` endpoint host must end with `.openai.azure.com`. `openai_compatible` base_url blocks loopback, private, link-local, reserved, multicast and unspecified IPs, `localhost`, `*.localhost`, `*.internal`, `*.local`, `metadata` and the cloud metadata address. Scheme https and port 443 only. No userinfo, query, fragment, whitespace or control characters.
- A name can point at a private IP later. So no adapter may ship unless it re-resolves DNS and re-checks the IP at call time, and it must disable redirects.

## Not in this change

- Nothing calls a non-Bedrock provider. Adapters are a later task. No new dependency.
- No admin screen or API for the vault yet.

## Risks

- A bad stored secret makes that provider resolve to `none` and logs one warning, never the value.
- Undo: revert the commits. The `provider` column on `AITaskRoute` can stay unused.
