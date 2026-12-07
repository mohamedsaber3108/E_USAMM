# eusam remaining work, 2026-12-05

Main `bcd0f21`. Live frontend `bcd0f21` (deployed 2026-12-05; server was e63d9e4 before, clean tree). Backend unchanged: same code as e63d9e4, no runtime change. Evidence: owner server output and chat-3 checks at 14:52 UTC (home 200, new bundle `index-MJsd2U6-.js` and `index-B_18-PzY.css`, skip-link code in JS, health healthy, backend healthy, worker, db, redis up). Nothing here is built by this file. Source: `.usam-ops/plan/PRS.md` "Remaining rows" (counts there: blocked by owner 47, in review 6, queued 133), the unmerged branches, DEPLOY_AUDIT_2026-12-04.md.

Size: S under 1 h, M about a day, L several days.

## Not deployed

| Item | Kind | Priority | Size | What it needs |
|---|---|---|---|---|
| Disk is 95-96% full on `the production host` (2.9G free of 58G) | ops risk | P1 | S | Owner finds what is big (`df -h /`, `sudo du -xh / --max-depth=2`) and frees space with OK. Delete nothing without the owner. A full disk can stop the build, docker and the database. |
| npm audit triage: 31 vulnerabilities in frontend packages (15 moderate, 13 high, 3 critical) | security | P1 | M | Run `npm --prefix frontend audit`, sort by runtime vs build-only, fix by PR. Not done here. |
| Owner browser checks after the 2026-12-05 deploy: skip link (Tab once), focus moves to main, Archived badge on /admin/courses | not verified | P1 | S | Owner does DEPLOY_NOW-FOLLOWUP-3 step 8 in a private window, English and Arabic, and writes the result. #81 and #83 are deployed, not yet seen. |
| Per-feature live checks for everything in live e63d9e4 | not deployed (unverified) | P1 | S | The owner runs the "Live check after deploy" lines in DEPLOY_BATCH.md and writes the results. None are recorded. |
| By-hand nginx CSP change for self-hosted fonts (#49) | not deployed | P2 | S | Owner confirms it was done. No file says so. The homepage sends no CSP header today (parked). |
| `TRUSTED_PROXY_IPS`, gunicorn on 127.0.0.1:8002, NUM_PROXIES, cron line for the AI probe | not deployed | P2 | S | Owner confirms each server step from DEPLOY_BATCH.md. Not recorded. |
| Release 1.2 deploy must set `AGE_GATE_EFFECTIVE_AT` in the `/etc/eusam` env (deploy time, ISO 8601 UTC) and give the backend IAM role `cognito-idp:AdminGetUser` (PR 223, 18+ gate) | not deployed | P1 | S | Owner sets both at deploy. Unset means every new local row needs the 18+ flag at Cognito login (fails closed). Without AdminGetUser, old Cognito accounts with no local row are also asked. |
| `docs/reset_migrations_clean.sh` line 62 holds a default admin password written in the script (value not repeated here) | security | P2 | S | Owner decides: remove it, or read it from an env variable. Found by the P00 review and the PR 92 round 2 check. |

## Not merged (branches kept, none deleted)

| Item | Kind | Priority | Size | What it needs |
|---|---|---|---|---|
| #67 `eusam/fix-sec11-part2` (probe of every route, tests) | not merged | P1 | S | Review round 4 on 2ccc97b, then judges. 6 dead routes it found are a follow-up. |
| #69 `eusam/fix-health-errors` | not merged | P1 | S | Reviewer APPROVE is done. Needs judges and a tester, then merge. |
| #82 `eusam/fix-refresh-blacklist` | not merged | P1 | S | Reviewer and judges. Security fix for refresh token reuse. |
| `eusam/fix-sec11-lows` (no PR number found) | not merged | P2 | S | Open the PR, then review. Branch is 1 commit. |
| #74 `eusam/fix-admin-users-lows`, #76 `eusam/feat-admin-users-part2` | not merged | P2 | S | Judges and a tester. Merge #74 first. |
| #80 `eusam/feat-mode-change-notice` | not merged | P2 | S | Judges and a tester. |
| `eusam/feat-motion-part2` (#70 or #71) | not merged | P2 | S | Find which PR number it is. Judges and a tester. |
| #73 `eusam/feat-practice-standard` | not merged | P2 | M | Judges and a tester. Has migration practice 0003: needs backup and a migration step in a deploy sheet. |
| #77 `eusam/feat-practice-standard-page` | not merged | P2 | S | Merge #73 first. It stacks on #73. |
| `eusam/test-practice-legal-coach` (#11), `feat/masar-no-auto-enrol` (#1) | not merged (superseded) | P3 | S | Owner may close both. Content is in main via #14 and #5. |
| Old-team and archive branches (`production-ready`, `setup/local-development`, `fix/phase-0-critical-fixes`, `local/*`, `archive/*`) | not merged | P3 | S | Owner decision: keep as archive, or close. Not reviewed. |
| #67 and others: the DEPLOY sheet for the open PRs | not deployed | P2 | M | A new sheet after each merge. The follow-up sheet covers only fec3b88. |

## Not built

| Item | Kind | Priority | Size | What it needs |
|---|---|---|---|---|
| SEC-10 part 2: idle limit, revoke on password reset | not built | P1 | M | Build. MFA part is blocked (below). |
| SEC-11 rest: silent excepts in files of open PRs, split ai_service, 6 dead routes, stale worktrees | not built | P1 | M | Build after #67 and the lows branch merge. |
| Legacy answer-key leak: `CardSerializer` and `CardWithProgressSerializer` (`backend/api/courses/serializers.py`) send `details.correctAnswer` to every client, so quiz answers can be read before answering (found in the P02 audit, PR 114) | security | P1 | M | After P02 tasks 1-3 land, a separate PR strips `correctAnswer` (and other server-only keys) from the legacy serializers for non-staff users and moves the legacy `CoursePlayer` to server-side grading. |
| Legacy practice answer leak: `PracticeProblemDetailSerializer.expected_output` (`backend/api/practice/serializers.py`) is sent to every client, and the browser match in `frontend/src/components/CodeSandbox.tsx` depends on it (P14 plan fact 3) | security | P1 | M | Later P14 task: add a server-side match endpoint, move `CodeSandbox` to it, then drop the field. Not changed in slice 1 because the browser match needs it. |
| Legacy practice pays XP again on every repeat pass (keyed by attempt id in `backend/api/practice/views.py`). The new P14 path pays once per instance (P14 plan fact 6, ADR-P14-005) | not built | P2 | S | Owner decides whether to change legacy. Record only; legacy is unchanged. |
| SEC-12, SEC-16, SEC-19, SEC-22, SEC-23 (deploy dry-run, secrets, standing rules, licence register, crew tooling) | not built | P2 | M | Build. |
| SEC-15 part 2: data-flow record | not built | P2 | S | Build. |
| TST-04 CI back to green and one local gate | not built | P1 | M | Actions jobs ended with 0 steps on the owner account. Needs a fix or the local gate as policy. |
| TST-05, 06, 07, 08, 10, 14, 15, 16, 17, 18, 19 | not built | P2 | L | Build. axe, Playwright journeys, route smoke, AI eval gate, recovery tests, RTL QA. |
| Baselines: tsc 72 errors, ESLint 161 errors, 1 old backend error, 2 monthly_report month-boundary tests | not built | P3 | M | Burn-down PRs. Old on main. |
| Frontend tsc debt: `npx tsc --noEmit -p tsconfig.app.json` reports older type errors in files such as Dashboard, AdminNotifications, BundleDetail, AuthContext, MasarCompanion, CourseDetail (found in the PR 111 review; none in new files) | not built | P2 | S-M | Fix in a separate cleanup PR. |
| Approvals carry-overs from the PR 110 review, for the slice that wires execute and expiry: N2 `mark_executed` does not check the caller's permission; N3 an expired row's audit uses `requested_by` as actor; N4 an approved request can still execute after `expires_at` | not built | P2 | S | Fix in the execute and expiry slice, with tests. |
| Journey attempt locking is proven only one after another on SQLite (SQLite ignores `select_for_update`) (PR 108 review) | not built | P3 | S | Run a concurrent test on Postgres. |
| Log scrubber and AIBudget check constraints were tested on SQLite only (PR 109) | not built | P3 | S | Check on Postgres. |
| `ai_credentials.resolve()` has a 30-second TTL cache (PR 116 review). It delays pickup of a rotated key | not built | P3 | S | Test rotation with patched time. |
| Unused `BedrockClient` attributes `aws_access_key` and `aws_secret_key` in `backend/services/ai_service.py` (PR 116 review) | not built | P3 | S | Remove them. |
| `resolve()` reads the database on every `.client` access when `AI_VAULT_ENABLED` is on (PR 116 review) | not built | P3 | S | Cache the read or measure the cost. |
| On the resolve "none" path, `_bedrock_runtime` is not cleared, so a stale client stays in memory (PR 116 review) | not built | P3 | S | Also clear `_bedrock_runtime` on that path. |
| Quiz cards: a variant that needs another top-level display key must be added to `QUIZ_ALLOWED_KEYS` in `services/card_public.py` (PR 119) | not built | P3 | S | Add the key when such a variant is built. |
| `boss_challenge` and `skip_if_known` server-only key names are guesses until their schema exists (PR 121) | not built | P3 | S | Check the names when the schema lands. |
| `LearnPlayer` does not read the review link `?card=` yet (PR 120) | not built | P3 | S | Read the param and open that card. |
| ai_workspace chat and hint put raw card details, including the answer key, into the LLM prompt (`backend/api/ai_workspace/views.py` about lines 148 and 301, `templates.py` about 204, `services/ai_context.py` about 179). A learner could coax the answer out (PR 123 review) | security | P2 | S | Strip server-only keys (`services/card_public`) before building the chat and hint prompts. Only evaluate may see the key. Fix in progress on branch `eusam/fix-ai-workspace-prompt-keys`. |
| `validate_details` does not check that Arabic and English option counts match when a card is written (PR 121 review) | not built | P3 | S | Add the check. |
| No results endpoint, so a reopened finished quiz in the legacy player cannot show green and red (PR 123) | not built | P3 | M | Build a results endpoint and use it in the legacy player. |
| The complete response has both `is_correct` and `correct` (PR 123) | not built | P3 | S | Deprecate one. Suggest dropping `correct`. |
| Frontend has no special message for 409 `card_not_revealed` (PR 123) | not built | P3 | S | Add a clear message for that code. |
| Health: a failed migrations check is not cached, so each probe repeats it (PR 127) | not built | P3 | S | Cache a failed migrations check for 10-15 s. |
| Dockerfile: `ARG GIT_SHA` sits before the apt layer, so each new sha rebuilds that layer (PR 127) | not built | P3 | S | Move `ARG GIT_SHA` after the apt layer. |
| Deploy block does not compare the deployed commit with the expected sha (PR 127) | not built | P3 | S | Add the compare step to the deploy block. |
| `card_public` strips `right` even when its value is a list or dict (PR 128) | not built | P3 | S | Strip `right` only when its value is not a list or dict. |
| A direct `strip_server_only` call may remain in the chat view (PR 128) | not built | P3 | S | Confirm none is left. |
| Reveal and gamification may take a lock before `CardProgress` (PR 128) | not built | P3 | S | Confirm they take no lock before `CardProgress`. |
| ops `requires_approval` uses `context` without a None guard (PR 131) | not built | P3 | S | Use `context or {}`. |
| Admin system health: the Arabic text has no render test (PR 136) | not built | P3 | S | Add a test that renders the Arabic. |
| Admin system health: `StatusBadge` is defined inside render (PR 136) | not built | P3 | S | Move `StatusBadge` out of render. |
| Knowledge: the public collection list still shows `source_count` with the flag off (PR 137) | not built | P3 | S | Hide it when the flag is off, or note it is intended. |
| Knowledge: tags and for-content show titles with the flag off (PR 137) | owner decision | P3 | S | Decide if intended. |
| Knowledge: the axios 401 handler may redirect before the not-available state shows (PR 137) | not built | P3 | S | Check and fix the order. |
| `card_from_model` runs a `.exists()` query per card, an N+1 (PR 144 review) | not built | P3 | S | Follow-up PR: fetch the needed ids in one query and reuse them. |
| Simulation inputs: noise and start values are not validated, and the number of equations and variables is not capped (PR 138 review) | not built | P2 | S | Follow-up PR: validate noise and start values, and cap equations and variables. A large input can use too much CPU or memory. |
| `LocalCounter` has no size cap and no eviction, so it can grow without limit (PR 139 review) | not built | P2 | S | Follow-up PR: add a cap and eviction. |
| `AI_FALLBACK_PREFIXES` does not list `/api/v1/ai/` (PR 139 review) | not built | P2 | S | Follow-up PR: add `/api/v1/ai/` to `AI_FALLBACK_PREFIXES`, with a test. |
| No test that email case does not change the rate-limit key (PR 139 review) | not built | P3 | S | Follow-up PR: add an email case test. |
| The actor name uses `getpass` (PR 140 review) | not built | P3 | S | Follow-up PR: use `pwd.getpwuid(os.getuid()).pw_name` plus `SUDO_USER` instead of `getpass`. |
| No reset test with the flag off (PR 140 review) | not built | P3 | S | Follow-up PR: add a reset test with the flag off. |
| Test name `test_step_up_needed_even_with_flag_off` is misleading (PR 140 review) | not built | P3 | S | Follow-up PR: rename the test. |
| Chunking keeps adding units to a chunk after its characters pass the char cap (PR 143 review) | not built | P3 | S | Follow-up PR: stop adding units once the chunk chars pass the cap. |
| `bulk_create` skips the model checks, with no test or rule (PR 143 review) | not built | P3 | S | Follow-up PR: add a `bulk_create` bypass test, or write a docs rule that readers use `.active()`. |
| `MIN_TOKENS` is unused (PR 143 review) | not built | P3 | S | Follow-up PR: remove `MIN_TOKENS`. |
| Error events have no retention purge job, and the count column is a small integer (PR 146 review) | not built | P2 | S | Follow-up PR: add a retention purge job for error events, and use `BigInteger` for count (needs a migration, backup first). |
| PR 149 review: platform code comes from settings, no hard-coded E-PAY, all gateway paths are guarded | resolved by check | P3 | S | Resolved by check in PR 155. No follow-up. |
| TOTP key encryption: the TOTP secret is not yet encrypted with `secret_box` (ADR-P06-008 risk) | not built | P1 | M | Follow-up PR after PR 104 merges: encrypt the TOTP key with `secret_box`. |
| Gate list before `ADMIN_MFA_REQUIRED` goes on (ADR-P06-008 is not on main, so the list is kept here) | not built | P1 | M | Two gates must pass first: (1) a Postgres parallel lock test (SQLite ignores `select_for_update`); (2) a gate PR on the Django admin and the `IsAdminUser` views, so they cannot skip step-up. Add both to ADR-P06-008 when it lands. Follow-up PR for each. |
| ADM-03, 04 (permission registry, step-up guard) | not built | P1 | L | Build. Role model default taken (owner may change). |
| ADM-06, 07, 12, 14 (feature switch enforcement, AI usage board) | not built | P2 | M | Build. Base merged. |
| ADM-10, 13, 15 to 21, 23, 24, 28 to 31, O19-11f to 11o | not built | P2 | L | Admin modules on real data with RBAC and audit. |
| ADM-22 part 2: admin users page | not built | P2 | M | Branch #76 exists (not merged). |
| FE-23 part 2 (notes, bookmarks, favourites), FE-05, 06, 09, 10, 12, 13, 15, 16, 18, 20, 21, 22 | not built | P2 | L | Build. Visible work. |
| O19-3.1a, 3.1b, 3.3, 3.4, 3.5, 4a to 4c, 5, 7a, 10a, 10c, 10d | not built | P2 | L | Defaults are recorded in PRS.md (owner may change). |
| AI-05, 08 to 20, 23 to 25, 27, 31, 32 | not built | P3 | L | Build. |
| FEAT-01, 03, 05 to 09, 11, 12, 15, 17, 23, 24, 30, 31, 34, 35, 37 | not built | P3 | L | Build. |
| SHC-01 to 09, 11, 12, 15, 16, 18 | not built | P3 | L | Build. |
| Two runtimes and two databases on prod (found in the batch 8 check). Live traffic goes nginx, then 127.0.0.1:8002, then systemd `eusam-backend.service`, then the host postgres `eusam_db` (46 users, 70 courses). The docker stack serves nothing (its `eusam-db` has 1 user). Earlier "deployed and verified" claims checked health only, on the wrong target. RESULT-500 analysed the wrong database | ops risk | P0 | L | Why: deploys and checks aimed at the docker stack prove nothing about live. Follow-up PR: a cutover plan with a data migration (backup first, additive, rehearsed on a copy), then one runtime. Until then every deploy sheet and check must name the systemd service and `eusam_db`. Redo RESULT-500 on `eusam_db`. |
| Live legacy practice trusts the client-reported output and sends `expected_output` to learners (P14 plan, PR 184) | security | P0 | M | Why: a learner can pass without running code and can read the answer. Follow-up PR: P14 T1, after the release 1 migrate. |
| No live rq worker unit | ops risk | P1 | S | Why: queued jobs never run. Follow-up PR: add a systemd unit for the rq worker (and a deploy step) before any job feature is turned on. |
| `django.request` errors do not reach stdout in production | not built | P1 | S | Why: 500 errors are invisible in the service log. Follow-up PR: configure `LOGGING` so `django.request` writes to stdout, with a test. |
| PR 172 lows: (a) a `generate-ai` URL test, since the router shadows it and returns 405, before the override is live; (b) clear the pending override audit when a save fails; (c) re-grep `.update(status=<variable>)`; (d) check callers for the 422 to 400 change | not built | P1 | S | Follow-up PR: one small PR for (a) and (b) with tests, then the grep and caller check for (c) and (d). |
| Catalog cache key uses `hash(frozenset)`, which is random per process (PR 172 area) | not built | P2 | S | Why: each worker builds its own key, so the cache misses across processes. Follow-up PR: use a stable key, such as a sorted tuple joined and hashed with hashlib. |
| Login and Register are not wired to Cognito. `verifyMFA` does not store the tokens it returns | not built | P2 | M | Why: sign-in through Cognito cannot finish. Follow-up PR: wire both pages, store the tokens after `verifyMFA`, with tests. |
| PR 152 lows: use `--memory=1g`; `chmod 700` on the dump directory; warn when the restore has more rows than live | not built | P2 | S | Follow-up PR: all three in the backup and restore script, with a test or a dry-run note. |
| PR 157 lows: a force-with-reason override for custom Bedrock ARNs; bound the DNS and header time inside the deadline | not built | P2 | S | Why: a custom ARN is blocked with no way through, and slow DNS or headers can pass the deadline. Follow-up PR: add both, with tests. |
| PR 155: confirm Django is 5.1 or newer for the `Upper()` unique constraint | not built | P2 | S | Follow-up PR: check the pinned version. If older, raise it or change the constraint. |
| PR 159: drop citations for chunks cut by the total cap | not built | P3 | S | Why: a citation can point to text the model never saw. Follow-up PR: drop them, with a test. |
| PR 161: no safe default for `request_id` in the verbose formatter | not built | P3 | S | Why: a log line outside a request can raise. Follow-up PR: add a default value, with a test. |
| PR 162: future read endpoints must filter by `request.user`; `ConceptMastery` is missing from the data export | not built | P2 | S | Follow-up PR: add `ConceptMastery` to the export. Each new read endpoint gets a check that it filters by `request.user`. |
| PR 165: no per-IP throttle; 429 has no "try again later" message; the minus sign is not inside `bdi` | not built | P3 | S | Follow-up PR: add the throttle, the 429 message (English and Arabic), and wrap the minus sign in `bdi`. |
| PR 167: no learner 403 test | not built | P3 | S | Follow-up PR: add a test that a learner gets 403. |
| PR 168 receipts: no backfill command before `RECEIPTS_ENABLED`; the receipt year uses Cairo time; the next PR that exposes receipts needs an IDOR and escape review | not built | P2 | M | Why: old orders have no receipt, and a wrong year or an open receipt id leaks or misleads. Follow-up PR: a backfill command first, Cairo-time year check, then a review of the receipts-exposing PR. `RECEIPTS_ENABLED` stays off until then. |
| PR 169: fixture contains pk 1; no NaN or inf guard | not built | P3 | S | Follow-up PR: drop pk 1 from the fixture and reject NaN and inf, with a test. |
| PR 170: no bad-spec finish test | not built | P3 | S | Follow-up PR: add a test that finishing with a bad spec fails safely. |
| PR 160: approvals made before PR 160, and any `SECRET_KEY` rotation, make approvals stale | not built | P2 | S | Why: the approval check depends on the key and the old format. Follow-up PR: document it and add a re-approve step to the deploy and rotation notes. Re-request old approvals. |
| minors support (parental consent) -- later, needs legal review | not built | P3 | L | The platform is 18+ only for now (owner ruling 2026-12-06). Supporting under-18 users needs counsel review and a parental-consent flow first. |
| existing users: confirm 18+ on next login -- judges/owner to decide | owner decision | P2 | M | Existing users stay unblocked in the 18+ PR (their `age_confirmed_at` stays empty). Judges or owner decide if they must confirm on next login. |
| wire cognitoLogin into a real screen (P1; the 202 path is unreachable until then) | not built | P1 | M | Login.tsx calls `/auth/login/`. Nothing calls `cognitoLogin`, so the Cognito `age_confirmation_required` 202 path cannot be reached. Follow-up PR: wire a screen, with tests. |
| verifyMFA sends no age_confirmed (P1) | not built | P1 | S | `authApi.verifyMFA` posts no `age_confirmed`. A new Cognito learner at the MFA step gets the age answer with no way to send the flag. Follow-up PR: send it. |
| frontend handler for 403 requires_verification | not built | P2 | S | Cognito login and MFA return 403 with `requires_verification` when the email is unverified. The frontend has no message for it. Follow-up PR: show it in English and Arabic. |
| existing users: soft one-time 18+ prompt on next login, never blocking -- follow-up | not built | P2 | M | Follow-up PR. Show the 18+ box once after login and stamp `age_confirmed_at`. Never blocks sign-in. |
| 18+ gate follow-ups: counsel publishes the new Terms draft `1.1.0-draft-18plus` (en and ar) in the Legal admin; the Cognito login page in the frontend is not wired to send `age_confirmed` on first login (the API gate is in place: a new Cognito learner gets 400 `age_confirmation_required` unless `age_confirmed=true`) | not built | P2 | S | Owner and counsel publish the draft. Follow-up: wire the inline 18+ box into a Cognito login screen when one is used. |

## Blocked or owner decision

| Item | Kind | Priority | Size | What it needs |
|---|---|---|---|---|
| Payments: FEAT-20, SEC-17, SEC-18, TST-09, ADM-25, SHC-14 | blocked | P1 | L | Owner picks the provider and switches PAYMENTS_ENABLED. Own Mastercard merchant: values set by the owner on the server (names MPGS_MERCHANT_ID, MPGS_API_PASSWORD, MPGS_WEBHOOK_SECRET). Stays off. |
| Prices and discount limits: ADM-26, 27, FEAT-19, 26, 27, 28 | owner decision | P2 | M | Owner gives prices. None are invented. |
| SEC-10 part 2 MFA | blocked | P1 | M | Owner sets the Cognito MFA setting. |
| SEC-20 remove old access (Mahmoud-Elwazeer, USAM24 keys, deploy key, remotes) | blocked | P1 | S | Owner action. The owner must check deploy keys, webhooks and Actions secrets in GitHub settings, and `git remote -v` on the live repo. |
| SEC-13, SEC-14, TST-11, TST-12 (staging, restore proof, monitoring, k6) | blocked | P2 | L | A paid host or service: owner approval. |
| SEC-21, FEAT-21 legal review and policy publish | blocked | P2 | M | Counsel review by the owner. Legal Center check of seeded policies (Arabic and English) is also waiting. |
| O19-13d, O19-7b AI failover | blocked | P2 | M | A second AI provider key from the owner. |
| AI-02 | blocked | P3 | S | Live data access: owner decision. |
| AI-11, FE-19, FEAT-13, FEAT-14 | owner decision | P3 | M | A licence choice by the owner. |
| AI-21, 22, 28, 29, FE-17, FEAT-02, 04, 10, SHC-13, SHC-20 | blocked | P3 | L | A paid host, GPU or service. |
| FE-14 claim fixes | blocked | P2 | S | The owner gives the real numbers to show. |
| FEAT-25 move Career practice, FEAT-29, FEAT-36, ADM-30, ADM-32, SHC-17, AI-26 | owner decision | P3 | M | An owner action or approval. |
| TST-21 learning-loop test | blocked | P3 | S | A test account from the owner. |
| O19-3.1c diploma and course creation engine | blocked | P3 | L | ON HOLD. Owner sends product specs. |
| O19-14c live verification | blocked | P1 | S | Needs the owner deploy and live checks (see Not deployed). |
| Runtime bumps (node, next, wrangler, workerd) | owner decision | P3 | S | None planned. Tell the owner first if any PR needs one. |
| Tutor free-text can state the answer (PR 126) | known limit | P3 | M | The prompts hide answer keys and tell the model not to state the correct option, but the model's free-text feedback could still say it. Needs an output check. |
| SyntheticCheckRun retention (P12 T11, PR 231): rows are written every 5 minutes and never pruned | not built | P2 | S | Follow-up PR: prune rows older than N days with a job, and test it. |
| LearningEvent retention (P03 T1, PR 215) | owner decision | P2 | S | Period confirmed by the owner on 2026-12-06: 400 days. Command `prune_learning_events` exists (`--days`, `--dry-run`). Rows go when the user is deleted (actor FK is CASCADE). |
| Schedule `manage.py prune_learning_events` (daily timer or cron); first run `--dry-run`. Also the owner publishes Privacy draft `1.1.0-draft-ret400` (en, ar) in the Legal admin | owner install | P2 | S | Owner installs the timer on the server and publishes the draft after counsel review. |

## Count

- Lines in this file: 51 (6 not deployed or not verified, 12 not merged, 17 not built, 16 blocked or owner decision). Many lines group several matrix rows.
- Unmerged branches: 20 (10 work branches for open PRs or PR-less, 2 superseded, 8 old, archive or duplicate).
- Status copy of PRS.md in usam-ops-status is stale (still shows #8 to #11 "ready"). Refresh it from the repo copy.
