# Admin capability matrix (P06 task 8, plan A1)

Date: 2026-12-05. Base: main b530ec2. Docs only, no code changed.
Method: routes read from `frontend/src/App.tsx` lines 199-218. Endpoints read from `backend/api/*/urls.py`. Permission classes read from the view files. Catalogue from `eusam/feat-p06-admin-foundation:backend/api/core/permission_catalogue.py` (PR 96, not yet merged). Nothing was run.

Legend: `IsAdminUser` = any staff user. `Superuser` = `IsSuperuser` local copy. `Finance:x` = `payments.FinancePermission` check. `Group:x` = `IsInGroup('x')`. "Target code" is a proposed `resource.object.action` code. Only the 10 finance codes exist in the catalogue today. All other codes are proposals for the P06 task 6 seed.

## 1. Admin routes (frontend)

All 20 routes sit under `AdminLayout` and are wrapped in `AdminRoute`. That wrapper is UX only. The API must enforce the rule.

| Route | Page | Backend it calls (section 2) | Gap |
|---|---|---|---|
| `/admin` | AdminDashboard | admin_ai users stats, analytics overview | none known |
| `/admin/simulations/generate` | AdminSimulationGenerator | simulations admin generate | no edit, publish or archive page for simulations |
| `/admin/challenges` | AdminChallenges | gamification global-challenges | no badge admin found |
| `/admin/users` | AdminUsers | admin_ai users | no roles page, no masked PII, no export |
| `/admin/knowledge` | AdminKnowledge | not traced | not checked |
| `/admin/courses` | AdminCourses | courses admin | no card or lesson editing here |
| `/admin/bundles` | AdminBundles | bundles admin, course-bundles | no approval step on price |
| `/admin/certificates` | AdminCertificates | certificates, templates | read-only list for Reviewer group |
| `/admin/notifications` | AdminNotifications | notifications admin | Support group only |
| `/admin/learning-paths` | AdminLearningPaths | onboarding learning-paths | none known |
| `/admin/roadmaps` | AdminRoadmaps | careers admin | none known |
| `/admin/content-standards` | AdminContentStandards | not traced | not checked |
| `/admin/system-health` | AdminSystemHealth | admin_ai health | no incidents view |
| `/admin/backup` | AdminBackup | admin_ai backup-status | records status only, no backup run |
| `/admin/integrations` | AdminIntegrations | admin_ai integrations | read-only view |
| `/admin/feature-flags` | AdminFeatureFlags | admin_ai feature-flags | flags not enforced anywhere (plan 1.A10) |
| `/admin/audit-log` | AdminAuditLog | admin_ai audit-log | no reason, approval or correlation columns |
| `/admin/leaderboard-analytics` | AdminLeaderboardAnalytics | admin_ai leaderboard-analytics | none known |
| `/admin/finance` | AdminFinance | payments admin finance | no refund approve action here |
| `/admin/pricing` | AdminPricing | courses pricing admin | no approval for price edits |

## 2. Admin API endpoints (backend)

Prefixes: admin_ai `/api/v1/admin/`, users `/api/v1/auth/admin/`, others as in each `urls.py`. Router entries give full CRUD unless noted.

| Endpoint (path) | Current permission | Target code | Gap |
|---|---|---|---|
| admin_ai `users/`, `users/stats/`, `users/<id>/` | `IsAdminUser` | `users.user.view` | any staff can read all users |
| admin_ai `users/<id>/timeline/`, `notes/`, `access/` | `IsAdminUser` | `users.user.view` | notes write is not separate from read |
| admin_ai `users/<id>/grants/` | GET staff, POST Superuser (per docstring) | `users.grant.assign` | no reason, no expiry rule, no approval |
| admin_ai `users/<id>/grants/<id>/` revoke | `_IsSuperuser` | `users.grant.assign` | local copy of IsSuperuser |
| admin_ai `audit-log/` | `IsAdminUser` | `audit.log.view` | any staff reads the whole log |
| admin_ai `health/` | `IsAdminUser` | `ops.health.view` | none |
| admin_ai `monthly-report/` | `IsAdminUser` | `analytics.report.view` | no export control |
| admin_ai `leaderboard-analytics/` | `IsAdminUser` | `analytics.report.view` | none |
| admin_ai `backup-status/` | GET staff, POST Superuser (per docstring) | `ops.backup.configure` | records only |
| admin_ai `integrations/` | `IsAdminUser` | `ops.integration.view` | none |
| admin_ai `feature-flags/` | GET staff, POST Superuser (per docstring), audited | `ops.flag.configure` | no step-up, no rollout, no kill switch |
| admin_ai AI chat view | `IsAdminUser` | `ai.agent.run` | one gate for all agent tools |
| admin_ai analytics view | `IsAdminUser` | `analytics.report.view` | none |
| users `admin/users/<id>/revoke-sessions/` | `IsAuthenticated`, superuser check inside view (per docstring, body not read) | `users.session.revoke` | check lives in view, not a permission class |
| analytics `overview/`, `users/`, `courses/` | `IsAdminUser` | `analytics.report.view` | none |
| courses `admin/courses/` list | `IsAdminUser` | `courses.course.view` | none |
| courses `admin/courses/<id>/status/` | `CanChangeCourse` | `courses.course.publish` | publish and edit are one right |
| courses `admin/courses/<id>/learning-mode/` | GET `IsAdminUser`, write `CanChangeCourse` | `courses.course.edit` | none |
| courses `admin/course-bundles` | `IsAdminUser` | `courses.bundle.edit` | none |
| courses `admin/certificates` | `Group:Reviewer` | `courses.certificate.view` | group, not catalogue |
| courses `admin/certificate-templates` | `IsAdminUser` | `courses.certificate.configure` | none |
| courses `pricing/admin/courses/` | `IsAdminUser` | `pricing.price.view` | none |
| courses `pricing/admin/courses/<id>/`, `bulk/` | `CanEditPricing` | `pricing.price.edit` (exists) | no approval for bulk |
| courses `pricing/admin/summary/`, `rates/` | `IsAdminUser` | `pricing.price.view` | none |
| courses `pricing/admin/rates/<code>/`, `rates/sync/` | `CanManageCurrency` | `finance.currency.configure` (exists) | none |
| courses `pricing/admin/settings/` | per-method `get_permissions` (not read) | `pricing.price.edit` | check needed |
| bundles `admin/bundles`, `admin/promotions` | `IsAdminUser` plus `FinanceWriteMixin` (mixin not read) | `pricing.price.edit` | check what the mixin enforces |
| careers `admin/goals`, `roadmaps`, `stages`, `milestones` | `IsAdminUser` | `careers.roadmap.edit` | none |
| onboarding `admin/learning-paths` | `IsAdminUser` | `courses.path.edit` | none |
| gamification `admin/global-challenges` | `IsAdminUser` | `gamification.challenge.edit` | none |
| notifications `admin/notifications` | `Group:Support` | `notifications.message.send` | group, not catalogue; no approval for mass send |
| notifications `admin/email-logs` | `IsAdminUser` | `notifications.log.view` | none |
| simulations `admin/generate/`, `generate/confirm/` | `IsAdminUser` | `simulations.simulation.create` | AI spend not capped per admin |
| payments `admin/finance/overview/`, `transactions/`, `refunds/` | `CanViewPayments` = Finance `payment_view` | `finance.payment.view` (exists) | refunds list only, no approve endpoint |
| payments `admin/finance/reconciliation/` | `CanManageReconciliation` | `finance.reconciliation.run` (exists) | none |

## 3. Learner feature to admin capability

| Feature | Admin needs | Exists today | Gap |
|---|---|---|---|
| Landing page sections | edit, publish | none found | missing (Landing CMS) |
| Courses | create, edit, publish, archive | list, status, learning-mode | no create or edit of lessons in admin API read here |
| Cards | create, edit, publish | none found | missing (P02, P07) |
| Simulations | generate, edit, publish | generate, confirm | no edit, publish, archive |
| Bundles | create, edit, price | bundles, course-bundles | no approval |
| Programs | create, edit | not found | missing (P10) |
| Certificates | list, templates | list, templates CRUD | no revoke or reissue found |
| Challenges | CRUD | global-challenges | no badges admin found |
| Badges | CRUD | not found | missing |
| Notifications | send, log | admin notifications, email-logs | Support group only |
| Pricing | view, edit, bulk | pricing admin | no approval step |
| FX rates | view, edit, sync | rates, sync | none |
| Orders | list, view | finance transactions | no order detail or manual action |
| Refunds | list, request, approve | list only | no approve or reject endpoint |
| Users | list, view, notes, grants, revoke sessions | present | no roles, no custom roles, no PII masking |
| Legal and privacy requests | handle, publish | `legal_publish`, `privacy_handle` codes exist, no admin view found | missing |
| AI settings | models, prompts, usage | admin_ai chat only | missing (P18) |
| Email accounts | add, test | `core.GmailAccount` model, no endpoint found | missing |
| System settings | edit | `PlatformSettings`, no admin endpoint found | missing |

## 4. Summary of gaps

1. Most endpoint rows use plain `IsAdminUser` or a local `IsSuperuser` copy. They need `HasPermission(code)` (plan task 2-3).
2. Two endpoints use groups (`Support`, `Reviewer`), not catalogue codes.
3. Only finance and pricing writes use fine permissions today, through `payments.FinancePermission`.
4. No endpoint asks for step-up or approval. P06 tasks 7 and 10 add them.
5. Missing admin surfaces: landing CMS, cards, programs, badges, legal requests, AI settings, email accounts, system settings, refund approval.
6. Not checked: `/admin/knowledge`, `/admin/content-standards` backends, `FinanceWriteMixin`, pricing settings and revoke-sessions bodies, any function view outside the `urls.py` files grepped.
