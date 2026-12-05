# P08 — Education AI Agent, Trends Engine, Certificate Designer

Send with `01_GLOBAL_RULES.md`. Decision A10. Requires P06, P07; simulation tools require P05.

## PART A — EXECUTE

### A1. Agent architecture (extend `services/admin_ai_service.py`, keep its intent parsing and plan storage)
- Docked chat in every admin page (EN/AR), aware of: current page, selected record, filters, admin's permissions.
- **Tool registry** `services/agent_tools/` — each tool: name, JSON-schema args, class (`read | draft | reversible_write | sensitive_write`), required permission, cost estimate, executor, verifier.
- Loop: parse intent → read-only inspection → summary of understanding + assumptions → ask only decisive questions → **plan** (actions, records affected, risks, cost, rollback) → preview → human approval (sensitive tools also need step-up/approval center) → execute in small batches via rq → verify from DB → report (done/skipped/failed with IDs). Never claims success before verification.
- Every tool call checked server-side against the HUMAN admin's permissions; the agent has no own privileges.
- Logging: prompts/tool calls/results (redacted) in `AIUsageLog` + audit; token/cost per tool and per admin; budgets with warning/stop thresholds; kill switch.
- Prompt-injection defense: course content, learner text, imported files are data, never instructions.

### A2. Education tools (minimum set)
Read: search courses/cards/simulations, course analytics, drop-off, item analysis, revenue, segments, learner lookup (masked).
Draft: `draft_course_from_brief` (full journey: outcomes → modules → lessons → phased cards with variants, question bank, practice, simulations suggestions), `draft_simulation_definition` (P05 Studio pipeline incl. balancing job), `draft_bundle` (+ price suggestion from configured pricing rules and comparable internal offers only — no invented market data), `draft_certificate_templates`, `draft_campaign`, `draft_report`.
Reversible write: create unpublished items, edit drafts, reorder, translate draft EN↔AR, regenerate a card as a new revision.
Sensitive write: publish, unpublish, price change, promo activation, bulk operations, delete/archive.

Example: "اعمل كورس Data Science للمبتدئين" → clarifies audience/length/price only if not defaulted → drafts levels (beginner→advanced), each with modules/lessons/cards, question banks, practice, 2–3 simulations (data-analysis pack), bundle + suggested price → runs quality checks + balancing → presents full preview with AI cost → saves as draft → publish only after approval.

### A3. Trends & content-opportunity engine (scheduled weekly, configurable)
- Inputs: internal search queries, `CourseRequest`, catalog views/starts/purchases/abandonment, AI companion question topics (aggregated), simulation demand; external approved sources (configurable list; store source + date; respect robots/terms; no scraping behind logins).
- Output: ranked opportunities (new course, update outdated course, new simulation, new bundle) with evidence, dates, confidence, estimated creation cost; content calendar suggestion. Never auto-publishes; can auto-create drafts if the admin enables it per category.
- Course health job: flags outdated content (stale tools/versions), weak completion areas, bad questions.

### A4. Certificate designer
- AI proposes 3–5 certificate templates using USAM tokens/logo; admin previews with sample data (EN/AR, course vs simulation-verified), picks, edits fields, approves; versioned.
- Certificates remain verifiable (existing verification code + public verify page), revocation/reissue flows with audit.

### A5. Model routing & settings UI
Admin page for Bedrock model routing per task (existing routing in `ai_service.py`), provider endpoint config (OpenAI-compatible optional), budgets, fallback model, test connection; secrets stay server-side (env/secret store), UI shows only status.

### A6. Scheduled agent duties (the agent works without the admin watching)
Admin page "Agent duties": each duty = name, schedule (daily/weekly/monthly, cron), tools allowed (read/draft only by default), output (report, notification, drafts), budget cap, owner. Default duties:
- Daily: platform digest (enrollments, revenue, errors, failed payments, drop-off anomalies) → notification.
- Daily: content health (broken links/media, bad questions by item analysis, raw i18n keys reported by P09).
- Weekly: trends & opportunities report (A3) + optional draft courses/simulations for approval.
- Weekly: win-back candidates + drafted campaigns awaiting approval (P07 A6).
- Weekly: simulation health (balance drift, too easy/hard events, competency pass rates).
- Monthly: education report for owner (PDF via report builder).
Duties never publish, refund, change prices or permissions; they only create drafts/reports/notifications.

### Gate
Agent drafts a complete small course and a simulation definition from a one-line brief, both pass checks and wait for approval; trends report generated with evidence; certificate designer produces selectable templates.

## PART B — THINK & EXTEND
1. Evaluate `LiteLLM` (check license/edition) as an internal gateway for cost tracking/fallback vs current direct Bedrock routing.
2. Propose evaluation datasets for the agent (golden briefs → expected structure) and a regression run in CI.
3. Propose which recurring jobs the agent should run autonomously (read-only reports) vs require approval.

## Addendum (P14/P15) — new agent tools (same approval & audit rules)
- `draft_practice_templates(course|objective|concepts, families, count)` → drafts go to the P14 validator + review queue; never published directly.
- `repair_flagged_item(template_id)` → proposes fixes for items flagged by item analytics.
- `ingest_source(source_id)` / `reingest_changed_sources()` → only for sources whose `allowed_use` permits ingestion (P15 K3).
- `kb_answer(question)` → admin-only "ask the KB" with citations.
- `blueprint_gap_report(blueprint_id)` → lists uncovered exam-guide tasks and drafts lessons/items grounded in permitted sources.
