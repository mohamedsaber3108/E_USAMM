# ADR-P18-001: Where the vault encryption key comes from

Status: proposed. Default taken, owner may change.

## Context
Credentials saved in the AI vault must be stored as ciphertext only. The pack asks for `cryptography` Fernet or MultiFernet with a master key from the server secret store, env `AI_CREDENTIALS_MASTER_KEY`, or AWS KMS.

## Options
| Option | For | Against |
|---|---|---|
| Env var `AI_CREDENTIALS_MASTER_KEY` | Works today, no AWS call, easy to test | Key sits in the process env |
| AWS KMS data keys | Key never on disk, audit trail | Needs IAM and network, harder to test, extra cost |
| Django `SECRET_KEY` derived | No new setting | Rotating `SECRET_KEY` breaks sessions and the vault together. Rejected. |

## Decision
Use env `AI_CREDENTIALS_MASTER_KEY` with `MultiFernet`. The variable holds one or more keys, newest first. The first key encrypts. All keys decrypt. A re-encrypt job moves rows to the newest key.
- If the variable is empty, the vault refuses to save or read. It never falls back to a derived key.
- The key is never in the DB, repo, logs, admin UI or API.
- KMS can be added later behind the same small helper (`services/secret_box.py`) with no schema change.

## Consequences
- The owner must put the key on the server before the vault is used.
- Losing the key loses the stored secrets. Credentials can be re-entered. The IAM role path does not need the vault.
- Add `cryptography` as a direct dependency.
