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

Facts as of 2026-12-21: live = commit `e6f8a564` (RG3, 2026-12-20). `AGE_GATE_EFFECTIVE_AT` is set. `PAYMENTS_ENABLED` and the other flags checked by the off-check pass it. No other live value was read on the server.

### Pack waves (RG1b, RG2, RG3)

| Flag | Feature | Fix-before-ON done? | PR link | Ready? | Why |
|---|---|---|---|---|---|
| `PROGRAMS_BUILDER_ENABLED` | B1a program builder | Yes | RG1b batch (#509) | No | Needs admin pages (PR #508) merged |
| `LIVE_DECKS_ENABLED` | E1 program deck settings | Yes | RG1b batch (#509) | No | Needs admin pages (PR #508) merged |
| `DECK_GRAMMAR_ENABLED` | E2 deck grammar | Yes | RG1b batch (#509) | No | Needs admin pages (PR #508) merged |
| `DECK_HANDOUT_ENABLED` | E5 PDF handout | Yes | RG1b batch (#509) | No | Needs admin pages (PR #508) merged |
| `CAMPAIGNS_ENABLED` | C4a campaign models | Yes | RG1b batch (#509) | No | Needs C4a-C4c inbox work merged |
| `CAMPAIGN_SEND_ENABLED` | C4c real sending | Yes | RG1b batch (#509) | No | **Stays OFF until SES production access (OA-02)** |
| `PARTNER_ATTRIBUTION_ENABLED` | D5 partner attribution | Yes | RG1b batch (#509) | Yes | No live risks |
| `ADMIN_LANGUAGE_ENABLED` | AR3 staff language | Yes | RG1b batch (#509) | Yes | No live risks |
| `ADMIN_COPILOT_WRITE_ENABLED` | P8 admin Copilot write | Yes | RG2 batch (#508) | No | Needs MFA and autonomy rules (P26) |
| `WT_*_ENABLED` (W2) | WT software flags | Yes | RG2 batch (#508) | No | WT not wired yet |
| `WT_*_ENABLED` (W3) | WT software flags | Yes | RG3 batch (#509) | No | WT not wired yet |

### Inbox feature (P20-A7, C3-C8)

| Flag | Feature | Fix-before-ON done? | PR link | Ready? | Why |
|---|---|---|---|---|---|
| `INBOX_FETCH_ENABLED` | C5a IMAP fetch | Yes | C5a PR #511 | No | Needs CI green, merge into main |
| `INBOX_GMAIL_READ_ENABLED` | C5a Gmail read | Yes | C5a PR #511 | No | **Stays OFF until owner approval (OA-14)** |
| `INBOX_AI_DRAFT_ENABLED` | C5b AI reply drafts | Yes | C5b PR #512 | No | Needs CI green, merge into main |
| `TIMELINE_ENABLED` | C3 communication timeline | Yes | C8 PR #513 | No | Needs CI green, merge into main |
| `INBOX_DRAFT_REVIEW_ENABLED` | C6 inbox review | Yes | C6 PR #517 | No | Needs CI green, merge into main |
| `EMAIL_CAMPAIGNS_ENABLED` | C4b campaign engine | Yes | RG1b batch (#509) | No | Needs C4a-C4c inbox work merged |

### Other flags (not in pack waves)

| Flag | Feature | Fix-before-ON done? | PR link | Ready? | Why |
|---|---|---|---|---|---|
| `SIM_PUBLISH_GATE_ENABLED` | Simulation publish gate | Yes | r16 flags | Yes | Live on 2026-12-15 |
| `ADMIN_ACCESS_ENABLED` | Admin access control | Yes | r16 flags | Yes | Live on 2026-12-15 |
| `OPS_AT_RISK_ENABLED` | Ops at-risk automation | Yes | r16 flags | Yes | Live on 2026-12-15 |
| `EMAIL_AI_TEMPLATE_DRAFTS_ENABLED` | Email AI template drafts | Yes | r16 flags | Yes | Live on 2026-12-15 |

## Order to turn flags on

Do one row at a time. Money and AI flags stay OFF until the owner decides.

| Order | Flag | Default | Live value | Turn on when |
|---|---|---|---|---|
| 1 | `JOURNEY_V2_ENABLED` | off | unknown, not read on server | Ready. Use the script on branch `eusam/chore-flags-on-v1`. Shows only for courses converted to structure_version 2 |
| 1 | `SIM_ENGINE_V2_ENABLED` | off | unknown, not read on server | Ready. Same script. API only, no React screen |
| 2 | `PROGRAMS_ENABLED` | not in settings on main | unknown, not read on server | After its PR ships |
| 2 | `PRACTICE_V2_ENABLED` | off | unknown, not read on server | After its PRs ship (generator and checkers) |
| 2 | `LEADERBOARD_NEARBY_ENABLED` | not in settings on main | unknown, not read on server | After its PR ships |
| Owner | `KB_PUBLIC_LIBRARY_ENABLED` | off | unknown, not read on server | Owner decides. Makes the knowledge library public |
| Owner | `KB_GROUNDING_ENABLED`, `PUBLISH_FLOOR_MODE=block` | off, warn | unknown, not read on server | Owner decides |
| Off | `PAYMENTS_ENABLED` | off | off (passes the off check) | Owner decides, after sandbox end-to-end test |
| Off | `PROMO_ENGINE_V2`, `ORDER_REF_V2`, `RECEIPTS_ENABLED`, `ORDER_BUNDLE_V2_ENABLED` | off | unknown, not read on server | Money flags. Owner decides |
| Off | `ENTITLEMENTS_ENFORCE` | off | unknown, not read on server | Owner decides |
| Off | `AI_VAULT_ENABLED`, `AI_VAULT_STRICT`, `AGENT_PLANS_DB` | off | unknown, not read on server | AI flags. Owner decides. The vault needs its master key on the server first |
| Set | `AGE_GATE_EFFECTIVE_AT` | empty | set | Already set |

## Rules decided by the owner

- 18+ only (owner ruling 2026-12-06): signup age checkbox, terms clause, under-18 blocked
  - Sign-up (`/api/v1/auth/register/`) and Cognito sign-up need `age_confirmed=true`. Anything else gets 400 with an English and Arabic message.
  - A new Google or GitHub account needs `age_confirmed=true` too. Existing accounts sign in as before.
  - `age_confirmed_at` on the user profile records when it was confirmed. It is empty for older accounts. No birth date is asked or stored.
  - The Terms 18+ clause is a new DRAFT version `1.1.0-draft-18plus` (en and ar). It is not public until the owner publishes it in the Legal admin.
  - Minors support (parental consent) is later and needs legal review. See `docs/closeout/REMAINING.md`.
- Retention 400 days, approved 2026-12-06: learning-event records (LearningEvent) are kept 400 days, then deleted. The Privacy Policy clause is a new DRAFT version `1.1.0-draft-ret400` (en and ar), not public until the owner publishes it in the Legal admin. The prune command is `manage.py prune_learning_events` (`--days 400 --dry-run`); the schedule is an owner install, see `docs/closeout/REMAINING.md`.

## All flags (settings/base.py)

| Flag | Feature | Code merged? (PR) | Ready to turn ON today? | If no: the ONE concrete thing missing | Risk if ON |
|---|---|---|---|---|---|
| `ADMIN_ACCESS_ENABLED` | Admin access control | r16 flags | Yes | None | None |
| `ADMIN_COPILOT_ENABLED` | Admin copilot (multi-step plans) | P26 PR1 | Yes | None | None |
| `ADMIN_COPILOT_WRITE_ENABLED` | Copilot write | RG2 (#508) | No | MFA + autonomy rules (P26) | AI cost |
| `ADMIN_LANGUAGE_ENABLED` | AR3 staff language | RG1b (#509) | Yes | None | None |
| `AI_VAULT_ENABLED` | AI vault reading | P18 | Yes | Master key (OA-07) | None |
| `BKT_GATING_ENABLED` | BKT gating | RG3 (#509) | No | BKT_SHADOW_ENABLED | None |
| `BKT_SHADOW_ENABLED` | BKT shadow writes | RG3 (#509) | Yes | None | None (writes only) |
| `CAMPAIGNS_ENABLED` | C4a campaign models | RG1b (#509) | No | C3-C8 inbox work merged | None |
| `CAMPAIGN_SEND_ENABLED` | C4c real sending | RG1b (#509) | No | SES production access (OA-02) | Email cost |
| `CARD_AI_JUDGE_ENABLED` | Card AI judge (P23-A4-T2) | RG3 (#509) | Yes | None | AI cost (advisory) |
| `CSP_REPORT_ONLY_ENABLED` | CSP report-only | P09-S2-T18 | Yes | Enforce after clean week | None |
| `DECK_GRAMMAR_ENABLED` | E2 deck grammar | RG1b (#509) | No | Admin pages (PR #508) merged | AI spend (drafts only) |
| `DECK_HANDOUT_ENABLED` | E5 PDF handout | RG1b (#509) | No | Admin pages (PR #508) merged | PDF font on server |
| `DOER_KPI_ENABLED` | Doer KPI | RG3 (#509) | Yes | None | None |
| `EMAIL_AI_TEMPLATE_DRAFTS_ENABLED` | Email AI template drafts | r16 flags | Yes | None | AI cost |
| `EMAIL_CAMPAIGNS_ENABLED` | C4b campaign engine | RG1b (#509) | No | C3-C8 inbox work merged | None |
| `EMAIL_FAILURE_MONITOR_ENABLED` | Email health monitor | internal | Yes | None | None |
| `EXPERIENCE_ENGINE_ENABLED` | Experience engine (P17) | RG3 (#509) | Yes | None | None |
| `EXPERIMENTS_ENABLED` | A/B experiments | RG3 (#509) | Yes | None | None |
| `HINT_LADDERS_ENABLED` | Hints + ladders | RG3 (#509) | No | P27 hints implementation | None |
| `INK_STORY_ENABLED` | ink_story block | RG3 (#509) | Yes | inkjs runtime loaded | None |
| `KB_ASSETS_ENABLED` | KB assets (P16) | P16-S2-T09 | Yes | None | None |
| `KB_ASSET_QUOTA_ENABLED` | KB asset quota (P16) | P16-S2-T09 | Yes | None | None |
| `KB_CHUNK_TEXT_PREVIEW_ENABLED` | KB chunk text preview | P15-S2-T05 | Yes | None | None |
| `KB_GROUNDING_ENABLED` | Ground course generation | P15 task 8 | Yes | None | None |
| `KB_PUBLIC_LIBRARY_ENABLED` | Public knowledge library | P15 | No | Owner decides | None |
| `KB_SOURCES_PANEL_ENABLED` | KB sources panel | P15-S2-T04 | Yes | None | None |
| `LEADERBOARD_NEARBY_ENABLED` | Nearby leaderboard | RG3 (#509) | Yes | None | None |
| `LEARNING_GAIN_ENABLED` | Learning gain panel | RG3 (#509) | Yes | None | None |
| `LEARN_MASTERY_UX_ENABLED` | Mastery UX | RG3 (#509) | No | FSRS live path (P27) | None |
| `LIA_IMPORT_ENABLED` | LiaScript import | RG3 (#509) | Yes | None | None |
| `LIVE_DECKS_ENABLED` | E1 program deck settings | RG1b (#509) | No | Admin pages (PR #508) merged | AI spend (drafts only) |
| `MAILBOX_ADMIN_API_ENABLED` | Mailbox credential API | P20-A2-T2 | No | Mailbox UI | None |
| `MAILBOX_POOLS_ENABLED` | Mailbox pools sending | P20-A2 / P24-A3 | No | Backend implementation | Email cost |
| `MASAR_TUTOR_PEDAGOGY_ENABLED` | Masar tutor prompt | RG3 (#509) | No | P27 tutor implementation | AI cost |
| `MASTERY_CHECK_ENABLED` | Mastery check | RG3 (#509) | No | FSRS live path (P27) | None |
| `OPS_AT_RISK_ENABLED` | Ops at-risk automation | r16 flags | Yes | None | None |
| `OPS_LIVE_TRACKING_ENABLED` | Live tracking | RG3 (#509) | Yes | None | None |
| `OPS_SEGMENTS_ENABLED` | Segments | RG1b (#509) | No | C2 funnels merged | None |
| `ORDER_EXPIRY_ENABLED` | Order expiry | P07 T11 | Yes | None | None |
| `PARTNER_ATTRIBUTION_ENABLED` | D5 partner attribution | RG1b (#509) | Yes | None | None |
| `PAYMENTS_ENABLED` | Payments | P07 | No | OA-15 sandbox E2E + Mastercard | Money risk |
| `PAYMENT_FUNNEL_ENABLED` | Payment funnel events | P07-S2-T14 | Yes | None | None |
| `PEOPLE_IMPORT_ENABLED` | P10 people import | PR #518 | Yes | CI green | None |
| `PROGRAMS_BUILDER_ENABLED` | B1a program builder | RG1b (#509) | No | Admin pages (PR #508) merged | AI spend (drafts only) |
| `PROGRAM_BUILDER_ENABLED` | Program builder | RG3 (#509) | Yes | None | None |
| `PROMO_BATCH_TOOLS_ENABLED` | Staff promo tools | P07-S2-T11 | Yes | None | None |
| `RECEIPTS_ENABLED` | Receipts | P07-S2-T06 | Yes | None | None |
| `RECEIPT_PDF_ENABLED` | Receipt PDF download | P07-S2-T19 | No | Backend implementation | None |
| `REVIEW_QUEUE_ENABLED` | FSRS review queue | RG3 (#509) | No | FSRS live path (P27) | None |
| `SIM_DAILY_ENABLED` | Sim daily | RG3 (#509) | Yes | None | None |
| `SIM_DB_SPECS_ENABLED` | Sim DB specs | RG3 (#509) | Yes | None | None |
| `SIM_DEBRIEF_CHAT_AI_ENABLED` | Sim debrief AI | RG3 (#509) | Yes | None | AI cost |
| `SIM_DEBRIEF_CHAT_ENABLED` | Sim debrief chat | RG3 (#509) | Yes | None | None |
| `SIM_PUBLISH_GATE_ENABLED` | Sim publish gate | r16 flags | Yes | None | None |
| `SIM_REWIND_ENABLED` | Sim rewind | RG3 (#509) | Yes | None | None |
| `SIM_STAKEHOLDER_AI_ENABLED` | Sim stakeholder AI | RG3 (#509) | Yes | None | AI cost |
| `SIM_ENGINE_V2_ENABLED` | Simulation engine v2 | P04 | Yes | None | None |
| `USERS_BULK_ENABLED` | People import preview | P24-A1 | Yes | None | None |
| `WT_AUTH_FLOW_ENABLED` | WT auth flow | RG3 (#509) | Yes | None | None |
| `WT_BUTTON_CURSOR_ENABLED` | WT button cursor | RG3 (#509) | Yes | None | None |
| `WT_ERROR_BOUNDARY_ENABLED` | WT error boundaries | RG2 (#508) | No | WT code wired | None |
| `WT_FAST_TRANSITIONS_ENABLED` | WT fast transitions | RG2 (#508) | No | WT code wired | None |
| `WT_FONT_PRELOAD_ENABLED` | WT font preload | RG3 (#509) | Yes | None | None |
| `WT_LAZY_WIDGETS_ENABLED` | WT lazy widgets | RG2 (#508) | No | WT code wired | None |
| `WT_LIVE_REGIONS_ENABLED` | WT live regions | RG3 (#509) | Yes | None | None |
| `WT_MOTION_DATA_ENABLED` | WT motion & data | RG3 (#509) | Yes | None | None |
| `WT_NESTING_FIX_ENABLED` | WT nesting fix | RG3 (#509) | Yes | None | None |
| `WT_PAGE_TITLES_ENABLED` | WT page titles | RG3 (#509) | Yes | None | None |
| `WT_QUERY_RETRY_ENABLED` | WT query retry | RG2 (#508) | No | WT code wired | None |
| `WT_SEO_SHELL_ENABLED` | WT SEO shell | RG1b (#509) | No | WT code wired | None |
| `WT_SHARE_ASSETS_ENABLED` | WT share assets | RG3 (#509) | Yes | None | None |
| `WT_SW_ENABLED` | WT service worker | RG2 (#508) | No | WT code wired | None |
| `WT_TARGET_SIZE_ENABLED` | WT target size | RG3 (#509) | Yes | None | None |
| `WT_TYPE_SCALE_ENABLED` | WT type scale | RG3 (#509) | Yes | None | None |

**Total: 74 unique *_ENABLED flags**

## Rules decided by the owner

- 18+ only (owner ruling 2026-12-06): signup age checkbox, terms clause, under-18 blocked
  - Sign-up (`/api/v1/auth/register/`) and Cognito sign-up need `age_confirmed=true`. Anything else gets 400 with an English and Arabic message.
  - A new Google or GitHub account needs `age_confirmed=true` too. Existing accounts sign in as before.
  - `age_confirmed_at` on the user profile records when it was confirmed. It is empty for older accounts. No birth date is asked or stored.
  - The Terms 18+ clause is a new DRAFT version `1.1.0-draft-18plus` (en and ar). It is not public until the owner publishes it in the Legal admin.
  - Minors support (parental consent) is later and needs legal review. See `docs/closeout/REMAINING.md`.
- Retention 400 days, approved 2026-12-06: learning-event records (LearningEvent) are kept 400 days, then deleted. The Privacy Policy clause is a new DRAFT version `1.1.0-draft-ret400` (en and ar), not public until the owner publishes it in the Legal admin. The prune command is `manage.py prune_learning_events` (`--days 400 --dry-run`); the schedule is an owner install, see `docs/closeout/REMAINING.md`.
