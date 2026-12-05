# ADR-P15-001: Where embeddings are stored

Status: proposed (default taken, owner may change).

## Context
- P15 K2 says: pgvector in the existing PostgreSQL, Bedrock embeddings.
- The repo has no pgvector package, no extension migration, and no embedding call. `EMBEDDING_MODELS` in `backend/services/ai_service.py:160` lists Titan V2 and Cohere English v3 but nothing uses them.
- CI and `docker-compose.yml` use `postgres:15` images without pgvector. Local runs fall back to SQLite when `POSTGRES_DB` is unset (`config/settings/base.py:348`).
- Whether the production server offers the `vector` extension is UNKNOWN (check in P15-SLICE1-PLAN section 4).
- Corpus size is small at first (tens to a few thousand chunks).

## Options
| Option | For | Against |
|---|---|---|
| A. pgvector column, HNSW index | One database, SQL filters with vectors, matches the pack | Needs the extension on prod, staging and CI; breaks SQLite dev; needs a new package |
| B. Vectors in a plain array or binary column, cosine in Python | Works on any database and SQLite; no extension | Slow past about 10k chunks; no index |
| C. Separate vector service (OpenSearch and so on) | Scales | New service, cost, deploy and security work; the pack rejects extra services |

## Decision
1. Target is A (pgvector), as the pack says.
2. Slice 1 stores no vectors. Chunks and keyword retrieval ship first (plan tasks 4 to 7), so value does not wait on the database.
3. The vector column is added by one separate migration (plan task 9), only after the read-only check shows the extension is available, and after CI and compose use an image that has it (a Lead or owner step, since workflow files are not uploaded by coders).
4. If the server cannot offer pgvector, fall back to B for a corpus under 10k chunks, and re-open this ADR.
5. Embedding model: Titan Text Embeddings V2 (`amazon.titan-embed-text-v2:0`) because USAM needs Arabic. The Cohere English entry is not used. The model id is read from `EMBEDDING_MODELS`, not hardcoded in new code. Vector size is chosen once (default 1024 from the model options; verify against AWS docs) and stored with each chunk with the model id, so a model change can re-embed.

## Consequences
- Slice 1 is fully testable on SQLite and CI as they are today.
- Task 9 may wait on infrastructure. Retrieval still works by keywords meanwhile.
- Each chunk row will carry `embedding_model` so mixed models cannot be compared by mistake.
- Undo: the vector migration is its own file and can be reversed without touching chunks.
