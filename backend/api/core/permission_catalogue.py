"""P06 permission catalogue, slice 1 (plain code, no models, no migration).

Catalogue codes look like ``resource.object.action``. The finance codes are an
adapter over the existing ``payments.FinancePermission`` Django perms, so group
and user grants made today keep working (ADR-P06-005).

shortcut: the catalogue is a hand-written dict. Move it to the access.Permission
table (plan task 6) when custom roles are built.
"""

from dataclasses import dataclass

SENSITIVITY = ("low", "medium", "high", "critical")


@dataclass(frozen=True)
class CataloguePermission:
    code: str
    django_perm: str  # "<app_label>.<codename>"
    sensitivity: str
    description: str
    # P13C T5: no Django perm; granted only through access roles or grants (and to superusers).
    role_only: bool = False


def _role_only(code, sensitivity, description):
    return CataloguePermission(code, "", sensitivity, description, role_only=True)


def _finance(code, codename, sensitivity, description):
    return CataloguePermission(code, f"payments.{codename}", sensitivity, description)


CATALOGUE = {
    p.code: p
    for p in (
        _finance("finance.payment.view", "payment_view", "medium", "View payments and financial data"),
        _finance("finance.payment.refund", "payment_refund", "high", "Request refunds"),
        _finance("finance.refund.approve", "refund_approve", "critical", "Approve or reject refunds"),
        _finance("pricing.price.edit", "pricing_edit", "high", "Edit pricing"),
        _finance("finance.currency.configure", "currency_manage", "high", "Manage currencies"),
        _finance("finance.subscription.configure", "subscription_manage", "high", "Manage subscriptions"),
        _finance("finance.report.export", "financial_export", "critical", "Export financial data"),
        _finance("finance.reconciliation.run", "reconciliation_manage", "high", "Manage reconciliation"),
        _finance("legal.policy.publish", "legal_publish", "critical", "Publish legal policies"),
        _finance("legal.privacy.approve", "privacy_handle", "high", "Handle privacy requests"),
        # P18: superuser-only for now (empty django_perm: no Django perm to grant, no model).
        CataloguePermission("ai_control.manage", "", "critical", "Manage AI control settings"),
        CataloguePermission("ai_control.view_usage", "", "high", "View AI usage"),
        # P20-A2-T2: mailbox credentials. Superuser-only (empty django_perm, no grants).
        CataloguePermission("mailbox.manage_credentials", "", "critical", "Set or rotate mailbox credentials"),
        # P08 T3: admin AI agent. Role-only: granted through access roles or grants, and to superusers.
        _role_only("ai_agent.use", "high", "Use the admin AI agent chat"),
        _role_only("ai_agent.plan", "high", "Create agent plans"),
        _role_only("ai_agent.approve", "critical", "Approve and run agent plans"),
        # P13C T5: packages and prices editor. Role-only codes.
        _role_only("pricing.view", "medium", "View packages, features and prices"),
        _role_only("pricing.package.edit", "high", "Edit draft packages and prices"),
        _role_only("pricing.package.publish", "critical", "Request publishing of a package version"),
        _role_only("pricing.override.grant", "critical", "Grant entitlement overrides to users"),
        # P06-S2-T06 fix r1: showing a learner's real email and name, and searching the full directory.
        # Role-only; seeded to Super Admin only (access 0004). Not users.user.view on purpose.
        _role_only("users.pii.reveal", "critical", "Show a person's real email and name, and search by part of an email"),
        # P27-01: role-only codes. lia_import.manage starts AI-assisted imports of untrusted files (spend and
        # prompt risk), experiments.manage changes what learners see. "high" for both (default taken, Lead may change).
        _role_only("lia_import.manage", "high", "Import LiaScript files into draft courses"),
        _role_only("experiments.manage", "high", "Create and stop A/B experiments"),
        # REG-1 (pack wave W1): role-only, nothing enforces them until the item lands. Sensitivity is a default
        # (Lead may change): AI spend and mail to many people are high, sending is critical.
        _role_only("programs.builder.run", "high", "Run the program builder (spends AI credits)"),
        _role_only("programs.deck.edit", "medium", "Edit program deck settings"),
        _role_only("ops.segment.view", "medium", "View learner segments, funnels and heatmaps"),
        _role_only("ops.campaign.manage", "high", "Create and edit email campaigns"),
        _role_only("ops.campaign.send", "critical", "Approve and send an email campaign"),
        _role_only("promo.partner.manage", "high", "Manage partner attribution on promo codes"),
        # P06 T3: the four admin_ai checks that were local "is superuser" classes. Superuser-only
        # (empty django_perm, not role_only): no role or grant can give them, same as before.
        CataloguePermission("users.user.set_status", "", "critical", "Change is_staff or is_active of a user"),
        CataloguePermission("users.grant.manage", "", "critical", "Create or revoke a user's feature grant"),
        CataloguePermission("ops.backup.record", "", "high", "Record a backup or restore test"),
        CataloguePermission("ops.flag.toggle", "", "high", "Switch an admin module flag"),
        CataloguePermission("ops.launch_state.view", "", "high", "Read the launch state page"),
        # C4 campaigns: role-only (a grant or role can give them, plain staff has none; superuser passes).
        _role_only("ops.campaigns.manage", "high", "Create, edit, preview and test-send email campaigns"),
        _role_only("ops.campaigns.approve", "critical", "Approve an email campaign made by someone else"),
        _role_only("ops.campaigns.send", "critical", "Start or continue the send of an approved email campaign"),
    )
}

# P06-S2-T01: resource x action codes from docs/admin/ADMIN_CAPABILITY_MATRIX.md and the pack (A3).
# All are role-only: nothing enforces them yet, no Django perm backs them, and no seeded role except
# Super Admin holds them. Seeding them gives no existing user a new right.
MATRIX_RESOURCES = (
    ("users", "user"), ("users", "grant"), ("users", "session"), ("audit", "log"),
    ("ops", "flag"), ("ops", "backup"), ("analytics", "report"), ("courses", "course"),
    ("courses", "bundle"), ("courses", "certificate"), ("careers", "roadmap"),
    ("gamification", "challenge"), ("notifications", "message"), ("simulations", "simulation"),
    ("programs", "program"), ("cards", "card"),
)
MATRIX_ACTIONS = {
    "view": "low", "list": "low",
    "create": "medium", "edit": "medium", "unpublish": "medium", "archive": "medium",
    "restore": "medium", "assign": "medium", "import": "medium", "run": "medium",
    "publish": "high", "delete": "high", "approve": "high", "export": "high",
    "refund": "high", "configure": "high",
}


def _matrix_codes():
    for area, obj in MATRIX_RESOURCES:
        for action, sensitivity in MATRIX_ACTIONS.items():
            code = f"{area}.{obj}.{action}"
            if code not in CATALOGUE:
                yield _role_only(code, sensitivity, f"{action.capitalize()} {obj} ({area})")


CATALOGUE.update({p.code: p for p in _matrix_codes()})


def has_catalogue_permission(user, code: str) -> bool:
    """True if the active, authenticated staff user holds the catalogue permission.

    Non-staff users get False even with the grant, as in payments/permissions.py.

    Unknown code: False (fail closed). Superusers pass, as in payments/permissions.py.
    """
    perm = CATALOGUE.get(code)
    if perm is None:
        return False
    if not (user and user.is_authenticated and user.is_active and user.is_staff):
        return False
    if user.is_superuser:
        return True
    if not perm.django_perm and not perm.role_only:  # superuser-only code (ai_control.*): no grants either
        return False
    if perm.django_perm and user.has_perm(perm.django_perm):
        return True
    return _has_access_grant(user, code)


def _has_access_grant(user, code: str) -> bool:
    """True if a non-expired access.UserRole (via its role) or access.Grant gives the code."""
    from api.access.models import Grant, RolePermission, UserRole, active

    if active(Grant.objects.filter(user=user, code=code)).exists():
        return True
    role_ids = active(UserRole.objects.filter(user=user)).values("role_id")
    return RolePermission.objects.filter(role_id__in=role_ids, code=code).exists()


def can_grant(granter, code: str, target=None) -> bool:
    """Escalation guard: the granter must hold the code; nobody self-grants a critical code."""
    perm = CATALOGUE.get(code)
    if perm is None or not has_catalogue_permission(granter, code):
        return False
    if perm.sensitivity == "critical" and target is not None and target == granter:
        return False
    return True
