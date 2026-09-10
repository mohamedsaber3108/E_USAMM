# 01 — Executive Summary

**Verdict:** E-USAM is a large, mostly-functional bilingual EdTech platform. The backend is ~85% real. The frontend has a strong foundation but inconsistent execution. The gaps that matter for launch are: **payment checkout (missing)**, **publish quality gate that doesn't block (bug)**, **frontend visual consistency (redesign)**, and **Arabic content coverage (0% populated, engine now built)**.

---

## What is REAL and working (backend)

| Feature | Status |
|---------|--------|
| AI course generation (min-35 cards, knowledge-cited) | ✅ REAL, wired to admin endpoint |
| Simulations — static + dynamic AI modes | ✅ REAL |
| AI Coach / Masar (real Bedrock calls, not placeholder) | ✅ REAL |
| Knowledge / concept graph as evidence source | ✅ REAL |
| Gamification (XP, badges, streaks, challenges, leaderboard) | ✅ REAL, event-driven engine |
| Careers / roadmaps / milestones | ✅ REAL |
| Certificates (PDF + QR + verification endpoint) | ✅ REAL |
| Notifications + SES email + RQ digest/streak tasks | ✅ REAL |
| Admin Control Center (AI chat, ops) | ✅ REAL |
| Model router with fallback chains + shadow model | ✅ REAL (but hardcoded catalog — see bugs) |
| Unified Arabic Engine (built this session) | ✅ REAL, wired + verified |

## What is MISSING or PARTIAL

| Gap | Severity |
|-----|----------|
| **Payment / checkout** — no Stripe/Paymob, paid enrollment just returns HTTP 402 | 🔴 P0 for monetization |
| **Publish quality gate is advisory, not blocking** — courses publish even with blocking issues | 🔴 P0 governance bug |
| **Bedrock model list hardcoded** — violates dynamic-discovery directive | 🟠 P1 regression |
| **Arabic content = 0% populated** — engine exists, data not generated | 🟠 P1 launch blocker for AR |
| **Card-floor inconsistency** (30 vs 35 across 3 files) | 🟡 P2 |
| **Two course generators coexist** (legacy min-30 unwired) | 🟡 P2 dead path |

## Why the frontend "looks ugly" (it's fixable)

The design system (`index.css` + `tailwind.config.ts`) is **actually well-built** — full HSL token set, dark mode, type scale, animations, RTL rules. The problem is **inconsistent adoption**:

- **~60% of pages** use shadcn/ui + semantic tokens → look clean (Login, Register, Profile, FAQ, RoadmapDetail).
- **~40% of pages** bypass it with hardcoded `bg-gray-50`, `bg-blue-600`, inline hex, and native `<select>`/`<input>` → look inconsistent and break dark mode (Simulations, SimulationHistory/Detail/Player, MyCareerPath, Pricing, AdminUsers).

Fix = migrate the Regime-B pages to the existing design system. No new design system needed.

## Git / branch reality

`main` is the canonical branch and is **ahead of every other branch** (all others are 373–398 commits behind). Nothing significant is unmerged — only 3 tiny branch-only commits (silk guard, seed scripts, a phase-0 plan doc). **No merge is required.** See `02_GIT_AND_BRANCH_STATE.md`.

## Priority order (full detail in 08_ACTION_PLAN.md)

1. **P0 — Governance & money:** make publish gate blocking; decide payment provider + integrate checkout.
2. **P0 — Frontend consistency:** migrate the 7 Regime-B pages to the design system; add `<ProtectedRoute>`/`<AdminRoute>`.
3. **P1 — Arabic:** run `arabic_engine backfill --all`; wire dynamic Bedrock discovery.
4. **P1 — Cleanup:** delete dead components, strip console.*, remove `.disabled`/legacy generator, unify card floor.
5. **P2/P3 — Polish:** OAuth account-linking, typed adminApi, single skeleton/spinner, a11y focus states.
