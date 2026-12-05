# ADR-P18-004: Format of the secret stored in the AI vault

Status: proposed. Default taken, owner may change.

## Context
The resolver (`backend/services/ai_credentials.py`, PR 116) reads the encrypted value in `AIProviderCredential.encrypted_secret` and must know one format. The key that encrypts it is set in ADR-P18-001.

## Decision
For provider `bedrock`, the plaintext is a JSON object with exactly two keys:

```json
{"access_key_id": "<access-key-id>", "secret_access_key": "<secret-access-key>"}
```

- Both values must be non-empty.
- `session_token` is not supported yet. The resolver ignores it. Add it later only with resolver code and tests.
- The region is not in the JSON. It lives in the model field `AIProviderCredential.region`. A region passed by the caller wins.
- Other providers get their own documented keys later, each in its own ADR or an update to this one.
- The admin API (task 9) checks the JSON before saving: valid JSON, an object, exactly these keys, non-empty strings. It never returns the secret, not even masked.

## Consequences
- Bad JSON, a missing key, an empty key, or a bad token gives a warning log with the credential id only. The resolver then falls through to env keys, then the default chain, as coded.
- An unavailable master key also falls through, with a warning.
- A wrong format saved by hand (not via the API) is found only at resolve time, not at save time.
- Rotating means saving a new row or version. The cache key includes the version.

## Alternatives
| Option | Why not |
|---|---|
| Two encrypted fields (one per key) | Needs a schema change for each new provider. Two writes can get out of step. |
| Raw key string | Bedrock needs a pair. A bare string cannot hold it and cannot grow to other providers. |
