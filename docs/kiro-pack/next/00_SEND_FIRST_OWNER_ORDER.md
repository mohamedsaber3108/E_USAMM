# OWNER ORDER — USAM next phases (P19–P26). Strict. Read this file fully, then the numbered files in order. No new platform. Extend, never delete.

## 0. What this zip adds (all inside USAM, Django/React, current repo)
| # | File | One line |
|---|---|---|
| 01 | ADR | Merge the "Education OS" concepts into USAM. No stack change. Add staging, licence scanning + SBOM, outbox, optional Langfuse |
| 02 | P20 Learner Ops | Platform-wide: live tracking, Learner 360, segments, mailboxes (OAuth/JSON/SMTP/SES), automations, inbox + AI replies, Approval Center, AI assessments with hidden keys |
| 03 | P24 Admin control | Add users any way (single/grid/Excel/smart paste) with one Import Service; mailbox pools with roles and schedules; promo-field switches; **free-form manual prices** |
| 04 | P19 Programs Hub | The section for diplomas, initiatives and live cohorts: cohorts, roster, paid signup, sessions + QR, tracking, assignments, certificates, costs, sponsors |
| 05 | P23 Card Richness | 24 explanation patterns, Element Kit v2, domain packs, richness gate (≥75 per card, ≥80 per lesson), 30 exemplars |
| 06 | P21 Live Card Decks | Cards replace slides/PowerPoint: presenter, console, audience phones, self-study; real-time layer |
| 07 | P22 Masar in Programs | One assistant: Guide / Tutor / Coach + staff assistant, with hard limits |
| 08 | P25 Simulations v3 | Upgrade and migrate ALL simulations: 10 deterministic model kinds, rounds, stakeholders, charts, multiplayer, teaching notes, debrief, bot playtests |
| 09 | P26 Admin AI Copilot | The admin chat executes real work through plans, approvals, MFA, audit and undo |
| REF | 01, 07, 09, P17, P13B | Rules, ownership, quality kit, card engine, entitlements |

## 1. Before any code (within 6 hours)
1. Commit this zip into `docs/kiro-pack/next/`.
2. Write `docs/decisions/NEXT-PHASES-AUDIT-AND-PLAN.md`:
   - for each file: what exists on main (reuse), additive migrations, conflicts and how they are avoided, and task ids with an estimate;
   - the files to check include `api/programs`, `api/simulations` (v1 + v2 engine + legacy adapter), `admin_ai` (chat, AgentPlan, tool registry, AI Control), `core.GmailAccount`, `services/email_service.py`, `notifications`, `payments/pricing.py`, `AdminPromoCodes`, `AdminUsers`, `ai_coach`, P14, P15/P16, P17.
3. Add every task to ALL-SLICES-PLAN.md. PROGRESS.md shows both percentages, now including P19–P26.

## 2. Waves (maximum parallel agents; file ownership per 07; the coordinator merges, numbers migrations, keeps CI green)
| Wave | Packages in parallel |
|---|---|
| W1 | P24 A1–A2 (Import Service + users bulk) · P24 A4–A5 (promo switches + free-form prices) · P20 A1 (live tracking + Learner 360) · P20 A2 + P24 A3 (mailboxes + pools/roles/schedules) · ADR staging environment |
| W2 | P20 A3 + A5 (automations, outbox, Approval Center) · P19 A1/A4/A8 (cohorts, roster on the Import Service, sessions + QR) · P23 A1/A2/A4 (patterns, elements, richness gate) · P25 A1 kinds `queue_ops` + `stakeholder_roleplay` + `investigation` |
| W3 | P26 A1–A2 (copilot write tools, read-only first, then drafts) · P21 A1/A2/A4/A7 (decks, grammar, presenter, AI deck builder) · P25 A2 (v3 experience layer) + A5 (playtest harness) · P20 A6 (AI assessments) |
| W4 | P25 A4 migration (usage order) + A7 exemplars · P21 A3/A5 (live cards + real-time) · P22 Masar · P19 A6/A7 · P25 A3 modes (instructor-led, teams) |
| W5 | P20 A4 (inbox + AI replies) · P19 A9–A11 · P23 A3/A6/A7 · P26 high-risk tools (money, publish, imports, sends) behind approvals + MFA · ADR licence scanning + SBOM |

## 3. Hard rules (any violation blocks the merge)
1. **Extend, never fork, never delete.** One import service, one email system, one assistant (Masar), one card engine, one simulation engine, one payment flow, one entitlement engine, one admin chat.
2. **No thin cards.** Every generated card passes the P23 richness gate and the P16 Quality Bar. EN/AR parity.
3. **No slides or PowerPoint** for program lectures. Decks only (P21).
4. **Simulations:** numbers come only from deterministic models. The LLM writes narrative and dialogue only. v1 stays runnable until its v3 version is published. History and certificates are preserved.
5. **Prices:** free-form by the owner. Price points are guidance only. Paid orders and active subscriptions are never repriced.
6. **Send modes everywhere** (off / draft / approve each / approve batch / auto). Never auto for money, disputes, complaints, legal or sponsors. Unsubscribe and consent are honoured.
7. **Copilot and AI:**
   - no access to secrets;
   - no deletion of user data, no refunds, no role changes;
   - money, publish, imports, sends and flags need approval + step-up MFA;
   - untrusted content can never trigger tools.
8. **Secrets** (mailboxes, service-account JSON, vault): encrypted, write-only, masked, changed only with MFA, audited.
9. **Isolation:** cohort-scoped queries, with tests per endpoint. Answer keys, internal items and instructor-only content never reach learner or audience payloads.
10. **Adults only** (the 18+ gate stays). GPL/AGPL projects are used as patterns or separate services only. Verify every licence at adoption.
11. Every slice ships behind its kill switch and is **switched ON after its post-deploy check**. Release notes include "WHAT THE OWNER WILL SEE NOW" with URLs and the role to use.

## 4. Gates (proof, not words: URLs + screenshots + test output)
- **P24:**
  1. A 50-row paste is imported (invite + enrol + tag), then undone.
  2. A mailbox pool with schedules works.
  3. A weekly tips series runs in approve-each mode.
  4. The promo field is hidden globally and shown for one product.
  5. A custom price of 275 EGP is bought in sandbox.
- **P20 / P19 / P21 / P22 / P23:** the gates in their files.
- **P25:**
  1. All 10 kinds are implemented.
  2. 22 exemplars pass the playtests.
  3. The first 30% of existing simulations are migrated.
  4. One instructor-led run with rounds and a class debrief.
- **P26:** from the chat, the owner creates a course draft, a bundle, a simulation draft, a cohort import and promo codes, with approvals and one undo.

## 5. Reporting (Arabic, every 3 hours, same format)
- the agent table;
- wave progress;
- both percentages;
- what I can see now (URLs);
- migrated simulations (x / total);
- blocked items (what you need from me).

Start now with §1, then W1.
