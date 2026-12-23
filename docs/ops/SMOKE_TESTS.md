# Smoke tests for READY flags

For the owner. Plain steps. One flag at a time. Do the next flag only after the check passes.

`<site>` means the public address of the live site, for example the address you type in the browser. It is the only placeholder in this file.

Source of the flag list: the table "All *_ENABLED flags" in `docs/LAUNCH_STATE.md` on PR 523 (branch `eusam/docs-launch-state-flags`). Only flags marked READY there are covered (47). Line numbers are from `backend/config/settings/base.py` on main `6b467f50`. They drift, so search by name if a line is off.

## How every flag works

- Each flag is an environment variable. It is read when the backend starts, so a restart is needed after every change.
- The flags file on the server is `/etc/eusam/flags.env`. The backend service is `eusam-backend`. The job worker is `eusam-rq-worker` (source: `deploy/deploy.sh:59-60`, `deploy/flag_enable_progressive.sh:37-38`).
- OWNER: check that `systemctl cat eusam-backend` lists `/etc/eusam/flags.env` as an `EnvironmentFile=`. If not, a restart does not read the flag (see `docs/ops/HOST_OPS_RUNBOOK.md`, section 4).
- Turn ON (on the live server, in SSH). It sets the flag, restarts, checks health 5 times, and puts the old value back by itself if a check fails:

```
sudo HEALTH_URL=https://edu.usamif.com/api/v1/health/ bash deploy/flag_enable_progressive.sh FLAG_NAME
```

  Run it inside the deployed repo folder on the live server (the same folder where you run `deploy/deploy.sh`). Replace `FLAG_NAME` with the flag in the heading (that is the only word you change). One flag per run. Wait for `PASS` before the smoke check.
- Turn OFF: each flag below has its own exact line. Run it, then the restart line it names.
- Health check, used by many flags below (call it **H**). A good result is `200`:

```
curl -s -o /dev/null -w "%{http_code}\n" https://<site>/api/v1/health/
```

- "Log in as staff" means: sign in with an admin account on `https://<site>`.
- A staff-only page that is switched off shows a 404 (not found). When on, it opens.
- Build-variable flags (the `WT_` ones in section 5) are not read by the server. They are set when the website files are built. See that section.

## 1. Simulations (v2)

### `SIM_ENGINE_V2_ENABLED` (base.py:129, `simulations/views_v2.py:116`)
- Check: log in as a learner, open `https://<site>/simulations`. Then open `https://<site>/api/v1/simulations/sim/v2/scenarios/` in the same browser. Good: a list of scenarios (200). Off: 404.
- Turn off: `sudo sed -i 's/^SIM_ENGINE_V2_ENABLED=.*/SIM_ENGINE_V2_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

### `SIM_REWIND_ENABLED` (base.py:131, `simulations/flags.py:17`)
- Needs `SIM_ENGINE_V2_ENABLED` on. Check: open `https://<site>/simulations`, start a scenario, and use "rewind" after a step. Good: the step goes back. Also run H.
- Turn off: `sudo sed -i 's/^SIM_REWIND_ENABLED=.*/SIM_REWIND_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

### `SIM_DEBRIEF_CHAT_ENABLED` (base.py:132, `simulations/flags.py:21`)
- Needs `SIM_ENGINE_V2_ENABLED` on. Check: finish a scenario run on `https://<site>/simulations`. Good: the debrief chat opens and answers from the run log (no AI cost). Run H.
- Turn off: `sudo sed -i 's/^SIM_DEBRIEF_CHAT_ENABLED=.*/SIM_DEBRIEF_CHAT_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

### `SIM_DEBRIEF_CHAT_AI_ENABLED` (base.py:133, `simulations/experience/debrief_chat.py:108`) — costs AI money
- Needs the debrief chat flag above. Check: ask one question in the debrief chat. Good: a written answer. Cost: one AI call. Run H.
- Turn off: `sudo sed -i 's/^SIM_DEBRIEF_CHAT_AI_ENABLED=.*/SIM_DEBRIEF_CHAT_AI_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

### `SIM_DAILY_ENABLED` (base.py:134, `simulations/flags.py:25`)
- Check: log in as a learner, open `https://<site>/simulations`. Good: the Daily Challenge and run ranking show. Staff page `https://<site>/admin/simulations/daily` works with the flag on or off.
- Turn off: `sudo sed -i 's/^SIM_DAILY_ENABLED=.*/SIM_DAILY_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

### `SIM_DB_SPECS_ENABLED` (base.py:135, `simulations/flags.py:30`)
- Check: log in as staff, open `https://<site>/admin/simulations/scenarios`. Good: the page opens with no error. Run H.
- Turn off: `sudo sed -i 's/^SIM_DB_SPECS_ENABLED=.*/SIM_DB_SPECS_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

### `SIM_PUBLISH_GATE_ENABLED` (base.py:138, `simulations/publish_gate.py:25`)
- It only blocks saving a bad scenario spec. Check: log in as staff, open `https://<site>/admin/simulations/scenarios`. Good: the page opens. Run H.
- Turn off: `sudo sed -i 's/^SIM_PUBLISH_GATE_ENABLED=.*/SIM_PUBLISH_GATE_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

### `SIM_STAKEHOLDER_AI_ENABLED` (base.py:140, `simulations/experience/stakeholder_run.py:181`) — costs AI money
- No screen of its own found. Check: run H, and open `https://<site>/simulations`. Good: 200 and the page loads.
- Turn off: `sudo sed -i 's/^SIM_STAKEHOLDER_AI_ENABLED=.*/SIM_STAKEHOLDER_AI_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

## 2. Learning and knowledge

### `JOURNEY_V2_ENABLED` (base.py:142, `courses/journey_flag.py:8`)
- Shows only for courses converted to structure 2. LAUNCH_STATE says none exist yet, so learners see no change. Check: log in, open `https://<site>/my-learning`. Good: the page loads as before. Run H.
- Turn off: `sudo sed -i 's/^JOURNEY_V2_ENABLED=.*/JOURNEY_V2_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

### `EXPERIENCE_ENGINE_ENABLED` (base.py:146, `courses/views_journey.py:184`)
- Needs `JOURNEY_V2_ENABLED` and a course with a scene. Check: run H, then open `https://<site>/my-learning`. Good: 200 and the page loads.
- Turn off: `sudo sed -i 's/^EXPERIENCE_ENGINE_ENABLED=.*/EXPERIENCE_ENGINE_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

### `KB_GROUNDING_ENABLED` (base.py:498)
- Check: log in as staff, open `https://<site>/admin/knowledge`. Good: the knowledge manager opens with no error. Run H.
- Turn off: `sudo sed -i 's/^KB_GROUNDING_ENABLED=.*/KB_GROUNDING_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

### `KB_ASSETS_ENABLED` (base.py:518, `knowledge/views_manager.py:293`)
- Check: log in as staff, open `https://<site>/api/v1/knowledge/kb-manager/assets/`. Good: a list (200). Off: 404.
- Turn off: `sudo sed -i 's/^KB_ASSETS_ENABLED=.*/KB_ASSETS_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

### `KB_ASSET_QUOTA_ENABLED` (base.py:519)
- No own screen. It limits asset size per owner. Check: log in as staff, open `https://<site>/admin/knowledge`. Good: it opens. Run H.
- Turn off: `sudo sed -i 's/^KB_ASSET_QUOTA_ENABLED=.*/KB_ASSET_QUOTA_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

### `KB_CHUNK_TEXT_PREVIEW_ENABLED` (base.py:495, default ON, `knowledge/views_manager.py:92`)
- It is already ON by default. It is a kill switch. Check: log in as staff, open `https://<site>/api/v1/knowledge/kb-manager/chunks/`. Good: text shows in the preview. Off: text is withheld.
- Turn off: `sudo sed -i 's/^KB_CHUNK_TEXT_PREVIEW_ENABLED=.*/KB_CHUNK_TEXT_PREVIEW_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`. (If the line is not in the file, add the line `KB_CHUNK_TEXT_PREVIEW_ENABLED=false` first.)

### `KB_SOURCES_PANEL_ENABLED` (base.py:492, default ON, `knowledge/views.py:218`)
- Already ON by default. Kill switch. Check: open a course as a learner. Good: the sources panel shows. Off: the panel is empty. Run H.
- Turn off: `sudo sed -i 's/^KB_SOURCES_PANEL_ENABLED=.*/KB_SOURCES_PANEL_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`. (If the line is not in the file, add `KB_SOURCES_PANEL_ENABLED=false` first.)

### `LIA_IMPORT_ENABLED` (base.py:322, `knowledge/views_lia_import.py:72`)
- Check: log in as staff, open `https://<site>/api/v1/knowledge/lia-import/`. Good: any answer except 404 (a sign-in or method message is fine). Off: 404.
- Turn off: `sudo sed -i 's/^LIA_IMPORT_ENABLED=.*/LIA_IMPORT_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

### `BKT_SHADOW_ENABLED` (base.py:315)
- It only writes a hidden score. Nothing reads it. No screen. Check: run H, then open `https://<site>/practice` as a learner. Good: 200 and the page loads.
- Turn off: `sudo sed -i 's/^BKT_SHADOW_ENABLED=.*/BKT_SHADOW_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

### `DOER_KPI_ENABLED` (base.py:318, `services/doer_kpi.py:37`)
- Adds a number to course health and quality gate 12. Check: log in as staff, open `https://<site>/admin/courses`. Good: the page opens. Run H.
- Turn off: `sudo sed -i 's/^DOER_KPI_ENABLED=.*/DOER_KPI_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

### `LEARNING_GAIN_ENABLED` (base.py:323)
- No code outside the flag list reads it on main, so no screen changes. Check: run H. Good: 200.
- Turn off: `sudo sed -i 's/^LEARNING_GAIN_ENABLED=.*/LEARNING_GAIN_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

### `EXPERIMENTS_ENABLED` (base.py:324, `analytics/views_experiments.py`)
- Check: log in as staff, open `https://<site>/api/v1/analytics/admin/experiments/`. Good: a list (200). Off: 404.
- Turn off: `sudo sed -i 's/^EXPERIMENTS_ENABLED=.*/EXPERIMENTS_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

### `LEADERBOARD_NEARBY_ENABLED` (base.py:167, `gamification/leaderboard_view.py:53`)
- Check: log in as a learner, open `https://<site>/api/v1/gamification/leaderboard/nearby/`. Good: your rank and the people near you (200). Off: 404. Also open `https://<site>/leaderboard`.
- Turn off: `sudo sed -i 's/^LEADERBOARD_NEARBY_ENABLED=.*/LEADERBOARD_NEARBY_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

## 3. Admin and operations

### `ADMIN_ACCESS_ENABLED` (base.py:258, `access/views.py:33`)
- Check: log in as staff, open `https://<site>/admin/access/roles`. Good: the roles list opens. Off: 404 from `https://<site>/api/v1/admin/access/roles/`.
- Turn off: `sudo sed -i 's/^ADMIN_ACCESS_ENABLED=.*/ADMIN_ACCESS_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

### `ADMIN_COPILOT_ENABLED` (base.py:550, `admin_ai/copilot.py:50`) — costs AI money
- No own page found. Check: log in as staff, open `https://<site>/admin`. Good: the dashboard opens with no error. Run H. Do not start a copilot plan during this test.
- Turn off: `sudo sed -i 's/^ADMIN_COPILOT_ENABLED=.*/ADMIN_COPILOT_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

### `ADMIN_LANGUAGE_ENABLED` (base.py:415)
- No reader found on main outside the flag list, so no visible change. Check: log in as staff, open `https://<site>/admin`. Good: it opens. Run H.
- Turn off: `sudo sed -i 's/^ADMIN_LANGUAGE_ENABLED=.*/ADMIN_LANGUAGE_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

### `CARD_AI_JUDGE_ENABLED` (base.py:416, `services/card_ai_judge.py:100`) — costs AI money
- Advisory only, no screen. Check: run H. Good: 200. Watch the AI spend page `https://<site>/admin/ai-control` for the next day.
- Turn off: `sudo sed -i 's/^CARD_AI_JUDGE_ENABLED=.*/CARD_AI_JUDGE_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

### `CSP_REPORT_ONLY_ENABLED` (base.py:468, default ON, `backend/middleware/csp_report_only.py:30`)
- Already ON by default. It only reports, it never blocks. Check: run `curl -sI https://<site>/api/v1/health/` and look for a header line `content-security-policy-report-only`. Good: the line is there.
- Turn off: `sudo sed -i 's/^CSP_REPORT_ONLY_ENABLED=.*/CSP_REPORT_ONLY_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`. (If the line is not in the file, add it first.)

### `EMAIL_FAILURE_MONITOR_ENABLED` (base.py:1185, default ON, `notifications/email_health.py:99`)
- Already ON by default. It sends one alert an hour when emails fail. No screen. Check: run H. Good: 200.
- Turn off: `sudo sed -i 's/^EMAIL_FAILURE_MONITOR_ENABLED=.*/EMAIL_FAILURE_MONITOR_ENABLED=0/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend` and `sudo systemctl restart eusam-rq-worker`. (If the line is not in the file, add it first.)

### `EMAIL_AI_TEMPLATE_DRAFTS_ENABLED` (base.py:166, `notifications/views_ai_drafts.py:49`) — costs AI money
- Check: log in as staff, open `https://<site>/admin/notifications`. Good: the page opens. Do not press "AI draft" during the test (it costs money). Off: 404 from the AI draft route.
- Turn off: `sudo sed -i 's/^EMAIL_AI_TEMPLATE_DRAFTS_ENABLED=.*/EMAIL_AI_TEMPLATE_DRAFTS_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

### `OPS_LIVE_TRACKING_ENABLED` (base.py:153, `analytics/views_presence.py`)
- Check: log in as staff, open `https://<site>/admin/ops/live`. Good: the live page opens and shows who is online. Off: 404 from `https://<site>/api/v1/analytics/online-now/`.
- Turn off: `sudo sed -i 's/^OPS_LIVE_TRACKING_ENABLED=.*/OPS_LIVE_TRACKING_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

### `OPS_AT_RISK_ENABLED` (base.py:162, `analytics/views_risk.py`)
- Check: log in as staff, open `https://<site>/api/v1/admin/learner-risk/settings/`. Good: the settings show (200). Off: 404.
- Turn off: `sudo sed -i 's/^OPS_AT_RISK_ENABLED=.*/OPS_AT_RISK_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend` and `sudo systemctl restart eusam-rq-worker`.

### `USERS_BULK_ENABLED` (base.py:256, `users/views_bulk.py`)
- Check: log in as staff, open `https://<site>/api/v1/admin/users/tags/`. Good: a list (200). Off: 404. Also open `https://<site>/admin/users`.
- Turn off: `sudo sed -i 's/^USERS_BULK_ENABLED=.*/USERS_BULK_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

### `PROGRAM_BUILDER_ENABLED` (base.py:164, `programs/flags.py:158`)
- Needs `PROGRAMS_ENABLED` on too (that flag is NOT READY). If programs are off you will see 404. Check: log in as staff, open `https://<site>/admin/programs/builder`. Good: the builder opens. AI output stays draft.
- Turn off: `sudo sed -i 's/^PROGRAM_BUILDER_ENABLED=.*/PROGRAM_BUILDER_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

## 4. Money (payments stay OFF; these only record or help staff)

`PAYMENTS_ENABLED` is not READY and must stay off. The flags below do not take money.

### `RECEIPTS_ENABLED` (base.py:250, `payments/receipts.py:26`)
- Receipts are made only when an order is paid. With payments off, nothing shows. Check: log in as staff, open `https://<site>/admin/finance`. Good: it opens. Run H.
- Turn off: `sudo sed -i 's/^RECEIPTS_ENABLED=.*/RECEIPTS_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

### `PROMO_BATCH_TOOLS_ENABLED` (base.py:254, `payments/admin_views_promo.py`)
- Check: log in as staff, open `https://<site>/admin/promo-codes`. Good: it opens. Also `https://<site>/api/v1/payments/admin/promo/codes/` gives a list (200). Off: 404.
- Turn off: `sudo sed -i 's/^PROMO_BATCH_TOOLS_ENABLED=.*/PROMO_BATCH_TOOLS_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

### `PARTNER_ATTRIBUTION_ENABLED` (base.py:414, the later line wins over :155; `payments/promo_attribution_views.py`)
- Check: log in as staff, open `https://<site>/api/v1/payments/admin/promo/partners/`. Good: a list (200). Off: 404.
- Turn off: `sudo sed -i 's/^PARTNER_ATTRIBUTION_ENABLED=.*/PARTNER_ATTRIBUTION_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

### `PAYMENT_FUNNEL_ENABLED` (base.py:265, `payments/funnel_views.py`)
- Check: log in as staff, open `https://<site>/api/v1/payments/admin/finance/funnel/`. Good: the funnel numbers show (200). Off: 404.
- Turn off: `sudo sed -i 's/^PAYMENT_FUNNEL_ENABLED=.*/PAYMENT_FUNNEL_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend`.

### `ORDER_EXPIRY_ENABLED` (base.py:269, `payments/jobs.py:24`)
- A background job that closes old unpaid orders. No screen. Check: run H, and open `https://<site>/admin/finance`. Good: 200 and the page opens.
- Turn off: `sudo sed -i 's/^ORDER_EXPIRY_ENABLED=.*/ORDER_EXPIRY_ENABLED=false/' /etc/eusam/flags.env` then `sudo systemctl restart eusam-backend` and `sudo systemctl restart eusam-rq-worker`.

## 5. Website look and feel (`WT_` flags)

These are switches in the website build, not in the server. The server flag with the same name only records the choice (`backend/services/pack_flags.py`). To turn one on: set its build variable, then build and publish the website with `deploy/deploy.sh` (steps f1 and f2: `npm ci`, `npm run build`, `deploy/deploy.sh:323-324`). OWNER: check which file holds the build variables on the build host. Do not guess a path.

To turn one off: remove the variable (or set it to `0`), build and publish again with `deploy/deploy.sh`. Services are not restarted by a website build.

Check for all of them: open `https://<site>` in a private window and press hard refresh (Ctrl+Shift+R). Good: the page loads with no blank screen and the change below shows.

| Flag | Build variable (source) | What to look for |
|---|---|---|
| `WT_TYPE_SCALE_ENABLED` (base.py:438) | `VITE_WT_TYPE_SCALE=1` (`frontend/src/main.tsx:13`) | Small text is a little bigger. Arabic lines have more space. |
| `WT_FONT_PRELOAD_ENABLED` (base.py:439) | `VITE_WT_FONT_PRELOAD=1` (`frontend/src/main.tsx:14`) | Page text appears without a late font jump. |
| `WT_SHARE_ASSETS_ENABLED` (base.py:440) | `VITE_WT_SHARE_ASSETS=1` (`frontend/vite.config.ts:50`) | Sharing the link shows a picture preview. |
| `WT_BUTTON_CURSOR_ENABLED` (base.py:441) | `VITE_WT_BUTTON_CURSOR=1` (`frontend/src/components/ui/button.tsx:25`) | The mouse shows a hand over buttons. |
| `WT_PAGE_TITLES_ENABLED` (base.py:444) | `VITE_WT_PAGE_TITLES=true` (`frontend/src/lib/pageTitles.ts:39`) | The browser tab shows a different title on each page. |
| `WT_LIVE_REGIONS_ENABLED` (base.py:446) | `VITE_WT_LIVE_REGIONS=1` (`frontend/src/components/ui/status-region.tsx:7`) | No visible change. Screen readers announce status. |
| `WT_MOTION_DATA_ENABLED` (base.py:447) | `VITE_WT_MOTION_DATA=1` (`frontend/src/lib/motionData.ts:15`) | Open `https://<site>/profile` (signed in): a "Motion and data" section shows. |
| `WT_AUTH_FLOW_ENABLED` (base.py:450) | `VITE_WT_AUTH_FLOW=1` (`frontend/src/lib/wtAuthFlow.ts:7`) | Sign-up lands on the onboarding page. |

Two READY flags have no reader at all on main (searched `backend/` and `frontend/src`): `WT_NESTING_FIX_ENABLED` (base.py:445) and `WT_TARGET_SIZE_ENABLED` (base.py:449). Turning them on changes nothing. Do not spend a deploy on them yet. Check if you do turn them on: run H. Good: 200. Turn off: `sudo sed -i 's/^WT_NESTING_FIX_ENABLED=.*/WT_NESTING_FIX_ENABLED=false/' /etc/eusam/flags.env` and the same line with `WT_TARGET_SIZE_ENABLED`, then `sudo systemctl restart eusam-backend`.

## 6. Flags that became READY after the first list (main `d3c5e5f`, live `6ebb6fa`)

Same turn-on line as above. Each check uses a page that is on main. Nothing here was run on the live server; the "Off" results are from reading the code. Turn-off lines use the same `sed` form as the sections above, plus `sudo systemctl restart eusam-backend`.

### `PEOPLE_IMPORT_ENABLED` (base.py:258, `people/views.py`; upload fixed in #544)
- Needs SES production access (OA-02) before the "invite" action sends mail. Use "create" only until then.
- Check: log in as staff, open `https://<site>/admin/people-import`. Upload a small file with one test learner, press Preview, then Dry run. Good: the preview shows 1 valid row and nothing is written. Off: 404 from `https://<site>/api/v1/admin/import/options/`.

### `PARTNER_REWARDS_ENABLED` (base.py:405; learner flow #554, staff page after PR 562)
- Needs 3 things first: the staff loads at least 1 code on `https://<site>/admin/partner-rewards` (section "Manage rewards and codes"), offers a reward to a test learner for a course, and that test learner has finished the course.
- Check as staff: `https://<site>/admin/partner-rewards` opens (off: a "not open yet" notice). Check as the test learner: `https://<site>/rewards` shows the reward as ready, press Claim, the code shows once. Back as staff the claim appears in the claims table and the pool counter "Used" goes up by 1.
- Cost: none. No money moves.

### `INK_STORY_ENABLED` (base.py:316; #525, #536)
- Check: log in as staff, open `https://<site>/admin/ink-stories`. Import a small compiled story and press Publish. Then as a learner open `https://<site>/stories/<id>` with the number shown in the list. Good: the story text shows and a choice moves it on. Off: the story does not open (exact message not checked).

### `ADMIN_COPILOT_WRITE_ENABLED` (base.py:420; executors #549, page after PR 563)
- Needs `ADMIN_COPILOT_ENABLED` on and two staff accounts: one with `ai_agent.plan`, one with `ai_agent.approve`.
- Check with a harmless step: staff A opens `https://<site>/admin/copilot`, proposes "Unpublish a course" for a draft test course, staff B approves the plan and step 1, staff A runs step 1. Good: the plan shows Done and the audit log has the run. A plan approved by its own author is refused. Off: the page shows "not open yet".
- Cost: none for these four actions. Never test with Publish on a real course.

### `STRATEGY_STUDIO_ENABLED` (base.py:408; ON since 2026-12-23)
- Already ON. Check: log in as any learner, open `https://<site>/strategy-studio`. Good: the page lists the exercises and opens one. It uses AI feedback, so watch `https://<site>/admin/ai-control` for the first day.

### Not READY yet (do not turn on)
- `SIM_V3_KINDS_ENABLED`: page `/simulations/kinds/<scenario>` exists (#556) but has no real-browser play-through yet (row 14). It moves to READY when that proof is in the repo.
- `MAILBOX_POOLS_ENABLED`: API only, no staff page.
- `MAILBOX_ADMIN_API_ENABLED`: page `/admin/ops/mailboxes` exists, but no check of it was run yet. It moves to READY after a staff walk-through that stores no real secret.

## If a check fails

1. Run the turn-off line for that flag.
2. Run H. Good: `200`.
3. Write the flag name and what you saw in the deploy log. Stop. Do not turn on the next flag.

## Not covered (NOT READY in the table, or owner decides)

Do not turn these on from this file.

- Owner decides, money or security: `PAYMENTS_ENABLED`, `ORDER_BUNDLE_V2_ENABLED`, `AI_VAULT_ENABLED`, `AI_VAULT_STRICT`, `AI_CREDENTIALS_MASTER_KEY`, `ADMIN_MFA_REQUIRED`, `ORIGIN_CHECK_MODE`, `entitlements.enforce`, `PUBLISH_FLOOR_MODE`, `KB_PUBLIC_LIBRARY_ENABLED`.
- NOT READY, missing code or dependency: `ADMIN_COPILOT_WRITE_ENABLED`, `BKT_GATING_ENABLED`, `CAMPAIGNS_ENABLED`, `CAMPAIGN_SEND_ENABLED`, `DECK_GRAMMAR_ENABLED`, `DECK_HANDOUT_ENABLED`, `EMAIL_CAMPAIGNS_ENABLED`, `HINT_LADDERS_ENABLED`, `INBOX_GMAIL_READ_ENABLED`, `INK_STORY_ENABLED`, `LEARN_MASTERY_UX_ENABLED`, `LIVE_DECKS_ENABLED`, `MAILBOX_ADMIN_API_ENABLED`, `MAILBOX_POOLS_ENABLED`, `MASAR_TUTOR_PEDAGOGY_ENABLED`, `MASTERY_CHECK_ENABLED`, `OPS_SEGMENTS_ENABLED`, `PEOPLE_IMPORT_ENABLED`, `PROGRAMS_BUILDER_ENABLED`, `RECEIPT_PDF_ENABLED`, `REVIEW_QUEUE_ENABLED`, `WT_ERROR_BOUNDARY_ENABLED`, `WT_FAST_TRANSITIONS_ENABLED`, `WT_LAZY_WIDGETS_ENABLED`, `WT_QUERY_RETRY_ENABLED`, `WT_SEO_SHELL_ENABLED`, `WT_SW_ENABLED`.
- NOT READY, "not audited: route and page not proven": `ADMIN_AI_OPERATOR_ENABLED`, `AGENT_SENSITIVE_WRITE_ENABLED`, `ASSESS_V2_ENABLED`, `DECKS_ENABLED`, `DISCUSSIONS_ENABLED`, `H5P_EMBED_ENABLED`, `HOST_HEALTH_ENABLED`, `INBOX_AI_DRAFT_ENABLED`, `INBOX_FETCH_ENABLED`, `LEAGUES_ENABLED`, `LEARNER_360_ENABLED`, `LIVE_REALTIME_ENABLED`, `PRACTICE_V2_ENABLED`, `QUALITY_GATE3_ENABLED`, `ROOM_POINTS_ENABLED`, `SIM_V2_ADVISOR_AI_ENABLED`, `SIM_V3_KINDS_ENABLED`, `SKILL_TREE_ENABLED`, `STRATEGY_STUDIO_ENABLED`, `TIMELINE_ENABLED`, `WT_SEARCH_V2_ENABLED`, and every `PROGRAMS_*_ENABLED` flag (`PROGRAMS_ENABLED`, `PROGRAMS_AI_GRADING_ENABLED`, `PROGRAMS_ASSESSMENT_GATE_ENABLED`, `PROGRAMS_ASSIGNMENTS_ENABLED`, `PROGRAMS_AUTOMATIONS_ENABLED`, `PROGRAMS_CERT_RULES_ENABLED`, `PROGRAMS_COHORTS_ENABLED`, `PROGRAMS_DASHBOARD_ENABLED`, `PROGRAMS_DISPUTES_ENABLED`, `PROGRAMS_FEEDBACK_MAIL_ENABLED`, `PROGRAMS_INTEGRITY_ENABLED`, `PROGRAMS_LEARNER_PATH_ENABLED`, `PROGRAMS_LEARNER_STATE_ENABLED`, `PROGRAMS_MASAR_CONTEXT_ENABLED`, `PROGRAMS_MATERIALS_ENABLED`, `PROGRAMS_SPONSORS_ENABLED`, `PROGRAMS_VERSIONS_ENABLED`).

## What was not checked

- Nothing here was run on a server. Every line comes from reading the code on main `6b467f50`.
- Routes shown as "404 when off" come from code comments and flag checks, not from a live call.
- Flags marked "no screen" or "no reader found" have no page to open on main. Their check is only that the site stays healthy.
