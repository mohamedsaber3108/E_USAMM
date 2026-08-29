# E-USAM — Agent Operating Guide

USAM (E-USAM) is an AI-driven learning/education platform: Django backend
(`backend/api/` — apps: `courses`, `simulations`, `knowledge`, `careers`,
`ai`/`ai_coach`, `gamification`, `bundles`, `translation`, `onboarding`,
`analytics`, `admin_ai`, `ai_workspace`, `notifications`, `users`), React/Vite
frontend, AWS Bedrock model routing, and a course-generation/simulation
pipeline currently under active audit (22 proposed "engines" — see
`backend/AUDIT_EXECUTIVE_SUMMARY.md`, `backend/CONTENT_AUDIT_RESULTS.json`,
and the various `audit_*.py` scripts already in `backend/`).

**Do not trust status docs at face value.** This repo has multiple
`*_SUMMARY.md` / `*_REPORT.md` files that have previously contradicted each
other and the actual code (verified in prior sessions — one day claimed
"100% complete", the next day's independent check found the same feature
non-functional). Always verify claims against real code, real DB state, or
real command output before repeating them.

## Standing agent roster for this project

This project has THREE tiers of specialist agents available in every Hermes
session opened here — use them proactively, don't wait to be asked by name.

### 1. `virtual-agent-team` skill (42 roles) — load via `skill_view(name='virtual-agent-team')`
Business/technical judgment roles via `delegate_task`. Most relevant here:
- `backend-engineer` — Django/DRF review, engine architecture, data model sanity
- `data-scientist` — course-generation model quality, evaluation methodology
- `qa-tester` — audit the 22 engines against real behavior, not doc claims
- `security-researcher` — this repo has a documented history of leaked AWS
  keys in `.env.example`/git history; treat every new file touching secrets
  with suspicion
- `cto` — build-vs-buy calls on the model router / Bedrock integration
- `academic-tutor` / `literature-review-scientist` — if course content quality
  or pedagogy claims need grounding

### 2. `claude-skills` pack (364 skills) — load via `skill_view(name='<skill-name>')`
Bare names, no prefix (verified). Especially relevant divisions for this repo:
`engineering` (agent-designer, database-designer, rag-architect, api-design-reviewer),
`compliance-os`/`ra-qm-team` (if handling learner PII), `research` (litreview,
grants — for pedagogy/content grounding).

### 3. `agency-agents-router` plugin (273 specialists) — deferred tools
Call via `tool_search(queries=[...])` then `tool_call(name='agency_agents_search'|
'agency_agents_inspect'|'agency_agents_load'|'agency_agents_delegate', arguments={...})`.
Relevant divisions: `academic` (pedagogy/curriculum specialists), `engineering`,
`specialized` (model-qa-specialist — directly relevant to auditing AI-generated
course content), `testing`.

## Standard workflow for audit/engine-verification tasks

1. Read the actual code first (`search_files`, `read_file`) — never accept a
   status doc's claim about an engine's completeness without checking
   `backend/api/core/engines/` and the relevant app directly.
2. For each of the 22 engines under audit: classify as REAL (working code +
   evidence it's wired into a live path) / PARTIAL (exists but incomplete or
   unwired) / MISSING (claimed in docs, not in code).
3. Use `agency_agents_search(query="model qa audit")` → `model-qa-specialist`
   for rigorous AI-content audit methodology when auditing course-generation
   quality specifically.
4. Cross-check course-count/curriculum logic against the "minimum 35, not a
   fixed target" directive if referenced in the current task — verify the
   actual generation logic enforces a minimum, not a hardcoded count.
5. Security check on any touched file: never leave real credentials in
   `.env.example` (this repo has a documented past incident — verify it hasn't
   regressed before closing any task that touches env/config files).

## Pitfalls specific to this repo

- Multiple conflicting `*_REPORT.md`/`*_SUMMARY.md` files exist from prior
  sessions — treat them as historical, not authoritative. The most recent,
  code-verified finding wins.
- AWS Bedrock model list should be discovered dynamically from the account,
  not hardcoded — flag any hardcoded model list as a regression.
- `check_bedrock_models.py` and the various `audit_*.py` scripts in
  `backend/` are existing tooling — read them before writing a new audit
  script that duplicates their work.
