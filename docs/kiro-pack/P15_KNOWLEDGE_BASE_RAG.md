# P15 — Internal Knowledge Base (RAG) for content generation + Certification Blueprints (fix the "library" misunderstanding)

Send with `01_GLOBAL_RULES.md` + `07_CONSISTENCY_AND_OWNERSHIP.md`. Requires P06. Feeds P02 (course generation), P08 (AI agent), P14 (practice templates), P04/P05 (scenario grounding).

## 0. What exists today and what is wrong (verified in code)
- `knowledge.KnowledgeSource` stores **metadata only** (title, type, credibility, authors, publisher, date, DOI/ISBN, URL, license, description, key_topics, language, collection, tags, authority_tier, recency_decay_domain). No document text, no chunks, no embeddings.
- `services/knowledge_service.get_sources_for_topic()` + `build_source_context()` feed only titles/descriptions to the generator → generation is not actually grounded in the source content.
- `ContentCitation`, `QualityStandard`, `PromptVersion`, `GenerationAudit`, `Concept*` exist (good, reuse).
- Learner-facing page `/knowledge` (`KnowledgeLibrary.tsx`, ~660 lines) exposes the library to learners. **Owner intent:** these libraries (AWS and other vendors' public materials, licensed books/courses, standards) are a **back-office knowledge base** used to generate and update courses, practice and simulations, and later to align with vendor certifications (e.g. AWS) — not a browsing library for learners.

## 1. Decisions
- K1. The knowledge base is **internal by default**. Learners see only per-lesson "References" (citations to public, linkable sources) — never the raw library. `/knowledge` public route goes behind flag `kb.public_library` (default OFF); content is not deleted.
- K2. Ingest **content**, not just metadata: documents → normalized text → chunks → embeddings (pgvector in the existing PostgreSQL; Bedrock embedding model via existing routing) → retrieval for generation (RAG) with citations.
- K3. **Rights-first ingestion.** Every source has `allowed_use`: `metadata_only` | `grounding_only` (may be read by AI to inform original writing, never quoted beyond short fair excerpts) | `quote_with_attribution` | `redistributable` (e.g. permissive licenses). Generation must produce original text; overlap checker blocks long verbatim reuse.
  - AWS public documentation on docs.aws.amazon.com is published under CC BY-SA 4.0 (code samples MIT-0) per AWS Site Terms — usable for grounding with attribution; ShareAlike implications for derivative text need a legal decision (🔒) → default: original writing + attribution, no copied passages.
  - AWS Training / Skill Builder content is licensed to learners for personal training only and forbids copying or derivative works → **must not be ingested** unless a written agreement (e.g. AWS training partnership) allows it. Store metadata only.
  - Paid books/courses (O'Reilly, Udemy, Coursera, etc.): ingest only if the owner holds a license that permits it; otherwise metadata only.
  - Respect robots.txt and site terms for any crawling; no login-wall scraping.
- K4. **Certification alignment ≠ official certification.** Until a partnership exists, courses may say "aligned with the public exam guide of <vendor exam>" and must not use vendor logos or imply endorsement (trademark). Official co-certification is a business/partnership track for the owner.

## 2. PART A — EXECUTE

### A1. Data model (extend `knowledge` app; additive)
- `KnowledgeSource` new fields: `allowed_use`, `license_url`, `rights_note`, `visibility` (`internal` | `citable` | `public`), `ingestion_status`, `content_hash`, `last_fetched_at`, `refresh_policy` (never|weekly|monthly), `vendor` (e.g. aws, microsoft, google, pmi, owasp…), `doc_version`.
- `SourceDocument`: `source`, `kind` (url|pdf|epub|html|markdown|git_repo|video_transcript), `uri`/file (private storage), `fetched_at`, `text_extracted`, `lang`, `checksum`, `status`.
- `SourceChunk`: `document`, `order`, `text`, `tokens`, `heading_path`, `page_or_section`, `embedding` (pgvector), `concepts` M2M (auto-tagged), `freshness_score`, `authority_score` (from existing `source_authority_service`).
- `CertificationBlueprint`: `vendor`, `exam_code`, `exam_name`, `version`, `source_url`, `published_at`, `retrieved_at`, `domains` JSON (domain → weight %, task statements, knowledge/skills), `status`; `BlueprintMapping` (blueprint task ↔ `LearningObjective`/`Concept`/`ItemTemplate`/simulation scenario) with coverage %.
- `KnowledgeUpdateAlert`: source changed (new doc version / exam guide version / deprecated service) → affected courses/items list.

### A2. Ingestion pipeline (rq jobs; admin-triggered or scheduled)
1. Register source (admin form or bulk CSV) with rights fields — ingestion blocked if `allowed_use = metadata_only`.
2. Fetch: URL (respect robots/terms, rate-limit, user-agent identifies USAM), file upload (PDF/EPUB/DOCX/HTML/MD), git repo (permissive docs), transcript files.
3. Extract & normalize text (keep headings, tables as markdown, code blocks); language detect; dedupe by checksum.
4. Chunk (300–800 tokens, heading-aware, overlap 10–15%); embed in batches via Bedrock embeddings; store in pgvector (HNSW index).
5. Auto-tag chunks to `Concept`s; compute authority (existing service) and freshness (recency decay domain).
6. Report: chunks, tokens, cost, errors; admin notification.
Install pgvector extension via migration (`CREATE EXTENSION IF NOT EXISTS vector`) — check production PostgreSQL supports it (P00/P12 runbook step).

### A3. Retrieval & grounded generation (replace metadata-only context)
- `knowledge_service.retrieve(query, concepts, domain, filters{vendor, allowed_use, min_authority, max_age}, k)` → hybrid search (pgvector cosine + PostgreSQL full-text) + reranking by authority & freshness.
- Course/card/practice/simulation generators (P02 A6, P08 tools, P14 A3, P05 studio) call `retrieve` per objective; prompts receive chunk text with source ids; outputs must include citations → `ContentCitation` rows (existing). Generation guard: n-gram/embedding overlap check vs retrieved chunks; >N consecutive words copied → reject & regenerate (except allowed quotes with attribution).
- `GenerationAudit` stores retrieved chunk ids, model, prompt version.
- Freshness loop: when a source updates (A1 alert), list affected cards/items; AI agent drafts updates; human approves.

### A4. Admin: Knowledge Base Manager (`/admin/knowledge` extended)
Sources table (vendor, type, rights, visibility, status, chunks, last fetched, freshness), add/bulk import, ingest/re-ingest, preview chunks, test retrieval ("ask the KB" with citations), rights review queue (legal/owner approval for `grounding_only`+), usage (which courses/items cite this source), costs, retire source (keeps citations history), blueprint manager (A5).

### A5. Certification Blueprints & coverage (prepares future vendor certificates)
- Import public exam guides (e.g. AWS certification exam guides) as `CertificationBlueprint` (metadata + structured domains/tasks typed or extracted by AI from the public PDF, reviewed by a human).
- Coverage report per blueprint: tasks mapped to objectives, practice templates (P14), simulations (P05); gaps highlighted; AI agent can draft missing lessons/items grounded in permitted sources.
- Learner side (when owner enables): "Exam Prep" track page with blueprint-weighted mock exams from P14, readiness score per domain, disclaimer of non-affiliation until partnership.
- Pricing hook (P13A addendum): Exam Prep pack per blueprint.

### A6. Learner-facing changes
- `/knowledge` hidden by default (flag). Lessons show "References" (citable sources only, link out). Course page may show "Built from N authoritative sources, updated <date>" (trust signal) — no library browsing.
- Existing user bookmarks/links to library pages → redirect to the relevant course or 404 page with explanation (no broken experience).

### A7. Tests
Rights enforcement (metadata_only never ingested; grounding_only never quoted beyond limit); retrieval quality smoke (golden queries per pilot course); citation creation; overlap guard; pgvector migration on staging; flag hides public library; blueprint coverage calculation; ingestion idempotency.

### Gate
Pilot courses regenerated/updated with real RAG grounding and citations; KB internal; one public exam guide imported as blueprint with coverage report; rights rules enforced.

## 3. PART B — THINK & EXTEND
1. Which vendors/standards to prioritize (AWS, Microsoft, Google Cloud, PMI, OWASP, NIST, CompTIA public objectives…) by course demand.
2. Partnership path: AWS Academy (for accredited institutions) vs training partner programs — owner decision; prepare a capability brief (learning analytics, simulations, Arabic market).
3. Arabic knowledge sources (Egyptian standards, Arabic textbooks with licenses) to improve MSA quality and local relevance.
4. Evaluate rerankers (Bedrock-available) vs simple scoring.
