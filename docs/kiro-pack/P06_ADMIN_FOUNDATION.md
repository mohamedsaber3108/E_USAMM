# P06 — Admin Foundation: Shell, RBAC, MFA, Audit, Notifications & Approvals

Send with `01_GLOBAL_RULES.md`. Decisions A1–A4. Can run in parallel with P01.

## PART A — EXECUTE

### A1. Inventory first (deliverable before code)
Write `docs/admin/ADMIN_CAPABILITY_MATRIX.md`: every learner-facing feature in E-USAM (routes in `App.tsx`, apps in `backend/api/*`) → what the admin must be able to view/create/edit/publish/delete/export → existing admin page/endpoint (if any) → gap. This is the to-do list for P07/P08. Include landing page sections, courses, cards, simulations, bundles, programs, certificates, challenges, badges, notifications, pricing, FX, orders, refunds, users, legal/privacy requests, AI settings, email accounts, system settings.

### A2. Admin shell (React, existing `/admin/*` pages migrate into it, routes unchanged)
- Collapsible sidebar grouped: Overview · Learning (Courses, Cards, Programs, Learning Paths, Roadmaps, Knowledge, Content Standards) · Simulations (Studio, Packs, Leaderboards) · Commerce (Pricing, Promo Codes, Orders & Transactions, Refunds, Reconciliation, FX) · Growth (Analytics, Segments, Win-back, Campaigns, Landing CMS) · AI Studio (Agent chat, Models & routing, Prompt templates, Usage & cost) · Users & Access (Users, Roles, Permissions, Sessions) · Quality & Ops (Testing, Monitoring, Incidents, System health) · Audit & Security · Settings.
- Header: global search/command palette (`cmdk` installed), environment badge (DEV/STAGING/PROD), notifications bell, approvals counter, language (EN/AR) and theme (dark/light) persisted to admin profile, AI chat toggle (docked drawer).
- Visual identity = product tokens (`--primary`, `--deep-teal`, `--accent-teal`, fonts, radii, card styles, framer-motion curves). No third-party admin template look. Create `frontend/src/admin/design/` with documented tokens + components (KPI card with comparison period, DataTable with server pagination/sort/filter/saved views/column chooser/bulk actions, DetailDrawer, ConfirmDialog with reason field, StepUpDialog, EmptyState, ErrorState, PermissionDenied, Skeletons).
- Every page: loading/empty/error/permission states; server-side pagination.

### A3. Permission catalogue & custom roles
- Models `access.Permission(code, resource, action, scope_type, description_en/ar, sensitivity low|medium|high|critical)`, `access.Role(name, description, is_template, version)`, `access.RolePermission(role, permission, scope JSON, conditions JSON)`, `access.UserRole(user, role, scope, granted_by, reason, expires_at)`, `access.Grant` (temporary single-permission grants).
- Seed ~250 permissions generated from the capability matrix: resource × action (view, list, create, edit, publish, unpublish, archive, delete, restore, approve, export, import, refund, assign, configure, run). Scopes: platform, course(s), category, own-content.
- Enforcement: DRF permission class `HasPermission("courses.course.publish")` + object-level scope check + decorator for function views + `@requires_step_up` for sensitive. Hiding buttons is UX only.
- Merge `payments.FinancePermission` semantics into the catalogue (keep table, read via adapter; mark deprecated in ADR).
- UI: role builder (search/group permissions, clone, compare, "what can this role do?", "who has this permission?"), assignment with reason + expiry, templates (Super Admin, Content Manager, Simulation Designer, Finance Operator, Analyst, Support Agent, QA Operator) — editable.
- Tests: matrix tests for every admin endpoint (allowed/denied), escalation prevention (cannot grant permissions you don't hold), self-approval prevention.

### A4. Authentication hardening for staff
- `django-otp` TOTP mandatory for `is_staff`; recovery codes; enforce at login for admin routes and API.
- Step-up (re-enter OTP within last 5 min) for sensitive actions; session idle timeout for admin (configurable), session list + revoke, new-device login alert.
- Admin URL prefix configurable via settings/env (not via UI); rate limits on admin auth (`django-ratelimit` installed); lockout with alerting.
- Staff offboarding action: disables account, revokes sessions/tokens/grants, reassigns pending approvals.

### A5. Audit trail (extend `core.AdminAuditLog`)
Fields ensured: actor, action (permission code), object type/id, before/after (redacted), reason, approval id, correlation id, ip, user agent, timestamp. Write via a single `audit()` helper used by all admin writes. Immutable (no update/delete API). UI with filters and export (export itself audited and permission-gated).

### A6. Approvals center
`ops.ApprovalRequest(type, payload, requested_by, required_permission, approvers_required, status, expires_at, executed_at, result)`. Policy table defines which actions need approval and thresholds (bulk export > N rows, refund > X EGP, price change > Y%, mass publish > Z items, role escalation, gateway credential changes). Execution re-checks permissions at execution time. Requester cannot approve own request.

### A7. Notifications inbox for admins
Extend `notifications` with admin channel: severity (info/warning/high/critical), category (payments, learning, simulations, AI, technical, security, approvals), entity link, dedup key, status (new/ack/assigned/snoozed/resolved), owner. Delivery: in-app + email (Gmail/SES) for high/critical; quiet hours; cooldowns.

### A8. Data export controls
Exports run as rq jobs, require reason + preview count, step-up for PII, dual approval above threshold, column masking by permission, watermark (admin id + export id), expiring signed link, audit log of download.

### A9. Users management (learners and staff)
- User directory: server-side search/filter (email, name, status, enrollments, spend, last activity, language, segment), masked PII by default (reveal requires permission + audited).
- User detail page tabs: Overview & lifecycle · Enrollments & progress (per course/lesson mastery) · Simulations & Performance Profiles · Certificates · Orders, payments, refunds, promo redemptions · Entitlements (source + expiry) · Reviews & discussions · AI usage (metadata only, no conversation text unless policy allows) · Notifications sent · Security (sessions, devices, MFA for staff) · Privacy/consent requests (legal app) · Internal notes · Audit history.
- Entitlement/credit/package actions in this page call the P13B service and share UI components with P13C §8 (single implementation).
- Actions (permission + reason + audit; step-up where sensitive): suspend/reactivate, force logout, send password reset/verification (never view passwords), grant/revoke course or feature access with expiry, reset a course progress, re-issue certificate, add note/support flag, start win-back, export user data (privacy request flow).
- No admin can ever see plaintext passwords, full card data, or secrets.

### A10. Module registry, feature flags, kill switches ("plugins")
- `ops.AdminModule(code, version, label_en/ar, icon, route, required_permission, status enabled|disabled|preview|deprecated, health_check)` drives the admin sidebar: a module appears only when enabled AND the user has its permission AND its backend health check passes.
- `ops.FeatureFlag(key, description, enabled, rollout % , segment, environment, expires_at)` with a cached evaluator usable in backend and frontend (`/api/v1/flags`). New features of every phase ship behind a flag.
- Kill switches (flags marked `kill_switch=True`) for: AI companion, AI agent, simulation v2, course generation, campaigns, promo codes, checkout — toggling requires permission + reason + audit + notification.

### A11. Encryption, secrets, email accounts
- Secrets only in env/secret store; document rotation procedure for Bedrock keys, Gmail OAuth, DB, Django `SECRET_KEY`, webhook secrets; admin "Integrations" page shows status/last rotation, never values.
- Field-level encryption (e.g. `django-cryptography` or Fernet via a small helper — ADR) for sensitive fields: OAuth refresh tokens in `core.GmailAccount`, gateway credentials, learner phone/address if stored.
- Email accounts admin (extends existing `GmailAccount` multi-account rotation): add/enable/disable accounts, primary vs rotation, daily quota, delivery health, test send — permission-gated and audited.
- TLS everywhere, secure cookies, CSRF, strict security headers (CSP report-only first, then enforced).

### Gate
All existing admin pages live inside the new shell; every admin endpoint enforced by catalogue permissions (tests green); MFA enforced for staff; approvals work for at least export + refund + role escalation.

## PART B — THINK & EXTEND
1. Passkeys/WebAuthn as second factor (evaluate `django-otp-webauthn` or similar; license/maintenance).
2. Decide whether the admin should move to a separate subdomain (`admin.edu…`) — list nginx/cookie/CSRF implications.
3. Propose ABAC conditions worth supporting now (e.g. "edit courses only in category X", "refund only < 500 EGP").
4. Propose how this foundation becomes the shared ecosystem control plane later (module registry, product adapters) without coupling now.


## Addendum (P18)
Add permissions `ai_control.manage` (Super Admin only, step-up MFA) and `ai_control.view_usage`; add `/admin/ai-control` to the Super Admin nav.
