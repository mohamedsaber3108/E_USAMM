"""Idempotent seed of system roles from the pack's starter roles (A3).

Only codes that exist in permission_catalogue.CATALOGUE are used. Roles whose
areas have no catalogue codes yet are created empty; codes arrive with later slices.
"""

from api.core.permission_catalogue import CATALOGUE

# Finance Operator keeps the finance codes and the old price edit code, and gets view only
# for the P13C editor (no package edit, publish or override).
_FINANCE = [c for c in CATALOGUE if c.startswith("finance.")] + ["pricing.price.edit", "pricing.view"]
_LEGAL = [c for c in CATALOGUE if c.startswith("legal.")]

# P08 T3: the admin chat now needs ai_agent.use. Every seeded role is an admin role, and staff
# use that chat today, so each role gets .use (no lockout at deploy). .plan goes to Super Admin and
# Content Manager, .approve to Super Admin only (it is in list(CATALOGUE) there).
_AGENT_USE = ["ai_agent.use"]
_AGENT_PLAN = ["ai_agent.use", "ai_agent.plan"]

# code: (name, name_ar, catalogue codes)
STARTER_ROLES = {
    "super_admin": ("Super Admin", "مدير النظام", list(CATALOGUE)),
    "content_manager": ("Content Manager", "مدير المحتوى", ["pricing.view", *_AGENT_PLAN]),
    "simulation_designer": ("Simulation Designer", "مصمم المحاكاة", [*_AGENT_USE]),
    "finance_operator": ("Finance Operator", "مشغل المالية", [*_FINANCE, *_AGENT_USE]),
    "analyst": ("Analyst", "محلل", ["finance.payment.view", *_AGENT_USE]),
    "support_agent": ("Support Agent", "وكيل الدعم", ["finance.payment.view", *_AGENT_USE]),
    "qa_operator": ("QA Operator", "مشغل الجودة", [*_AGENT_USE]),
}


def seed_roles():
    from api.access.models import Role, RolePermission

    for code, (name, name_ar, codes) in STARTER_ROLES.items():
        role, _ = Role.objects.update_or_create(
            code=code, defaults={"name": name, "name_ar": name_ar, "is_system": True}
        )
        for perm in codes:
            if perm in CATALOGUE:
                RolePermission.objects.get_or_create(role=role, code=perm)
