# ADR-P15-002: How documents are cut into chunks

Status: proposed (default taken, owner may change).

## Context
P15 A2 asks for chunks of 300 to 800 tokens, heading-aware, with 10 to 15 percent overlap, keeping tables as markdown and code blocks whole. The repo has no tokenizer dependency and no extractor. Content is English and Arabic.

## Options
| Option | For | Against |
|---|---|---|
| A. Fixed size by characters | Simplest | Cuts sentences, headings and code in half |
| B. Heading-aware, then paragraph, then sentence, with a word-count token estimate | No dependency; keeps structure; works for Arabic since it splits on whitespace | Estimate, not the exact token count of the model |
| C. Model tokenizer library | Exact counts | New dependency (needs a `DEPENDENCIES.md` entry); Titan has its own tokenizer, so exactness is not portable |

## Decision
B. Rules:
1. Split on headings first. Keep `heading_path` (for example "Storage > S3 > Versioning") on every chunk.
2. Inside a section, join paragraphs up to 800 estimated tokens. Never split inside a code block or a markdown table; a block over the limit becomes its own chunk.
3. Minimum 300 estimated tokens, except the last chunk of a section.
4. Overlap 10 to 15 percent, taken as whole sentences from the previous chunk.
5. Token estimate = words x 1.3, stored as `tokens` and labelled an estimate in code. Arabic uses the same rule; the factor is checked on a sample before task 9.
6. Each chunk stores `checksum` of its text. Re-ingest of unchanged text creates nothing new.
7. The chunker is a pure function in `backend/services/kb_chunker.py`, with no database access.

## Consequences
- No new dependency in slice 1.
- Counts may be off by some percent. The limits have margin below the embedding model's input limit.
- Changing the rule later means re-chunking and re-embedding; `SourceDocument` keeps the full text so that is possible.
- Open: the real token factor for Arabic text is not measured. Measure before task 9.
