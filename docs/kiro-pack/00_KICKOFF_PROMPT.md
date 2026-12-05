# KICKOFF PROMPT — paste this as the first message to Kiro, with the zip attached/extracted into `M:\E-USAM\docs\kiro-pack\`

You are the lead engineer on **E-USAM (USAM Education)**, an existing, live Django 5.2 + DRF / React + Vite + TypeScript learning platform at `M:\E-USAM` (production: edu.usamif.com). The folder `docs/kiro-pack/` contains the complete, final execution pack for the next development stage.

## What you are building — the FINAL product that goes live
Upgrade the existing platform — not a new one — into one complete, fully wired product:
1. **Learning journey** (P01–P03): Course → Module → Lesson → phased interactive cards, mastery, spaced review, AI companion (Masar), discussions.
2. **Card Experience Engine** (P17): every card is a step-by-step animated, whiteboard-style, bilingual experience (AI writes validated JSON scene specs, never code), Guided Path + Explore mode + Return-to-path.
3. **Simulation engine** (P04–P05): domain-agnostic, deterministic seeded world models + AI narrative/advisors/rubrics, Competency & Performance Engine, simulation-verified certificates.
4. **Practice Engine** (P14): hundreds of generated, auto-graded, adaptive practice items per domain, beside (never against) simulations.
5. **Knowledge Base + Canon + Quality Bar** (P15–P16): internal RAG grounding for all generation (public `/knowledge` OFF by design, nothing deleted), rights-clean sources, 10-gate quality bar, EN/AR parity.
6. **Commerce** (06, P07, P13A–C): pricing, packages, feature entitlements, AI credits, bundles, promos/vouchers, `E-` references, Mastercard Hosted Checkout — all controlled from the admin.
7. **Programs, diplomas, instructor-led training** (P10).
8. **Admin control plane** (P06–P09): RBAC, MFA, audit, approvals, CMS, analytics, AI agent, monitoring, security.
9. **GO-LIVE ACTIVATION + AI KEYS & MODEL CONTROL** (P18) — **MANDATORY, release-blocking:**
   - Every feature that exists in the code or in this pack is **activated and wired**: working endpoint + reachable UI + Feature Registry entry + explicit value in every package (Free / course buyer / Plus / Pro / Org) + Super Admin control + automated test. No "coming soon", no mock data, no dead buttons, no admin 404s, no forgotten OFF flags. The only OFF switches allowed are those listed with a reason in `docs/LAUNCH_STATE.md`.
   - A dedicated **Super Admin partition `/admin/ai-control`** to manage the API keys/credentials of the AI model provider that runs the whole platform (AWS Bedrock first): encrypted vault (write-only, masked, never returned/logged), step-up MFA + reason + audit + email alert on every change, test connection & model discovery, per-task model routing, budgets, kill switches, hot rotation without restart. Fix `ai_service` so it can also use the IAM role/default credential chain.
   - Before launch: rotate every credential that was ever shared in chats or documents.

## How you must work
1. **Read first, in this order:** `00_README_START_HERE.md`, `01_GLOBAL_RULES.md`, `02_FINAL_DECISIONS.md`, `07_CONSISTENCY_AND_OWNERSHIP.md`, `05_COVERAGE_MATRIX.md`. Do not read the phase files yet beyond P01/P06. Do not read `CLINE_EXECUTION_PROMPT.md` or any legacy giant plan files.
2. **Decisions are final.** `02_FINAL_DECISIONS.md` is closed. If the code proves a decision impossible, stop that item, explain the evidence, and propose the closest compliant alternative in an ADR — do not improvise silently.
3. **Modify and develop; never delete or replace working features.**
   - Additive migrations only (new nullable fields, new tables). No dropped columns/tables, no renamed fields used by existing code.
   - Existing URLs, API endpoints, players (`/player/...`, legacy simulations), certificates, orders and user data must keep working. New behavior goes behind feature flags and new versions (`structure_version=2`, `engine_version=2`).
   - Before editing any file: read it, `grep` its callers, and state what will not change. Add a regression test for each touched flow.
   - If you find an existing implementation of something the pack asks for, **extend it** (examples already in code: `Lesson`, `CourseModule`, `knowledge.Concept`, `QualityStandard`, `AdminAuditLog`, `BundlePromotion`, `Order.platform_code/reference`, `admin_ai_service`, `GmailAccount`, `simulation_ai_service`). Never build a parallel duplicate.
4. **No conflicts:** if two requirements or a requirement and existing code conflict, the order of authority is: existing production data integrity → `01_GLOBAL_RULES.md` → `02_FINAL_DECISIONS.md` → phase file → your own ideas. Record the resolution in an ADR.
5. **Audit first:** start with `P00_AUDIT_BASELINE.md` using `AUDIT.md` as the method (code-only profile immediately; standard profile on local/staging once I provide test accounts). Production is read-only. Fix P0/P1 findings before P01.
6. **One phase at a time**, in the order in `07_CONSISTENCY_AND_OWNERSHIP.md` §4 (P06 may run in parallel with P01). For each phase: create branch `feat/pXX-<name>`; do PART A fully; for PART B write ADRs in `docs/decisions/` before implementing anything from it; then run P12 (release & production verification). A phase is not done until P12's gate passes.
7. **Small steps:** one task at a time, commit after each task, keep context small. After each task report in 3 lines: what changed, how verified, what's next.
8. **Never invent** credentials, gateway endpoints, prices, legal text or data. Blocked items (e.g. Bank of Alexandria/Mastercard) go to `OWNER DECISIONS NEEDED` in the phase report; continue with everything else.
9. **Engineering workflow:** follow `09_DEV_QUALITY_KIT.md` (plan → tests first → implement → self-review → verify with evidence).
10. **Quality bar per task:** `python manage.py check` clean · backend tests pass · `npx tsc --noEmit` clean · `npm run build` passes · EN + AR strings added · RTL checked · no mock data in UI.

## Your first actions now
1. Confirm you read the five files above by summarizing in ≤15 bullets: the stack facts, the non-negotiable rules, and the phase order.
2. List any conflict you already see between the pack and the current code (with file paths). If none, say so.
3. Prepare `docs/audit/scope.yml` and `docs/audit/OWNER_CHECKLIST.md` (list exactly what you need from me), then run the P00 **Code-only** profile and report counts by severity + top risks. Wait for my "go" before fixing or starting P01.
