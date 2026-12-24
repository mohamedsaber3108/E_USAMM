# Close-out proof for rows 2, 5, 6, 8, 14, 19, 20, 21

Written 2026-12-23 from main `d3c5e5f` (live: `6ebb6fa`). Updated 2026-12-24 from main `ad0f499` (RG7). Every test below was run on this checkout, one command per group.
The "On" box of the rule in `CLOSEOUT_CHECKLIST.md` (flag ON in production plus a passed smoke test) cannot be read from the repo.
Where a flag decides it, the row is ⏳ with one owner step. Nothing here was run on the live server.

Test command used (backend): `env SECRET_KEY=local-test-only-not-secret DJANGO_SETTINGS_MODULE=config.settings DEBUG=True /home/ec2-user/.venvs/eusam/bin/python backend/manage.py test <labels> --noinput`
Frontend: `npm --prefix frontend test -- --run <files>`

## Summary

| row | what | code | wired | tests | live (6ebb6fa) | on | status |
|---|---|---|---|---|---|---|---|
| 2 | Programs hub | yes | yes | 101 OK | yes | `PROGRAMS_*` flags unproven on | ⏳ owner |
| 5 | Sponsor proposals B8a | yes | **page PR #570** | 39 OK | yes | `PROGRAMS_SPONSORS_ENABLED` | ⏳ owner flag |
| 6 | Cards replace slides | yes | yes | 92 OK (4 skipped) | yes | `DECKS_ENABLED`, live flags | ⏳ owner |
| 8 | AI Cost Control Center | yes | yes | 92 OK | yes | no flag; no budget rows set | ⏳ owner (OA-24) |
| 14 | Sim kinds play-through | yes | yes | 121 BE + 13 FE OK | yes | `SIM_V3_KINDS_ENABLED` | ⏳ owner flag |
| 19 | Super Admin control plane | yes | yes | 56 OK | yes | `ADMIN_ACCESS_ENABLED` | ⏳ owner |
| 20 | 18+ gate | yes | yes | 37 OK | yes | needs server value `AGE_GATE_EFFECTIVE_AT` | ⏳ owner confirm |
| 21 | Gamification | yes | yes | 59 OK | yes | `LEADERBOARD_NEARBY_ENABLED`, `LEAGUES_ENABLED` | ⏳ owner |

## Row 2. Programs hub (programs, cohorts, sessions, certificates)

- Code: `backend/api/programs/` (models, views, `urls.py`, `cert_rules.py`, `cohort_automations.py`).
- Wired (frontend `App.tsx`): learner `/programs`, `/programs/:slug`, `/programs/:slug/cohorts/:cohortId/path`, `/teach/cohorts/:cohortId`; staff `/admin/programs`, `/admin/programs/certificates`, `/admin/programs/certificates/overview`, `/admin/programs/cohorts`, `/admin/programs/:id/cohorts/:cid`, `/admin/programs/builder`, `/admin/programs/masar`.
- Tests: `api.programs.tests_api api.programs.tests_cohorts api.programs.tests_cert_rules api.programs.tests_dashboard`: 101 tests OK. Frontend `src/pages/AdminPrograms.test.tsx`: 2 OK.
- Flags (env only, from `programs/flags.py`): `PROGRAMS_ENABLED` is the parent. Each of `PROGRAMS_COHORTS_ENABLED`, `PROGRAMS_CERT_RULES_ENABLED`, `PROGRAMS_DASHBOARD_ENABLED`, `PROGRAMS_LEARNER_PATH_ENABLED`, `PROGRAMS_MATERIALS_ENABLED`, `PROGRAMS_VERSIONS_ENABLED`, `PROGRAMS_AUTOMATIONS_ENABLED` needs it. `LAUNCH_STATE.md` lists all as off (env only).
- Missing: the production value of each flag.
- Owner step: read `https://edu.usamif.com/admin/feature-flags` and `sudo grep PROGRAMS_ /etc/eusam/flags.env`, paste the output. Kiro then writes the smoke steps for the flags that are off (page checks above).

## Row 5. Sponsor proposals (B8a)

- Code: `programs/models_proposal.py`, `programs/proposals.py`, `programs/views_proposals.py`, migration `programs/0021_sponsor_proposals.py`.
- Wired: API and frontend. `programs/urls.py` lines 112 to 114: `admin/sponsors/<id>/proposals/`, `.../proposals/ai-draft/`, `admin/sponsor-proposals/<id>/`. Frontend page `AdminSponsorProposals.tsx` added in PR #570.
- Tests: `api.programs.tests_proposals api.programs.tests_sponsors`: 39 OK.
- Flag: `PROGRAMS_SPONSORS_ENABLED` (needs `PROGRAMS_ENABLED`). Production value unknown.
- Owner step: turn on `PROGRAMS_SPONSORS_ENABLED`, open `/admin/sponsors/1/proposals`, paste the result.

## Row 6. Cards replace slides (decks, live decks)

- Code: `backend/api/decks/` (models, views, `live.py`, `realtime.py`, `handout.py`, `ai_builder.py`).
- Wired: learner `/decks/:deckId`, `/join`, `/join/:code`; staff `/admin/decks`, `/admin/programs/:id/deck-settings`.
- Tests: `api.decks.tests api.decks.tests_live api.decks.tests_realtime api.decks.tests_e6`: 92 OK, 4 skipped. Frontend `AdminDecks.test.tsx`: 13 OK.
- Not proven: the 4 skipped tests (realtime channel tests). `LIVE_REALTIME_ENABLED` needs the channels package on the server.
- Flags (env only, `decks/flags.py`): `DECKS_ENABLED`; live sessions need `DECKS_ENABLED` and `LIVE_REALTIME_ENABLED`; room points need those two plus `ROOM_POINTS_ENABLED`. Production values unknown.
- Owner step: paste `sudo grep -E "DECKS|LIVE_|ROOM_" /etc/eusam/flags.env`.

## Row 8. AI Cost Control Center

- Code: `backend/services/ai_budget.py` (`breach`, `legacy_breach`), `backend/services/ai_limits.py`, `backend/services/ai_service.py` (`_call_api` at line 859 calls the budget gate at line 885; `_call_api_with_fallback` at line 909).
- Wired: staff `/admin/ai-control`. Tabs in `AdminAIControl.tsx`: credentials, routes, switches, budgets, limits (super admin only, the API enforces it too), status.
- Tests: `api.admin_ai.tests_ai_budgets api.admin_ai.tests_ai_limits api.admin_ai.tests_ai_switches_routes`: 92 OK. Cap in `_call_api`: `api.admin_ai.tests_ai_budgets.EnforcementTests.test_breach_refuses_with_friendly_text_and_no_model_call` (checks `_call_api` and `_call_api_with_fallback`, model never called) and `test_invoke_model_makes_no_bedrock_call_on_breach`. Frontend `AdminAIControl.test.tsx`: 19 OK.
- No flag decides this row. With no budget row nothing is blocked: the test class says "nothing is seeded".
- Missing (owner): set the real daily and monthly caps (OA-24 AI budget review). Until then there is no cap in force.

## Row 14. Sim kinds play-through (P25-F)

- Code: `backend/api/simulations/engine/kinds_v3.py`, `frontend/src/features/simplay/` (KindRun, DecisionTreePlay, NegotiationPlay, ResourceAllocationPlay, KindDebrief).
- Wired: learner `/simulations/kinds/:scenario`. Route in `App.tsx` line 281. Page `SimulationKinds.tsx` loads `KindRun` with the scenario param.
- Tests (backend): `api.simulations.tests_engine_kinds_v3 tests_engine_kinds_v3_batch2 tests_engine_kinds_v3_batch3 tests_engine_kinds_v3_batch4`: 121 tests OK. Covers decision_tree, negotiation, resource_allocation kinds, action validation, scoring, and debrief.
- Tests (frontend): `src/features/simplay/kinds.test.tsx`: 13 tests OK. Covers all three play components, KindRun flow from start to debrief, API calls, error handling, and Arabic translation.
- Kinds tested: `decision_tree` (customer_data_leak), `negotiation` (job_offer), `resource_allocation` (budget allocation).
- Flag: `SIM_V3_KINDS_ENABLED` (env only). Page exists (#556 merged in RG6) but flag is OFF. Production value unknown.
- Owner step: turn on `SIM_V3_KINDS_ENABLED`, open `/simulations/kinds/customer_data_leak`, click "Start", make a choice, verify the debrief shows. Good: score displayed, tips shown.

- Code: `backend/api/access/` (roles, directory, grants). The audit log and feature flags backends were not traced file by file; their pages and frontend tests are listed below.
- Wired: `/admin/access/roles`, `/admin/access/directory`, `/admin/access/export`, `/admin/audit-log`, `/admin/feature-flags`.
- Tests: `api.access` 56 OK. Frontend: `AdminRoles` 5, `AdminAuditLog` 8, `AdminFeatureFlags` 19: all OK.
- Flag: `ADMIN_ACCESS_ENABLED` gates the roles, directory and export API (READY in `LAUNCH_STATE.md`; smoke test in `SMOKE_TESTS.md` section 3). Audit log and feature flags page have no flag.
- Owner step: turn on `ADMIN_ACCESS_ENABLED` with the line in `SMOKE_TESTS.md`, open `/admin/access/roles`, paste the result.

## Row 20. 18+ gate

- Code: age confirmation in `backend/api/users/` sign-up paths (direct, Cognito, GitHub, social). The cutoff is `AGE_GATE_EFFECTIVE_AT` (`settings/base.py:740`, default empty).
- Tests: `api.users.tests_age_gate_r2 api.users.tests_age_gate_r4 api.users.tests_age_gate_r5 api.users.tests_age_gate_social`: 37 OK. Key names: `test_created_after_cutoff_without_flag_is_blocked`, `test_new_user_without_flag_is_blocked` (social), `test_new_account_without_flag_is_blocked` (GitHub), `test_register_refuses_string_false`, `test_cutoff_unset_fails_closed`.
- Behaviour to know: with the cutoff unset, first sync **fails closed** (new accounts are refused), so the server must hold a real ISO date.
- Missing (owner): confirm the server value: `sudo grep AGE_GATE_EFFECTIVE_AT /etc/eusam/flags.env /etc/eusam/*.env` and paste the date (not any secret).

## Row 21. Gamification, leaderboards, leagues, XP rules

- Code: `backend/api/gamification/` (`leaderboard_view.py`, `leagues.py`, `leagues_view.py`, `leaderboard_privacy.py`, XP rules).
- Wired: learner `/leaderboard`, `/leagues`; staff `/admin/xp-rules`, `/admin/leaderboard-analytics`.
- Tests: `api.gamification.tests_leaderboard_nearby tests_leagues tests_xp_rules tests_xp_rules_admin tests_leaderboard_privacy`: 59 OK. Frontend: `AdminXpRules` 8, `Leaderboard.nearby` 7, `Leagues` 4: OK.
- Flags: `LEADERBOARD_NEARBY_ENABLED` (READY, smoke test in `SMOKE_TESTS.md` section 2). `LEAGUES_ENABLED` is env only; its tests and page pass, so it can move to READY with this smoke check: log in as a learner, open `https://<site>/leagues`, good = the league table shows; off = no league.
- Owner step: turn on the two flags one per run and paste the results.

## What was not checked

- No flag value in production. No page opened in a browser. No frontend test beyond the files named.
- The 4 skipped deck tests (row 6) are a real gap, not proof.
