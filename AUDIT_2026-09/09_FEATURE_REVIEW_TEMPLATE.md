# 09 — Feature Review Template

Use this to mark each feature. Fill in the **Decision** column, then hand it back and I'll execute.

**Decision options:** `KEEP` (leave as-is) · `POLISH` (works, needs UI/consistency pass) · `FIX` (has a bug) · `BUILD` (missing, build it) · `REDO` (rebuild) · `CUT` (remove)

---

## Backend features

| Feature | Current status | Your decision | Notes |
|---------|---------------|:-------------:|-------|
| AI course generation | REAL (gate advisory) | | |
| Publish quality gate | Advisory — doesn't block | | (recommend FIX) |
| Simulations (static+dynamic) | REAL | | |
| AI Coach / Masar | REAL | | |
| Knowledge / concept graph | REAL | | |
| Gamification | REAL | | |
| Careers / roadmaps | REAL | | |
| Certificates | REAL | | |
| Payments / checkout | MISSING | | (recommend BUILD) |
| Notifications + email | REAL (verify scheduler) | | |
| Admin Control Center | REAL | | |
| Bedrock model routing | Hardcoded catalog | | (recommend FIX) |
| Card floor 30 vs 35 | Inconsistent | | (recommend FIX) |
| Legacy course_generator | Dead path | | (recommend CUT) |

## Frontend pages / areas

| Area | Current status | Your decision | Notes |
|------|---------------|:-------------:|-------|
| Landing | Good, Featured section disabled | | |
| Dashboard | Built | | |
| Course catalog / detail / player | Built | | |
| Simulations pages | Regime-B (ugly) | | (recommend POLISH) |
| MyCareerPath / roadmaps | Inline hex (ugly) | | (recommend POLISH) |
| Pricing | Regime-B, no checkout | | |
| Profile | Good; OAuth linking stubbed | | |
| Admin pages | Work; inline API, cosmetic guard | | |
| Auth flows (login/register/reset/MFA) | Built | | |
| Route/admin guards | Inconsistent, per-page | | (recommend REDO) |
| Design consistency (Regime A vs B) | Split | | (recommend POLISH) |
| RTL / Arabic layout | Central OK, Regime-B gaps | | |

## Arabic / bilingual

| Item | Current status | Your decision | Notes |
|------|---------------|:-------------:|-------|
| Arabic engine (infra) | DONE this session | | |
| Arabic content populated | 0% | | (recommend BUILD via backfill) |
| Human review workflow | Not set up | | |
| Frontend AR (ar.json, RTL) | Mostly done | | |

## Cleanup

| Item | Your decision |
|------|:-------------:|
| Delete stale git branches | |
| Archive ~140 status docs | |
| Delete dead components | |
| Strip console.* | |
| Delete views_admin.py.disabled | |

---

### Free-form: features you want that aren't listed here
_(add any new features / changes you have in mind — I'll fold them into the plan)_

-
-
-
