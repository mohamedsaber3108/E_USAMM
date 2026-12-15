"""T-11b integrations list: which outside services have their settings filled in.

Returns names and a state only. A setting value is never put in a response.
The list is written by hand; add a row here when a new service is wired in.
"""

from django.conf import settings

# (key, group, setting names). A setting name is also its environment variable name.
INTEGRATIONS = (
    ("stripe", "payments", ("STRIPE_SECRET_KEY", "STRIPE_WEBHOOK_SECRET")),
    ("paymob", "payments", ("PAYMOB_API_KEY", "PAYMOB_INTEGRATION_ID", "PAYMOB_HMAC_SECRET")),
    ("fawry", "payments", ("FAWRY_MERCHANT_CODE", "FAWRY_SECURITY_KEY")),
    (
        "bank_of_alexandria",
        "payments",
        (
            "BANK_OF_ALEXANDRIA_MERCHANT_ID",
            "BANK_OF_ALEXANDRIA_API_KEY",
            "BANK_OF_ALEXANDRIA_WEBHOOK_SECRET",
            "BANK_OF_ALEXANDRIA_BASE_URL",
        ),
    ),
    (
        "cognito",
        "sign_in",
        ("AWS_COGNITO_USER_POOL_ID", "AWS_COGNITO_APP_CLIENT_ID", "AWS_COGNITO_APP_CLIENT_SECRET"),
    ),
    ("google_oauth", "sign_in", ("GOOGLE_OAUTH_CLIENT_ID",)),
    ("github_oauth", "sign_in", ("GITHUB_OAUTH_CLIENT_ID", "GITHUB_OAUTH_CLIENT_SECRET")),
    ("career_api", "api", ("CAREER_API_KEY",)),
)


def _is_set(name):
    return str(getattr(settings, name, "") or "").strip() != ""


ROTATION_STALE_DAYS = 180  # shortcut: one fixed limit for every secret, make it a setting when the owner picks per-secret limits


def rotation_enabled(user=None):
    from .flags import is_enabled

    return is_enabled("integrations_rotation", user)


def _age_days(moment, now):
    return None if moment is None else max((now - moment).days, 0)


def build_rotation():
    """P06-S2-T12: when each stored secret was last set or rotated. Dates and counts only, no values.

    Master key: set or not, and how many keys are loaded (more than one means a rotation is in progress).
    Mailboxes: last set or rotate from the audit log. AI vault: rotated_at, else created_at.
    """
    import os

    from django.utils import timezone

    from api.core.models import AdminAuditLog, GmailAccount
    from services import secret_box

    from .models import AIProviderCredential

    now = timezone.now()
    keys = [k for k in os.environ.get(secret_box.ENV_NAME, "").split(",") if k.strip()]

    boxes = list(GmailAccount.objects.all())
    last = {}
    rows = AdminAuditLog.objects.filter(
        model_name="GmailAccount", action="update",
        object_id__in=[str(b.pk) for b in boxes],
        changes__op__in=["credential_set", "credential_rotate"],
    ).order_by("created_at").values_list("object_id", "created_at")
    for object_id, created in rows:
        last[object_id] = created  # ascending, so the newest wins

    def state(has_secret, moment):
        if not has_secret:
            return "not_set"
        age = _age_days(moment, now)
        return "unknown" if age is None else ("stale" if age > ROTATION_STALE_DAYS else "ok")

    mailboxes = []
    for b in boxes:
        moment = last.get(str(b.pk))
        mailboxes.append({
            "id": b.pk, "name": b.name, "provider": b.provider, "has_secret": b.has_secret,
            "rotated_at": moment.isoformat() if moment else None,
            "age_days": _age_days(moment, now), "state": state(b.has_secret, moment),
        })
    vault = []
    for c in AIProviderCredential.objects.all():
        moment = c.rotated_at or c.created_at
        has = bool(c.encrypted_secret)
        vault.append({
            "id": c.pk, "provider": c.provider, "label": c.label, "version": c.version,
            "is_active": c.is_active, "has_secret": has,
            "rotated_at": moment.isoformat() if moment else None,
            "age_days": _age_days(moment, now), "state": state(has, moment),
        })
    return {
        "stale_after_days": ROTATION_STALE_DAYS,
        "master_key": {"set": bool(keys), "key_count": len(keys)},
        "mailboxes": mailboxes,
        "ai_vault": vault,
    }


def build_status():
    """List of {key, group, state, vars:[{name, set}]}. state: set, partial or not_set."""
    out = []
    for key, group, names in INTEGRATIONS:
        flags = [{"name": n, "set": _is_set(n)} for n in names]
        count = sum(1 for f in flags if f["set"])
        state = "set" if count == len(flags) else ("not_set" if count == 0 else "partial")
        out.append({"key": key, "group": group, "state": state, "vars": flags})
    return out
