# Launch state

Table of every launch flag. The same list is served at `/api/v1/admin/launch-state/` (super admin only) and checked by `manage.py go_live_preflight`. A test fails when a flag in `api/admin_ai/launch_state.py` is missing here. "Blocked by" is an id from `docs/OWNER_ACTIONS.md`.

| Flag | Where it is read | Target at launch | Owner | Blocked by | Why |
|---|---|---|---|---|---|
| `AI_CREDENTIALS_MASTER_KEY` | env, key present only | set | Owner | OA-07 | Encrypts AI vault keys. Value is never shown. |
| `ADMIN_MFA_REQUIRED` | setting | on | Owner | OA-08 | Turn on after MFA readiness is 100%. |
| `AI_VAULT_ENABLED` | setting | on | Owner | OA-07 | Needs the master key first. |
| `AI_VAULT_STRICT` | setting | on | Owner | OA-07 | Turn on after the vault works. |
| `ORIGIN_CHECK_MODE` | setting | enforce | Release | none | Move from log to enforce after a clean log week. |
| `entitlements.enforce` | DB feature flag | on | Release | none | Plan limits start to apply. |
| `JOURNEY_V2_ENABLED` | setting | on | Release | none | Verified READY. |
| `SIM_ENGINE_V2_ENABLED` | setting | on | Release | none | Verified READY. |
| `KB_GROUNDING_ENABLED` | setting | on | Release | none | Grounded answers from the knowledge base. |
| `PUBLISH_FLOOR_MODE` | setting | block | Release | none | Course publish blocks under the card minimum. |
| `PAYMENTS_ENABLED` | setting | off | Owner | OA-15 | Stays off until sandbox E2E and Mastercard inputs (hard stop). |

`kb.public_library` stays OFF by design.

## Checks

- `manage.py go_live_preflight` lists PASS, FAIL or UNKNOWN per check. It reads only and never prints a secret value.
- `manage.py go_live_preflight --flag NAME` checks one flag. An unknown name fails.
- `manage.py go_live_preflight --scan` also runs the static scan (hardcoded model ids, key patterns, prints of env values).
- SES and AI vault reachability show UNKNOWN because they can not be tested from the command.

## Flag state

Facts as of 2026-12-07: live = tag `release-20261206-5` (`090ae91`). `AGE_GATE_EFFECTIVE_AT` is set. `PAYMENTS_ENABLED` and the other flags checked by the off-check pass it. No other live value was read on the server.

Order to turn flags on. Do one row at a time. Money and AI flags stay OFF until the owner decides.

| Order | Flag | Default | Live value | Turn on when |
|---|---|---|---|---|
| 1 | `JOURNEY_V2_ENABLED` | off | unknown, not read on server | Ready. Use the script on branch `eusam/chore-flags-on-v1`. Shows only for courses converted to structure_version 2 |
| 1 | `SIM_ENGINE_V2_ENABLED` | off | unknown, not read on server | Ready. Same script. API only, no React screen |
| 2 | `PROGRAMS_ENABLED` | not in settings on main | unknown, not read on server | After its PR ships |
| 2 | `PRACTICE_V2_ENABLED` | off | unknown, not read on server | After its PRs ship (generator and checkers) |
| 2 | `LEADERBOARD_NEARBY_ENABLED` | off | unknown, not read on server | Ready (see the flag table below) |
| Owner | `KB_PUBLIC_LIBRARY_ENABLED` | off | unknown, not read on server | Owner decides. Makes the knowledge library public |
| Owner | `KB_GROUNDING_ENABLED`, `PUBLISH_FLOOR_MODE=block` | off, warn | unknown, not read on server | Owner decides |
| Off | `PAYMENTS_ENABLED` | off | off (passes the off check) | Owner decides, after sandbox end-to-end test |
| Off | `PROMO_ENGINE_V2`, `ORDER_REF_V2`, `RECEIPTS_ENABLED`, `ORDER_BUNDLE_V2_ENABLED` | off | unknown, not read on server | Money flags. Owner decides |
| Off | `ENTITLEMENTS_ENFORCE` | off | unknown, not read on server | Owner decides |
| Off | `AI_VAULT_ENABLED`, `AI_VAULT_STRICT`, `AGENT_PLANS_DB` | off | unknown, not read on server | AI flags. Owner decides. The vault needs its master key on the server first |
| Set | `AGE_GATE_EFFECTIVE_AT` | empty | set | Already set |

## All *_ENABLED flags

**Total: 117 unique *_ENABLED flags** (90 assigned in `backend/config/settings/base.py`, 27 more read only from the environment or by `getattr(settings, ...)` in other files). A test (`api/tests_launch_state_flags.py`) fails if this table and the code disagree, or a flag is listed twice.

How to read it. Evidence paths: `B:N` is `backend/config/settings/base.py` line N. Line numbers drift when `base.py` changes, so find the flag by name if a line is off. Other code paths are under `backend/api/` unless they start with `services/`. Test files are under `backend/api/` unless they start with `services/`. READY means code, a named test file, a reachable route or page and all dependencies are proven. Anything else is NOT READY and the last column says what is missing. "Not audited" means the flag was not in the earlier readiness audit, so route and test pairing is not yet proven.

| Flag | Default | Depends on | AI cost | Evidence (code; test) | Status | Missing |
|---|---|---|---|---|---|---|
| `ADMIN_ACCESS_ENABLED` | off | none | No | B:257; access/tests_builder.py | READY | None |
| `ADMIN_AI_OPERATOR_ENABLED` | off (env only) | none | Yes | admin_ai/operator_policy.py:55; admin_ai/tests_operator_policy.py | NOT READY | Not audited: route and page not proven |
| `ADMIN_COPILOT_ENABLED` | off | none | Yes | B:511; admin_ai/tests_copilot.py | READY | None |
| `ADMIN_COPILOT_WRITE_ENABLED` | off | ADMIN_COPILOT_ENABLED | Yes | B:390; admin_ai/tests_copilot.py | NOT READY | MFA and autonomy rules (P26) |
| `ADMIN_LANGUAGE_ENABLED` | off | none | No | B:377; core/tests_rg1b_flags.py | READY | None |
| `AGENT_SENSITIVE_WRITE_ENABLED` | off (env only) | none | Yes | services/agent_tools/registry.py:31; admin_ai/tests_agent_tool_registry.py | NOT READY | Not audited: route and page not proven |
| `AI_VAULT_ENABLED` | off | AI_CREDENTIALS_MASTER_KEY set | No | B:503; admin_ai/tests_ai_credentials_resolver.py | NOT READY | Master key on the server (OA-07) |
| `ASSESS_V2_ENABLED` | off | none | Yes | B:300; practice/tests_assess_v2.py | NOT READY | Not audited: route and page not proven |
| `BKT_GATING_ENABLED` | off | BKT_SHADOW_ENABLED | No | B:315; core/tests_p27_flags.py | NOT READY | BKT_SHADOW_ENABLED on first |
| `BKT_SHADOW_ENABLED` | off | none | No | B:314; core/tests_p27_flags.py | READY | None |
| `CAMPAIGNS_ENABLED` | off | none | No | B:374; notifications/tests_campaign_engine.py | NOT READY | C3-C8 inbox work merged |
| `CAMPAIGN_SEND_ENABLED` | off | CAMPAIGNS_ENABLED, SES production access | No (email cost) | B:375; notifications/tests_campaign_views.py | NOT READY | SES production access (OA-02) |
| `CARD_AI_JUDGE_ENABLED` | off | none | Yes | B:378; services/tests/test_card_ai_judge.py | READY | None |
| `CSP_REPORT_ONLY_ENABLED` | on | none | No | B:429; core/tests_csp_report.py | READY | None |
| `DECKS_ENABLED` | off (env only) | none | No | decks/flags.py:23; decks/tests.py | NOT READY | Not audited: route and page not proven |
| `DECK_GRAMMAR_ENABLED` | off | none | Yes | B:372; services/tests/test_deck_grammar.py | NOT READY | Admin pages (PR #508) merged |
| `DECK_HANDOUT_ENABLED` | off | DECKS_ENABLED, DejaVu font on server | No | B:373; decks/tests_handout.py | NOT READY | Admin pages (PR #508) merged |
| `DISCUSSIONS_ENABLED` | off (env only) | none | No | discussions/flags.py:14; discussions/tests.py | NOT READY | Not audited: route and page not proven |
| `DOER_KPI_ENABLED` | off | none | No | B:317; services/tests/test_doer_kpi.py | READY | None |
| `EMAIL_AI_TEMPLATE_DRAFTS_ENABLED` | off | none | Yes | B:165; notifications/tests_rq044.py | READY | None |
| `EMAIL_CAMPAIGNS_ENABLED` | off | none | No | B:160; notifications/tests_campaign_engine.py | NOT READY | C3-C8 inbox work merged |
| `EMAIL_FAILURE_MONITOR_ENABLED` | on | none | No | B:1145; notifications/tests_email_recovery.py | READY | None |
| `EXPERIENCE_ENGINE_ENABLED` | off | none | No | B:145; courses/tests_card_experience.py | READY | None |
| `EXPERIMENTS_ENABLED` | off | none | No | B:323; analytics/tests_experiments.py | READY | None |
| `H5P_EMBED_ENABLED` | off | none | No | B:319; courses/tests_h5p.py | NOT READY | Not audited: route and page not proven |
| `HINT_LADDERS_ENABLED` | off | none | No | B:316; learning/tests_hints.py | NOT READY | P27 hints implementation |
| `HOST_HEALTH_ENABLED` | on (env only) | none | No | admin_ai/host_health.py:28; admin_ai/tests_host_health.py | NOT READY | Not audited: route and page not proven |
| `INBOX_AI_DRAFT_ENABLED` | off | none | Yes (drafts only) | B:377; notifications/inbox_draft.py:267; notifications/tests_inbox_draft.py | NOT READY | Not audited: route and page not proven |
| `INBOX_FETCH_ENABLED` | off | none | No | B:378; notifications/views_inbox.py:36; notifications/tests_inbox.py | NOT READY | Not audited: route and page not proven |
| `INBOX_GMAIL_READ_ENABLED` | off | INBOX_FETCH_ENABLED | No | B:379; notifications/inbox_fetch.py:256; notifications/tests_inbox.py | NOT READY | Owner approval OA-14 |
| `INK_STORY_ENABLED` | off | inkjs runtime loaded | No | B:320; core/tests_p27_flags.py | NOT READY | inkjs runtime not proven loaded |
| `JOURNEY_V2_ENABLED` | off | none | No | B:141; courses/tests_journey_api.py | READY | None |
| `KB_ASSETS_ENABLED` | off | none | No | B:479; knowledge/tests_p16_assets.py | READY | None |
| `KB_ASSET_QUOTA_ENABLED` | off | none | No | B:480; services/tests/test_p16_s2_batch1.py | READY | None |
| `KB_CHUNK_TEXT_PREVIEW_ENABLED` | on | none | No | B:456; knowledge/tests_rights_chunks.py | READY | None |
| `KB_GROUNDING_ENABLED` | off | none | No | B:459; knowledge/tests_grounded_generation.py | READY | None |
| `KB_PUBLIC_LIBRARY_ENABLED` | off | none | No | B:449; knowledge/tests_public_library.py | NOT READY | Owner decides |
| `KB_SOURCES_PANEL_ENABLED` | on | none | No | B:453; knowledge/tests_sources_panel.py | READY | None |
| `LEADERBOARD_NEARBY_ENABLED` | off | none | No | B:166; gamification/tests_leaderboard_nearby.py | READY | None |
| `LEAGUES_ENABLED` | off (env only) | none | No | gamification/leagues_flags.py:14; gamification/tests_leagues.py | NOT READY | Not audited: route and page not proven |
| `LEARNER_360_ENABLED` | off | none | No | B:156; admin_ai/tests_learner360.py | NOT READY | Not audited: route and page not proven |
| `LEARNING_GAIN_ENABLED` | off | none | No | B:322; core/tests_p27_flags.py | READY | None |
| `LEARN_MASTERY_UX_ENABLED` | off | none | No | B:143; courses/tests_learn_mastery_ux.py | NOT READY | FSRS live path (P27) |
| `LIA_IMPORT_ENABLED` | off | none | No | B:321; knowledge/tests_lia_import.py | READY | None |
| `LIVE_DECKS_ENABLED` | off | none | Yes | B:371; decks/tests_program_settings.py | NOT READY | Admin pages (PR #508) merged |
| `LIVE_REALTIME_ENABLED` | off (env only) | DECKS_ENABLED, channels package | No | decks/flags.py:46; decks/tests_realtime.py | NOT READY | Not audited: route and page not proven |
| `MAILBOX_ADMIN_API_ENABLED` | off | none | No | B:112; core/tests_mailbox_secrets.py | NOT READY | Mailbox UI |
| `MAILBOX_POOLS_ENABLED` | off | none | No (email cost) | B:114; services/tests/test_mailbox_adapters.py | NOT READY | Backend implementation |
| `MASAR_TUTOR_PEDAGOGY_ENABLED` | off | none | Yes | B:318; ai_coach/tests_masar_pedagogy.py | NOT READY | P27 tutor implementation |
| `MASTERY_CHECK_ENABLED` | off | none | No | B:149; courses/tests_mastery_check.py | NOT READY | FSRS live path (P27) |
| `OPS_AT_RISK_ENABLED` | off | none | No | B:161; analytics/tests_at_risk.py | READY | None |
| `OPS_LIVE_TRACKING_ENABLED` | off | none | No | B:152; analytics/tests_presence.py | READY | None |
| `OPS_SEGMENTS_ENABLED` | off | none | No | B:158; analytics/tests_segments_api.py | NOT READY | C2 funnels merged |
| `ORDER_BUNDLE_V2_ENABLED` | off | none | No | B:272; payments/test_order_bundle_v2.py | NOT READY | Money flag: owner decides |
| `ORDER_EXPIRY_ENABLED` | off | none | No | B:268; payments/test_order_expiry.py | READY | None |
| `PARTNER_ATTRIBUTION_ENABLED` | off | none | No | base.py (one definition, #522); payments/test_promo_attribution.py | READY | None |
| `PARTNER_REWARDS_ENABLED` | off | payments 0025 | No | base.py; payments/test_partner_rewards.py | NOT READY | learner claim flow and API not built (models + Django admin only) |
| `PAYMENTS_ENABLED` | off | OA-15 sandbox E2E and Mastercard inputs | No (money risk) | B:243; payments/test_payments_guard.py | NOT READY | OA-15 sandbox E2E and Mastercard inputs |
| `PAYMENT_FUNNEL_ENABLED` | off | none | No | B:264; payments/test_funnel.py | READY | None |
| `PEOPLE_IMPORT_ENABLED` | off | SES production access for invite emails (OA-02); use "create" until then | No | base.py; people/tests_commit.py; upload fixed in #544 | READY | None |
| `PRACTICE_V2_ENABLED` | off | none | No | B:298; practice/tests_views_v2.py | NOT READY | Not audited: route and page not proven |
| `PROGRAMS_AI_GRADING_ENABLED` | off (env only) | PROGRAMS_ASSIGNMENTS_ENABLED | Yes | programs/flags.py:104; programs/tests_assessment.py | NOT READY | Not audited: route and page not proven |
| `PROGRAMS_ASSESSMENT_GATE_ENABLED` | off (env only) | PROGRAMS_ASSIGNMENTS_ENABLED | No | programs/flags.py:109; programs/tests_assessment.py | NOT READY | Not audited: route and page not proven |
| `PROGRAMS_ASSIGNMENTS_ENABLED` | off (env only) | PROGRAMS_ENABLED | No | programs/flags.py:85; programs/tests_assignments.py | NOT READY | Not audited: route and page not proven |
| `PROGRAMS_AUTOMATIONS_ENABLED` | off (env only) | PROGRAMS_ENABLED | No | programs/flags.py:55; programs/tests_cohort_automations.py | NOT READY | Not audited: route and page not proven |
| `PROGRAMS_BUILDER_ENABLED` | off | PROGRAMS_ENABLED | Yes (drafts only) | B:370; programs/tests_builder.py | NOT READY | Admin pages (PR #508) merged |
| `PROGRAMS_CERT_RULES_ENABLED` | off (env only) | PROGRAMS_ENABLED | No | programs/flags.py:149; programs/tests_cert_rules.py | NOT READY | Not audited: route and page not proven |
| `PROGRAMS_COHORTS_ENABLED` | off (env only) | PROGRAMS_ENABLED | No | programs/flags.py:15; programs/tests_cohorts.py | NOT READY | Not audited: route and page not proven |
| `PROGRAMS_DASHBOARD_ENABLED` | off (env only) | PROGRAMS_ENABLED | No | programs/flags.py:75; programs/tests_dashboard.py | NOT READY | Not audited: route and page not proven |
| `PROGRAMS_DISPUTES_ENABLED` | off (env only) | PROGRAMS_ASSIGNMENTS_ENABLED | No | programs/flags.py:114; programs/tests_assessment.py | NOT READY | Not audited: route and page not proven |
| `PROGRAMS_ENABLED` | off (env only) | none | No | programs/flags.py:168; programs/tests_api.py | NOT READY | Not audited: route and page not proven |
| `PROGRAMS_FEEDBACK_MAIL_ENABLED` | off (env only) | PROGRAMS_ASSIGNMENTS_ENABLED | No (email cost) | programs/flags.py:124; programs/tests_feedback_mail.py | NOT READY | Not audited: route and page not proven |
| `PROGRAMS_INTEGRITY_ENABLED` | off (env only) | PROGRAMS_ASSIGNMENTS_ENABLED | No | programs/flags.py:119; programs/tests_assessment.py | NOT READY | Not audited: route and page not proven |
| `PROGRAMS_LEARNER_PATH_ENABLED` | off (env only) | PROGRAMS_ENABLED | No | programs/flags.py:45; programs/tests_path.py | NOT READY | Not audited: route and page not proven |
| `PROGRAMS_LEARNER_STATE_ENABLED` | off (env only) | PROGRAMS_ENABLED | No | programs/flags.py:65; programs/tests_learner_state.py | NOT READY | Not audited: route and page not proven |
| `PROGRAMS_MASAR_CONTEXT_ENABLED` | off (env only) | PROGRAMS_ENABLED | Yes | programs/flags.py:129; programs/tests_masar.py | NOT READY | Not audited: route and page not proven |
| `PROGRAMS_MATERIALS_ENABLED` | off (env only) | PROGRAMS_ENABLED | No | programs/flags.py:35; programs/tests_materials.py | NOT READY | Not audited: route and page not proven |
| `PROGRAMS_SPONSORS_ENABLED` | off (env only) | PROGRAMS_ENABLED | No | programs/flags.py:139; programs/tests_sponsors.py | NOT READY | Not audited: route and page not proven |
| `PROGRAMS_VERSIONS_ENABLED` | off (env only) | PROGRAMS_ENABLED | No | programs/flags.py:25; programs/tests_versions.py | NOT READY | Not audited: route and page not proven |
| `PROGRAM_BUILDER_ENABLED` | off | PROGRAMS_ENABLED | No | B:163; programs/tests_builder.py | READY | None |
| `PROMO_BATCH_TOOLS_ENABLED` | off | none | No | B:253; payments/test_promo_batch.py | READY | None |
| `QUALITY_GATE3_ENABLED` | off | none | No | B:481; services/quality_bar.py | NOT READY | Not audited: no test file found |
| `RECEIPTS_ENABLED` | off | none | No | B:249; payments/test_receipts.py | READY | None |
| `RECEIPT_PDF_ENABLED` | off | none | No | B:266; payments/test_receipts.py | NOT READY | Backend implementation |
| `REVIEW_QUEUE_ENABLED` | off | none | No | B:313; learning/tests_review.py | NOT READY | FSRS live path (P27) |
| `ROOM_POINTS_ENABLED` | off (env only) | DECKS_ENABLED, LIVE_REALTIME_ENABLED | No | decks/flags.py:36; gamification/tests_room_points.py | NOT READY | Not audited: route and page not proven |
| `SIM_DAILY_ENABLED` | off | none | No | B:133; simulations/tests_daily_v2.py | READY | None |
| `SIM_DB_SPECS_ENABLED` | off | none | No | B:134; simulations/tests_spec_store.py | READY | None |
| `SIM_DEBRIEF_CHAT_AI_ENABLED` | off | none | Yes | B:132; simulations/tests_debrief_chat_v2.py | READY | None |
| `SIM_DEBRIEF_CHAT_ENABLED` | off | none | No | B:131; simulations/tests_debrief_chat_v2.py | READY | None |
| `SIM_ENGINE_V2_ENABLED` | off | none | No | B:128; simulations/tests_views_v2.py | READY | None |
| `SIM_PUBLISH_GATE_ENABLED` | off | none | No | B:137; simulations/tests_publish_gate.py | READY | None |
| `SIM_REWIND_ENABLED` | off | none | No | B:130; simulations/tests_rewind_v2.py | READY | None |
| `SIM_STAKEHOLDER_AI_ENABLED` | off | none | Yes | B:139; simulations/tests_stakeholder_run.py | READY | None |
| `SIM_V2_ADVISOR_AI_ENABLED` | off (env only) | none | Yes | simulations/experience/advisors.py:65; simulations/tests_advisors_v2.py | NOT READY | Not audited: route and page not proven |
| `SIM_V3_KINDS_ENABLED` | off | none | No | B:135; simulations/tests_engine_kinds_v3.py | NOT READY | Not audited: route and page not proven |
| `SKILL_TREE_ENABLED` | off (env only) | none | No | knowledge/skill_tree.py:24; knowledge/tests_skill_tree.py | NOT READY | Not audited: route and page not proven |
| `STRATEGY_STUDIO_ENABLED` | off | none | Yes | B:417; strategy_studio/views.py:45; strategy_studio/tests.py | NOT READY | Not audited: route and page not proven |
| `TIMELINE_ENABLED` | off | none | No | B:395; notifications/timeline.py:56; notifications/tests_timeline.py | NOT READY | Not audited: route and page not proven |
| `USERS_BULK_ENABLED` | off | none | No | B:255; users/tests_bulk.py | READY | None |
| `WT_AUTH_FLOW_ENABLED` | off | none | No | B:411; core/tests_pack_w3_registry.py | READY | None |
| `WT_BUTTON_CURSOR_ENABLED` | off | none | No | B:402; core/tests_pack_w3_registry.py | READY | None |
| `WT_ERROR_BOUNDARY_ENABLED` | off | none | No | B:392; core/tests_pack_w2_registry.py | NOT READY | WT code wired |
| `WT_FAST_TRANSITIONS_ENABLED` | off | none | No | B:395; core/tests_pack_w2_registry.py | NOT READY | WT code wired |
| `WT_FONT_PRELOAD_ENABLED` | off | build variable VITE_WT_FONT_PRELOAD | No | B:400; core/tests_pack_w3_registry.py | READY | None |
| `WT_LAZY_WIDGETS_ENABLED` | off | none | No | B:394; core/tests_pack_w2_registry.py | NOT READY | WT code wired |
| `WT_LIVE_REGIONS_ENABLED` | off | none | No | B:407; core/tests_pack_w3_registry.py | READY | None |
| `WT_MOTION_DATA_ENABLED` | off | none | No | B:408; core/tests_pack_w3_registry.py | READY | None |
| `WT_NESTING_FIX_ENABLED` | off | none | No | B:406; core/tests_pack_w3_registry.py | READY | None |
| `WT_PAGE_TITLES_ENABLED` | off | none | No | B:405; core/tests_pack_w3_registry.py | READY | None |
| `WT_QUERY_RETRY_ENABLED` | off | none | No | B:393; core/tests_pack_w2_registry.py | NOT READY | WT code wired |
| `WT_SEARCH_V2_ENABLED` | off | none | No | B:409; courses/tests_search_v2.py | NOT READY | Not audited: route and page not proven |
| `WT_SEO_SHELL_ENABLED` | off | WT-02b nginx switch | No | B:398; core/tests_seo_shell.py | NOT READY | WT code wired, nginx switch is a deploy file |
| `WT_SHARE_ASSETS_ENABLED` | off | none | No | B:401; core/tests_pack_w3_registry.py | READY | None |
| `WT_SW_ENABLED` | off | none | No | B:391; core/tests_pack_w2_registry.py | NOT READY | WT code wired |
| `WT_TARGET_SIZE_ENABLED` | off | none | No | B:410; core/tests_pack_w3_registry.py | READY | None |
| `WT_TYPE_SCALE_ENABLED` | off | none | No | B:399; core/tests_pack_w3_registry.py | READY | None |

## Rules decided by the owner

- 18+ only (owner ruling 2026-12-06): signup age checkbox, terms clause, under-18 blocked
  - Sign-up (`/api/v1/auth/register/`) and Cognito sign-up need `age_confirmed=true`. Anything else gets 400 with an English and Arabic message.
  - A new Google or GitHub account needs `age_confirmed=true` too. Existing accounts sign in as before.
  - `age_confirmed_at` on the user profile records when it was confirmed. It is empty for older accounts. No birth date is asked or stored.
  - The Terms 18+ clause is a new DRAFT version `1.1.0-draft-18plus` (en and ar). It is not public until the owner publishes it in the Legal admin.
  - Minors support (parental consent) is later and needs legal review. See `docs/closeout/REMAINING.md`.
- Retention 400 days, approved 2026-12-06: learning-event records (LearningEvent) are kept 400 days, then deleted. The Privacy Policy clause is a new DRAFT version `1.1.0-draft-ret400` (en and ar), not public until the owner publishes it in the Legal admin. The prune command is `manage.py prune_learning_events` (`--days 400 --dry-run`); the schedule is an owner install, see `docs/closeout/REMAINING.md`.

## Free-form pricing (P24)

To turn free-form prices ON (allow any whole EGP price, not just the ladder):

**Admin UI**: `/admin/payments/pricingsettings/` → check `enforce_price_points` OFF → Save

**Shell**:
```bash
# Via Django shell
python manage.py shell
>>> from api.payments.models import PricingSettings
>>> s = PricingSettings.load()
>>> s.enforce_price_points = False  # OFF = free-form
>>> s.save()

# Or via management command (if exists)
python manage.py set_pricing_mode --free-form
```

When `enforce_price_points` is ON (default): only 200/250/300/350/400/450 EGP are accepted.
When OFF: any whole EGP >= 0 is accepted. Prices outside the ladder show a warning in admin.

**Security**: On DB error, the system fails closed (enforces the ladder). This prevents unvalidated prices during outages.
