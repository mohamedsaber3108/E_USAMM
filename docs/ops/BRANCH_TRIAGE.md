# Branch triage (branches not merged into main)

Made by Claude on 2026-12-19 from git only (`git branch -r --no-merged origin/main`, `git cherry`), main = `87766c7`. Nothing was deleted or closed. Kiro or the owner acts on each row.

## Key finding
58 branches contain commit `ffa81cc8` from `eusam/release-rg1b-batch`, which is not in main. Until RG1b merges, they cannot merge cleanly. RG1b is the critical path right after the r16 retry.

## Totals
| Action | Branches |
|---|---|
| **MERGE FIRST** (batch RG1b) | 1 |
| MERGE after RG1b | 1 |
| MERGE after RG1b (batch) | 56 |
| MERGE in next batch | 11 |
| MERGE (docs) after rebase on main | 1 |
| CLOSE | 5 |
| CLOSE (superseded) | 9 |
| KEEP (archive) | 7 |

Columns: ahead/behind = commits vs main. Unique = commits whose change is not in main (`git cherry`). For stacked branches, unique includes the ~25 shared RG1b commits.

| Action | Branch | Last commit | Ahead | Behind | Unique | Last message | Reason |
|---|---|---|---|---|---|---|---|
| **MERGE FIRST** (batch RG1b) | `eusam/release-rg1b-batch` | 2026-12-17 | 38 | 0 | 26 | test(analytics): heatmap test no longer builds Sunday events in the future; run  | critical path: 58 branches are built on top of it |
| MERGE after RG1b | `eusam/release-rg2-int` | 2026-12-17 | 160 | 0 | 102 | Merge commit '7b20e8f9' into eusam/release-rg2-int | integration branch of batch RG2 |
| MERGE after RG1b (batch) | `eusam/chore-reg3-w3-registry` | 2026-12-16 | 48 | 9 | 34 | chore(registry): REG-3 W3 | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-ar7-admin-arabic` | 2026-12-16 | 37 | 9 | 26 | Merge ffa81cc8 (PR 434 Postgres test fixes) into AR7c | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-ar7a-admin-arabic` | 2026-12-16 | 37 | 9 | 26 | Merge commit 'ffa81cc8' into eusam/feat-ar7a-admin-arabic | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-ar7b-admin-arabic` | 2026-12-16 | 36 | 9 | 26 | feat(admin-i18n): AR7b Arabic and RTL for CohortDashboard, PracticeTemplates, Pr | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-ar8-admin-arabic` | 2026-12-16 | 37 | 9 | 27 | fix(admin-i18n): AR8 restore browser-time date display on Challenges and Knowled | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-ar8b-admin-arabic` | 2026-12-16 | 39 | 9 | 28 | Merge commit 'b4076383' into eusam/feat-ar8b-admin-arabic | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-ar9-admin-arabic` | 2026-12-16 | 37 | 9 | 27 | fix(admin-i18n): AR9a restore browser-time date display on AIControl, Backup, Sy | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-ar9b-admin-arabic` | 2026-12-16 | 37 | 9 | 27 | fix(admin-i18n): AR9b restore browser-time date display on FeatureFlags and Sess | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-ar9c-admin-arabic` | 2026-12-16 | 37 | 9 | 27 | fix(admin-ar9c): restore browser-time date display on Approvals, Inbox, LiveNow, | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-ar9d-admin-arabic` | 2026-12-16 | 37 | 9 | 27 | AR9d fix1: restore browser-time dates, Bdi on promo money, payload and RTL tests | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-c7-approval-center` | 2026-12-17 | 38 | 9 | 28 | feat(c7): approval center flag gate, 403 state, pricing label, en/ar side files | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-d2-build` | 2026-12-16 | 37 | 9 | 27 | fix(users): D2 review fixes: confirm dialog, strict digit checks, no default act | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-e3-offline-bundle` | 2026-12-16 | 38 | 9 | 28 | fix(e3): deckOffline reads API base from env, not api/client, so AuthContext no  | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-e4-room-points` | 2026-12-16 | 38 | 9 | 27 | Merge commit 'ffa81cc8b71a840a64d114db9e256a1585efe4e8' into eusam/feat-e4-room- | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-g1a-card-blocks` | 2026-12-15 | 36 | 9 | 26 | test(cards): G1a AI templates and per-block tests for 6 card blocks (P23-A2) | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-g1j-card-blocks` | 2026-12-15 | 37 | 9 | 27 | feat(cards): G1j AI templates and tests for document_annotate, conversation_sim, | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-g1k-card-blocks` | 2026-12-16 | 38 | 9 | 28 | feat(cards): G1k AI templates and tests for self_explanation, confidence_slider, | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-g2-card-ai-judge` | 2026-12-16 | 38 | 9 | 27 | Merge commit 'ffa81cc8b71a840a64d114db9e256a1585efe4e8' into eusam/feat-g2-card- | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-g4-domain-packs` | 2026-12-16 | 37 | 9 | 26 | Merge commit 'ffa81cc8b71a840a64d114db9e256a1585efe4e8' into eusam/feat-g4-domai | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-h1-content-checks` | 2026-12-16 | 37 | 9 | 26 | Merge commit 'ffa81cc8b71a840a64d114db9e256a1585efe4e8' into eusam/feat-h1-conte | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-i1-agent-plans` | 2026-12-16 | 47 | 9 | 33 | fix(admin_ai): db_default on 0019 agent plan columns so rollback-era code can in | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-j02-fsrs` | 2026-12-16 | 39 | 9 | 29 | fix(j02): review rate asks the allowed access_gate seam, not the resolver | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-j04b-hints-ui` | 2026-12-15 | 37 | 9 | 27 | fix(learning): J04b fix-1 honest credit note, resume opened hints, AR wording, h | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-j05-doer-kpi` | 2026-12-16 | 39 | 9 | 28 | fix(admin_ai): db_default on 0018 doer columns so rollback-era code can insert | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-j07b-sim-a11y` | 2026-12-15 | 37 | 9 | 27 | fix(a11y): J07b Esc during drag, key ownership, axe runs for three sim visuals | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-j08b-h5p-player` | 2026-12-16 | 38 | 9 | 28 | J08b fix2: Dockerfile .npmrc and ignore-scripts, lazy-iframe load timer, nginx c | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-j13a-lia-import` | 2026-12-15 | 37 | 9 | 27 | P27-13a fix-1: atomic claim, no orphan draft, AI stats on failure, user and perm | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-j15-experiments` | 2026-12-16 | 38 | 9 | 28 | test(routes): review analytics route count 25 -> 31 for J15 experiments (6 AREA_ | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-wg2-segments` | 2026-12-16 | 36 | 9 | 26 | feat(admin): Segments page with counts, funnel and heatmap (WG-2) | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-wg3-automations` | 2026-12-16 | 37 | 9 | 27 | feat(admin): Mail automations page and staff API, outbox approval only (WG-3) | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-wg4-people-import` | 2026-12-16 | 38 | 9 | 28 | feat(admin): People import page with 24h undo list at /admin/people-import (WG-4 | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-wg5-campaigns` | 2026-12-16 | 41 | 9 | 31 | fix(wg5): static t() keys in AdminCampaigns so the admin i18n gate G2 count stay | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-wg6-funnels` | 2026-12-16 | 46 | 9 | 34 | fix(wg6): static t() keys in AdminFunnels so the admin i18n gate G2 count stays  | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-wg7-cohort-tabs` | 2026-12-16 | 45 | 9 | 34 | fix(i18n): real Arabic for b3.rowAction so adminGate G7 passes | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-wt02a-seo-shell` | 2026-12-16 | 51 | 9 | 36 | feat(core): WT-02a SEO shell head tags for share bots behind WT_SEO_SHELL_ENABLE | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-wt02b-nginx-bot-routing` | 2026-12-16 | 53 | 9 | 38 | WT-02b fix1: full security headers in shell locations, 500/504, 5s timeouts, X-F | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-wt04-color-tokens` | 2026-12-16 | 37 | 9 | 27 | fix(wt04): dark teal keeps white text readable, dark success/warning/info foregr | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-wt05a-type-scale` | 2026-12-16 | 39 | 9 | 29 | fix(wt05a): drive type scale through Tailwind fontSize vars so variants and trac | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-wt05b-font-preload` | 2026-12-16 | 40 | 9 | 30 | feat(wt05b): optional font preload via VITE_WT_FONT_PRELOAD build variable | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-wt06-motion-tokens` | 2026-12-16 | 41 | 9 | 31 | fix(wt06): correct easing points, exact easing test, styles transition-all basel | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-wt07-color-guard` | 2026-12-16 | 38 | 9 | 28 | test(wt07): raw colour guard with shrink-only baseline | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-wt08-share-assets` | 2026-12-16 | 48 | 9 | 34 | feat(wt08): share image, install icons and manifest fix behind WT_SHARE_ASSETS ( | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-wt10-page-titles` | 2026-12-17 | 61 | 9 | 44 | fix(wt10): rename route field key to titleId (gitleaks generic-api-key false pos | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-wt14-live-regions` | 2026-12-16 | 53 | 9 | 38 | fix(a11y): WT-14 fix1 two mounted live regions, pricing, contact, spinner, catal | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-wt15-error-boundary` | 2026-12-16 | 48 | 9 | 34 | feat(frontend): WT-15 error boundaries behind VITE_WT_ERROR_BOUNDARY, EN+AR | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-wt16-query-retry` | 2026-12-16 | 49 | 9 | 35 | feat(frontend): WT-16 query retry and error toast rules behind VITE_WT_QUERY_RET | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-wt17-button-cursor` | 2026-12-16 | 39 | 9 | 29 | test(wt17): scan JS custom cursors, quoted url cursors, tailwind config and inde | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-wt18a-lazy-widgets` | 2026-12-16 | 51 | 9 | 37 | fix(frontend): WT-18a local catch on lazy widget imports, mounted App tests | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-wt22-save-data` | 2026-12-16 | 59 | 9 | 44 | WT-22 fix1: honest help text, Masar tests, wrapper and aria fixes, test gaps | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-wt27a-arabic-search` | 2026-12-16 | 49 | 9 | 35 | feat(courses): WT-27a Arabic-tolerant course search behind WT_SEARCH_V2_ENABLED | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-wt28-empty-state` | 2026-12-16 | 36 | 9 | 26 | feat(ui): EmptyState component with EN/AR defaults and RTL icon flip (WT-28) | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-wt40-motion-switch` | 2026-12-16 | 57 | 9 | 42 | WT-40 fix1: no storage read when off, single motion hook, confetti gated, spinne | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/feat-wt51-auth-flow` | 2026-12-17 | 53 | 9 | 38 | feat(auth): WT-51 auth flow polish behind VITE_WT_AUTH_FLOW (onboarding landing, | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/fix-seo-account-pages` | 2026-12-16 | 38 | 9 | 28 | fix(seo): title and noindex on Login, Register, ForgotPassword, Onboarding, Noti | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/fix-wt09-seo` | 2026-12-16 | 37 | 9 | 27 | fix(seo): WT-09 escape JSON-LD, noindex on token/auth pages and 404, private cer | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE after RG1b (batch) | `eusam/fix-wt12-a11y-names` | 2026-12-16 | 37 | 9 | 27 | fix(a11y): WT-12 review lows: exact EN/AR name tests, aria-current on topic dots | built on top of rg1b; its own changes = unique minus the rg1b base |
| MERGE in next batch | `eusam/feat-b1b-builder-sessions` | 2026-12-15 | 4 | 10 | 4 | fix(programs): B1b judge fixes | based on current main, small |
| MERGE in next batch | `eusam/feat-b1c-builder-pricing` | 2026-12-15 | 6 | 10 | 6 | fix(programs): B1c judge fixes (Postgres lock) | based on current main, small |
| MERGE in next batch | `eusam/feat-b2-builder-wizard` | 2026-12-17 | 8 | 10 | 7 | test(admin-nav): skip :param routes in App.tsx route list (PR 432 CI) | based on current main, small |
| MERGE in next batch | `eusam/feat-c9-feedback-outbox` | 2026-12-15 | 34 | 9 | 24 | feat(programs): C9 feedback via outbox | based on current main, small |
| MERGE in next batch | `eusam/feat-e5-pdf-handout` | 2026-12-16 | 3 | 9 | 3 | test(e5): give decks handout route the AUTH tier in the route permission matrix | based on current main, small |
| MERGE in next batch | `eusam/feat-e6-decks` | 2026-12-17 | 4 | 0 | 3 | Merge remote-tracking branch 'origin/main' into eusam/feat-e6-decks | based on current main, small |
| MERGE in next batch | `eusam/feat-h5-simulations` | 2026-12-17 | 2 | 0 | 1 | Merge remote-tracking branch 'origin/main' into eusam/feat-h5-simulations | based on current main, small |
| MERGE in next batch | `eusam/feat-h5b-instructor-hardening` | 2026-12-17 | 4 | 0 | 2 | Merge commit '5ef448f9' into eusam/feat-h5b-instructor-hardening | based on current main, small |
| MERGE in next batch | `eusam/feat-wg1-grading-queue` | 2026-12-17 | 1 | 0 | 1 | feat(wg1): grader queue page AdminGradingQueue behind PROGRAMS_ASSIGNMENTS_ENABL | based on current main, small |
| MERGE in next batch | `eusam/fix-contrast-careerpath-coach` | 2026-12-16 | 2 | 0 | 1 | Merge remote-tracking branch 'origin/main' into eusam/fix-contrast-careerpath-co | based on current main, small |
| MERGE in next batch | `eusam/fix-cron-settings` | 2026-12-16 | 2 | 0 | 1 | Merge remote-tracking branch 'origin/main' into eusam/fix-cron-settings | based on current main, small |
| MERGE (docs) after rebase on main | `eusam/docs-progress-20261215` | 2026-12-16 | 15 | 44 | 15 | docs(progress): RG0 merged, PRs 473-489, recount 15/68/162/11 | progress doc, 44 commits behind main |
| CLOSE | `eusam/feat-p14-next` | 2026-12-07 | 1 | 710 | 0 | Merge remote-tracking branch 'origin/main' into eusam/feat-p14-next | every change is already in main |
| CLOSE | `eusam/feat-p15-t6-ingestion` | 2026-12-07 | 1 | 713 | 0 | Merge remote-tracking branch 'origin/main' into eusam/feat-p15-t6-ingestion | every change is already in main |
| CLOSE | `eusam/test-practice-legal-coach` | 2026-11-27 | 1 | 1595 | 0 | Merge branch 'main' into eusam/test-practice-legal-coach | every change is already in main |
| CLOSE | `feat/masar-no-auto-enrol` | 2026-11-23 | 1 | 1641 | 0 | fix(masar): suggest courses instead of auto-enrolling learners (EDU-002) | every change is already in main |
| CLOSE | `production-ready` | 2026-07-14 | 1 | 2068 | 0 | fix: guard silk URLs behind DEBUG + INSTALLED_APPS check | every change is already in main |
| CLOSE (superseded) | `eusam/chore-deploy-release-1-script` | 2026-12-06 | 3 | 947 | 3 | chore(deploy): SUMMARY lists verify_production failure count and lines | old release-script branch; later releases replaced it |
| CLOSE (superseded) | `eusam/chore-deploy-release-2-script` | 2026-12-06 | 1 | 933 | 1 | chore(deploy): v5 deploy script (b0d0878) with TAG=release-20261206-2, fetch-onl | old release-script branch; later releases replaced it |
| CLOSE (superseded) | `eusam/chore-deploy-release-3-script` | 2026-12-06 | 1 | 933 | 1 | chore(deploy): v5 deploy script with TAG=release-20261206-3, fetch-only branch | old release-script branch; later releases replaced it |
| CLOSE (superseded) | `eusam/chore-deploy-release-4-script` | 2026-12-06 | 2 | 933 | 2 | chore(deploy): allow AlterField only for payments.0012_order_bundle_v2 (ALTER_OK | old release-script branch; later releases replaced it |
| CLOSE (superseded) | `eusam/chore-deploy-release-5-script` | 2026-12-06 | 3 | 933 | 3 | chore(deploy): release 1.2 script: TAG -5, empty ALTER_OK, age-gate env step bef | old release-script branch; later releases replaced it |
| CLOSE (superseded) | `eusam/chore-deploy-release-6-script` | 2026-12-07 | 6 | 933 | 6 | chore(deploy): v6c feature seeds in 6b, full FLAGS_ON list with per-flag URL che | old release-script branch; later releases replaced it |
| CLOSE (superseded) | `eusam/chore-deploy-release-7-script` | 2026-12-07 | 7 | 933 | 7 | chore(deploy): v7 script, allow ops.0002 by name, flags.py lookup | old release-script branch; later releases replaced it |
| CLOSE (superseded) | `eusam/chore-deploy-release-8-script` | 2026-12-07 | 8 | 933 | 8 | chore(deploy): v8 script, flags.py-aware flag check, admin checks after nginx | old release-script branch; later releases replaced it |
| CLOSE (superseded) | `eusam/chore-flags-on-v1` | 2026-12-06 | 1 | 872 | 1 | chore(deploy): flags_on_v1.sh turns on READY flags one at a time with re-check | old release-script branch; later releases replaced it |
| KEEP (archive) | `archive/reflog-pc-2026-11-24` | 2026-11-24 | 22 | 1770 | 21 | archive: reflog-only commits from PC M:-USAM (2026-11-24) | old history kept by owner rule; never delete |
| KEEP (archive) | `archive/untracked-docs-2026-11-24` | 2026-11-24 | 2 | 1641 | 1 | archive: 7 untracked report docs from PC (snapshot 2026-11-24) | old history kept by owner rule; never delete |
| KEEP (archive) | `fix/phase-0-critical-fixes` | 2026-08-09 | 2 | 1771 | 2 | feat: add complete implementation file with all ready-to-execute code | old history kept by owner rule; never delete |
| KEEP (archive) | `local/docs/legal-privacy-master-audit` | 2026-10-20 | 1 | 1650 | 1 | docs(finalization): Phase 0 read-only audit + completion matrix (no code change) | old history kept by owner rule; never delete |
| KEEP (archive) | `local/server-agentai/fix-phase-0-critical-fixes` | 2026-08-10 | 9 | 1771 | 8 | Merge branch 'fix/phase-0-critical-fixes' of https://github.com/Mahmoud-Elwazeer | old history kept by owner rule; never delete |
| KEEP (archive) | `local/server-agentai/stash-mvp-ready-v1` | 2026-06-26 | 2 | 2091 | 0 | WIP on mvp-ready-v1: 81b90d6 feat: complete MVP - certificates, PWA, AI services | old history kept by owner rule; never delete |
| KEEP (archive) | `setup/local-development` | 2026-06-26 | 1 | 2093 | 1 | feat: add seed scripts and complete backend configuration | old history kept by owner rule; never delete |
