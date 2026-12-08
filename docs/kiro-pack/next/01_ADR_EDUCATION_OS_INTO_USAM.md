# ADR — "USAM Education OS" proposal: merge the concepts INTO USAM, do not build a separate platform or change the stack

**Status:** accepted by the owner (2026-12-08).
**Context:** an external proposal suggested a new platform:
- Next.js + NestJS;
- Moodle as the LMS, H5P, Jitsi;
- Keycloak;
- LangGraph, LiteLLM, Langfuse, RAGFlow, Dify;
- BullMQ, Temporal, Valkey, MinIO;
- a new monorepo `usam-education-os`.

USAM is live on Django 5 / DRF + React/Vite + PostgreSQL + Redis + django-rq, with releases every 24–48 h and roughly half of the pack built. The owner wants **one platform** in which diplomas and initiatives are a **section**, and in which the email, tracking and AI capabilities serve **all learners**.

## Decision table
| Proposal | Decision | Reason |
|---|---|---|
| New platform / monorepo / NestJS + Next.js | **Rejected** | A rewrite of a live product. Duplicates everything. The proposal itself says to audit the existing system first and not replace working systems |
| Moodle as the learning layer + "progress in Moodle synced to USAM" | **Rejected** | The USAM card experience (P01/P17) is the product's core. Two LMSs = two sources of truth for progress and grades. PHP stack. GPL |
| H5P interactive content | **Not now** | P17 blocks cover the same needs, inside the card grammar. Revisit "import H5P package" later if partners bring H5P content |
| Keycloak IAM | **Deferred** | USAM has auth + MFA + roles (P06). Migrating identities is high risk, low gain. Revisit only for SSO with enterprise clients |
| LangGraph orchestration | **Optional, inside the existing Python backend** | Only if multi-step agents (P08, program builder) need explicit state graphs. Otherwise `ai_service` + rq jobs |
| LiteLLM model gateway | **Rejected** | USAM already has a model router + fallback chains + encrypted vault (P18 AI Control) |
| Langfuse (AI tracing and evaluation) | **Adopt as an optional self-hosted service** (core MIT; verify) | Adds prompt/run tracing and eval UI on top of `AIUsageLog`. Not a dependency of the core |
| RAGFlow / Dify / n8n | **Rejected for the core** | P15 ingestion + RAG exist. Dify and n8n licences carry extra conditions |
| BullMQ / Temporal | **Rejected** | Node tools. USAM uses django-rq + cron. Long programs (6 months) are modelled as data + scheduled jobs, not workflow engines |
| Valkey instead of Redis | **Accept as an infra option** | A drop-in replacement. Choose when upgrading Redis (licensing of newer Redis versions) |
| MinIO / S3 storage | **Use S3 directly** (already on AWS) | — |
| Jitsi live classroom | **Later, as an optional separate service** | Start with pasted Zoom/Meet/Teams links (P19 A8) |
| Organization → Program → Cohort → Course → Module → Lesson → Learner | **Adopt** (P19 A1, without multi-tenancy) | Matches the owner's needs |
| program_id / cohort_id scoping, object-level permissions, isolation tests, audit, retention | **Adopt** (P19 A1, A13) | PostgreSQL RLS only if isolation tests show a need |
| Content versioning with cohort pinning + update policy | **Adopt** (P19 A3) | — |
| Transactional outbox + idempotency keys + retries | **Adopt** for enrolment, email and payment side effects | Payments already use idempotency. Extend the pattern |
| Email service separated from AI: AI drafts, backend validates recipient, type, approval, schedule, retries | **Adopt** (P20) | — |
| SPF/DKIM/DMARC, bounces, reputation | **Adopt** (P20 A2) | — |
| Dev / staging / prod environments | **Adopt: create staging** | USAM has no staging today. Highest operational gap |
| THIRD_PARTY_LICENSES.md + SBOM + licence scanning in CI | **Adopt** (09 kit) | — |
| Encrypted backups + periodic restore tests | **Adopt** (P12/P18 checklist) | — |
| Agent teams with tool permissions + Human Approval & Audit Center | **Adopt** (P08 + P20 Approval Center) | — |
| Autonomous sponsor outreach, autonomous parent comms, kids programs, marketplace | **Deferred** | Legal, reputation, 18+ gate |

## Consequences
1. P19 (Programs & Initiatives Hub) stays a section of USAM.
2. P20 (Learner Ops & Email Automation) makes tracking, mailboxes, AI replies and automations **platform-wide** for every learner. P19 uses P20 and does not own its own email system.
3. New infra tasks:
   - staging environment;
   - licence scanning + SBOM;
   - outbox pattern;
   - optional Langfuse;
   - Valkey evaluation at the next Redis upgrade.
