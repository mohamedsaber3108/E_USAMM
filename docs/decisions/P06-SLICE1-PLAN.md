# P06 Slice 1: code audit and task plan

Base: origin/main e3af7f0. Branch: eusam/feat-p06-admin-foundation.
Method: read code, grep callers. Pack docs were not trusted.

## 1. PART A classification

| Task | Status | Evidence |
|---|---|---|
| A1 Capability matrix doc | MISSING | `docs/admin/` does not exist |
| A2 Admin shell (sidebar, header, tokens, DataTable etc.) | PARTIAL | `frontend/src/components/admin/AdminLayout.tsx` exists; 20 `/admin/*` routes in `frontend/src/App.tsx` lines 199-218, each wrapped in `AdminRoute`. `cmdk` is in `frontend/package.json`. No `frontend/src/admin/design/`, no grouped nav spec, no env badge or approvals counter checked |
| A3 Catalogue, roles, custom roles | MISSING (models) / PARTIAL (finance) | No `access` app (`backend/api/` has none). Only `payments.FinancePermission` (managed=False, 10 Django perms) in `backend/api/payments/models.py:686`, enforced by `backend/api/payments/permissions.py` in `payments/admin_views.py` (4 views) |
| A3 DRF `HasPermission` class | MISSING | Admin views use `IsAdminUser` or a local `IsSuperuser` copy (`admin_ai/views.py:39`, `views_ops.py:282`, `views_users.py:32`) |
| A4 MFA / step-up | MISSING | `django-otp` is not in `backend/pyproject.toml`. `django-ratelimit` is (line 38) |
| A4 Admin session timeout, session list | PARTIAL | `PlatformSettings.session_timeout_minutes` (core/models.py), `users/tests_sessions.py` exist. Admin-specific idle timeout not verified |
| A4 Rate limits on auth | REAL (generic) | `api/core/decorators.py` `ratelimit_view`, trusted-proxy `client_ip` |
| A4 Admin URL prefix from env | MISSING | no `ADMIN_URL` in settings |
| A5 Audit trail | PARTIAL | `core.AdminAuditLog` insert-only (`core/models.py:350`), one writer `core/audit.record()` (`core/audit.py`). Has user, action, model_name, object_id, object_repr, changes, ip. Missing: reason, approval id, correlation id, user agent, before/after split. Writers: admin_ai views, users views, courses pricing views. UI `/admin/audit-log` exists |
| A6 Approvals | MISSING | no `ops` app, no `ApprovalRequest` |
| A7 Admin notifications | MISSING | `notifications.Notification` is learner-only |
| A8 Export controls | MISSING | no export job, no watermark |
| A9 User management | PARTIAL | `admin_ai/views_users.py`, `UserNote`, `/admin/users`, `users/tests_admin_escalation.py`. Tabs, masked PII and reveal audit not verified |
| A10 Module registry | PARTIAL | `admin_ai/flags.py` `MODULES` (11 hard-coded keys) + `admin_ai.FeatureFlag(key, enabled, reason)`; `/admin/feature-flags`. Not enforced anywhere (`"enforced": False`). No rollout %, segment, env, expiry, kill_switch, no `AdminModule` |
| A10 Flags API `/api/v1/flags` | MISSING | |
| A11 Field encryption | MISSING | no cryptography helper found; `GmailAccount` exists in core |
| A11 Email accounts admin | PARTIAL | `core.GmailAccount` model; admin UI not checked |
| A11 Integrations page | PARTIAL | `/admin/integrations` route exists |

## 2. Conflicts between pack and code

1. Pack 01 says `FinancePermission` is "declared, NOT enforced". Code: it IS enforced
   (`payments/admin_views.py`, 4 views). The adapter must keep those checks identical.
2. Pack names `ops.FeatureFlag`. A model `admin_ai.FeatureFlag` already exists (T-11c) with data.
   Decision: extend it by additive columns; do not create a second table (ADR-P06-001).
3. Pack says "10 perms" is a start; codenames use `_` (`payment_view`), catalogue codes use `.`
   (`finance.payment.view`). Mapping table needed.
4. Pack A5 says "extend AdminAuditLog". Fields are fixed-length (`action` 50). Additive columns only.
5. `PlatformSettings.feature_*` (8 booleans) and `FeatureFlag` are two flag systems. P18 owns the bridge; P06 must not merge them.
6. Pack assumes `django-otp` is installed. It is not. Adding it needs a DEPENDENCIES.md row (rule 8).
7. Three copies of `IsSuperuser` exist. They are tiny; replace later through `HasPermission`.

## 3. Ordered tasks (small, additive)

| # | Task | Files | Migration | Test |
|---|---|---|---|---|
| 1 | Permission catalogue as plain code + finance adapter (codes, sensitivity, mapping to existing Django codenames, `has_catalogue_permission`) | `backend/api/core/permission_catalogue.py` | No | `core/tests_permission_catalogue.py` |
| 2 | DRF `HasPermission(code)` using task 1 | `core/permission_classes.py` | No | allowed/denied matrix |
| 3 | Replace 3 local `IsSuperuser` and `IsAdminUser` per endpoint with `HasPermission`; endpoint matrix test | admin_ai views, route test | No | `core/tests_route_permissions.py` extended |
| 4 | Audit extra columns: reason, correlation_id, user_agent, approval_id (nullable); `record()` takes them | `core/models.py`, `core/audit.py` | Yes, add only | extend `tests_audit_insert_only.py` |
| 5 | FeatureFlag extra columns (description, rollout_pct, environment, expires_at, kill_switch); evaluator; `/api/v1/flags` | `admin_ai/models.py`, `flags.py` | Yes, add only | `tests_feature_flags.py` |
| 6 | `access` models (Permission, Role, RolePermission, UserRole, Grant) + seed from catalogue | new app `api/access` | Yes, new tables | model + escalation tests |
| 7 | `ops.ApprovalRequest` + policy table (export, refund, role escalation) | new app `api/ops` | Yes, new tables | self-approval test |
| 8 | A1 matrix doc | `docs/admin/ADMIN_CAPABILITY_MATRIX.md` | No | n/a |
| 9 | Admin shell design folder, grouped sidebar | `frontend/src/admin/design/`, `AdminLayout.tsx` | No | vitest + tsc |
| 10 | django-otp TOTP, step-up (needs ADR-P06-002 and dependency row) | settings, users | Yes (otp tables) | login tests |
| 11 | Admin notifications channel, export controls, encryption helper | later slices | Yes | later |

This slice implements task 1 only.

## 4. What will not change

- No rename or drop of any model, table, route or endpoint.
- `FinancePermission` table and Django perm codenames stay. `payments/permissions.py` untouched.
- `/admin/*` routes stay as they are.
- `admin_ai.FeatureFlag` keeps its table and rows.
- No new dependency in this slice. No MFA, no passkeys, no subdomain move.

## 5. Owner decisions needed

- Approve adding `django-otp` (license BSD-2, maintained) before task 10.
- Approve refund/export approval thresholds (pack gives X, N, Y, Z, no values).

## 6. Grant endpoint slice: required rules (from PR 107 Security 6)

When the grant and role-assignment endpoint is built, it must:

1. Check every code in a role being assigned with `can_grant`, not only single codes.
2. Cap the expiry of a new grant or role at the granter's own expiry.
3. Accept only staff users as the target.
4. Require an approval step for critical codes.
5. Write an audit row for every grant, revoke or role change.
