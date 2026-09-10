# 08 — Prioritized Action Plan

Sequenced so each phase unblocks the next. Effort: S = <½ day, M = 1-2 days, L = 3-5 days.

---

## P0 — Must fix before any launch

| # | Task | Effort | Status | File(s) |
|---|------|--------|--------|---------|
| 1 | **Make publish quality gate blocking** — return 422 on blocking issues, keep draft; add `force` override | S | ✅ DONE | `courses/views_ai_generator.py` |
| 2 | **Rotate leaked AWS key + scrub git history** | M | ⏳ needs you (IAM console access) | IAM + `git filter-repo` |
| 3 | **Payment/checkout** — provider decision + Order/Transaction models + checkout endpoint + webhook + entitlement | L | ⏳ needs provider decision | new `payments` app |
| 4 | **Frontend: add `<ProtectedRoute>` + `<AdminRoute>`** — replace 3 per-page patterns; fix `Profile.tsx:200` | M | TODO | `App.tsx`, new `components/ProtectedRoute.tsx` |

## P0 — Frontend consistency (the "ugly" fix)

| # | Task | Effort | File(s) |
|---|------|--------|---------|
| 5 | Migrate Regime-B pages to shadcn + semantic tokens | L | `Simulations`, `SimulationHistory`, `SimulationDetail`, `SimulationPlayer`, `MyCareerPath`, `Pricing`, `AdminUsers` |
| 6 | Replace inline hex with tokens | S | `MyCareerPath.tsx`, `Leaderboard.tsx` |
| 7 | Replace native `<select>` with shadcn `<Select>` | S | `Simulations.tsx:136-203` |

## P1 — Important

| # | Task | Effort | File(s) |
|---|------|--------|---------|
| 8 | **Populate Arabic content** — `arabic_engine backfill --all` (needs Bedrock creds) + human review flagged jobs | M | management command |
| 9 | **Dynamic Bedrock model discovery** — wire `check_bedrock_models.py` logic into `ModelRouter` | M | `services/ai_service.py` |
| 10 | Unify card floor to 35 (endpoint + bulk) ✅ DONE. Legacy generator delete deferred — still used by admin/commands (see 06 #6) | S | `views_ai_generator.py` ✅ |
| 10b | Removed deprecated allauth settings (silenced Django deprecation warnings) ✅ DONE | S | `config/settings/base.py` ✅ |
| 11 | Verify RQ worker + scheduler run in prod (digest/streak/translation) | S | infra + `docker-compose.yml` |
| 12 | RTL sweep — logical properties on Regime-B pages | M | same 7 pages |
| 13 | Extract typed `adminApi` module | S | `frontend/src/api/` |

## P2 — Cleanup / hygiene

| # | Task | Effort |
|---|------|--------|
| 14 | Delete dead components (extra Masar/character, `TourTestButton`); consolidate skeletons/spinners | S |
| 15 | Strip production `console.*` (or gate behind DEV) | S |
| 16 | Delete `views_admin.py.disabled` | S |
| 17 | Archive ~140 status docs into `docs/_archive/`; this folder = source of truth | S |
| 18 | Re-enable or remove Landing Featured Courses; build/remove Profile OAuth linking | S |

## P3 — Polish

| # | Task |
|---|------|
| 19 | a11y: focus-visible rings on native controls, alt text sweep |
| 20 | Endpoint/permission integration tests (backend test coverage is service-heavy) |
| 21 | Certificate template management UI |
| 22 | Arabic-aware search |

---

## Suggested execution order (2–3 week sprint)

**Week 1:** #1, #2, #4, #5 (start), #10 — governance + safety + guards + begin page migration.
**Week 2:** #5 (finish), #6, #7, #8, #9 — finish frontend consistency + Arabic content + dynamic models.
**Week 3:** #3 (payments) as a focused stream + #11–#18 cleanup in parallel.

Payments (#3) is the biggest single item — consider running it as an independent parallel workstream from day 1 since it's decoupled from the rest.

---

## After you review the feature list
Once you share which features to keep/cut/redo (use `09_FEATURE_REVIEW_TEMPLATE.md`), I'll turn the chosen items into concrete edits across backend + frontend.
