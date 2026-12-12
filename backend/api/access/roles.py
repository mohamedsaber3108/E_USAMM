"""Role builder rules (P06-S2-T02). Plain functions; the views only call these.

The rule that matters: nobody can give a right they do not hold. Every code put in a role, and
every role given to a person, is checked against the acting staff member with
has_catalogue_permission. Superuser-only codes (no Django perm, not role-only) can never be put in
a new role, and nothing here writes is_superuser or is_staff.
"""
import logging
import re

from django.db import IntegrityError, transaction
from django.db.models import Count
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from api.core.audit import record
from api.core.permission_catalogue import CATALOGUE

from .models import Grant, Role, RolePermission, UserRole, active

logger = logging.getLogger(__name__)

CODE_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,62}$")
MAX_PERMISSIONS = 500
MAX_REASON = 300
FORBIDDEN_FIELDS = ("is_superuser", "is_staff", "is_system")


class RoleRefused(Exception):
    """A request the staff member can fix. ``status`` is the HTTP code, ``payload`` the JSON body."""

    def __init__(self, message, status=400, field=None):
        super().__init__(message)
        self.status = status
        self.payload = {field: [message]} if field else {"detail": message}


def assignable(code):
    perm = CATALOGUE.get(code)
    return bool(perm and (perm.django_perm or perm.role_only))


def clean_text(data, key, max_len, required=True):
    value = data.get(key)
    if value is None and not required:
        return None
    if not isinstance(value, str) or (required and not value.strip()) or len(value.strip()) > max_len:
        raise RoleRefused(f"{key} must be text of 1 to {max_len} characters." if required
                          else f"{key} must be text of at most {max_len} characters.", field=key)
    return value.strip()


def refuse_forbidden_fields(data):
    bad = [k for k in FORBIDDEN_FIELDS if k in data]
    if bad:
        raise RoleRefused("This route cannot change " + ", ".join(bad) + ".", field=bad[0])


def clean_permissions(actor, raw):
    """Sorted unique codes. Refuses unknown codes, superuser-only codes and codes the actor lacks."""
    if not isinstance(raw, list) or not all(isinstance(c, str) for c in raw):
        raise RoleRefused("permissions must be a list of codes.", field="permissions")
    codes = sorted(set(raw))
    if len(codes) > MAX_PERMISSIONS:
        raise RoleRefused("Too many permissions.", field="permissions")
    unknown = [c for c in codes if c not in CATALOGUE]
    if unknown:
        raise RoleRefused("Unknown codes: " + ", ".join(unknown[:10]), field="permissions")
    fixed = [c for c in codes if not assignable(c)]
    if fixed:
        raise RoleRefused("These codes cannot be put in a role: " + ", ".join(fixed[:10]), field="permissions")
    require_holds(actor, codes, field="permissions")
    return codes


def held_codes(user):
    """Every assignable catalogue code the user holds, in three queries at most.

    Same rule as has_catalogue_permission (staff and active; superuser holds all assignable codes;
    otherwise a Django perm, an active role or an active grant), computed once instead of per code.
    """
    if not (user and user.is_authenticated and user.is_active and user.is_staff):
        return set()
    if user.is_superuser:
        return {c for c in CATALOGUE if assignable(c)}
    perms = user.get_all_permissions()
    via_access = set(active(Grant.objects.filter(user=user)).values_list("code", flat=True))
    role_ids = active(UserRole.objects.filter(user=user)).values("role_id")
    via_access |= set(RolePermission.objects.filter(role_id__in=role_ids).values_list("code", flat=True))
    return {c for c, p in CATALOGUE.items()
            if assignable(c) and ((p.django_perm and p.django_perm in perms) or c in via_access)}


def risk_of(code):
    """Why a code needs care: export, pii, access, money, ai, or None. Shown as a warning in the builder."""
    if code == "users.pii.reveal":
        return "pii"
    if code.endswith(".export"):
        return "export"
    if code.startswith(("users.grant.", "users.session.")) or code == "users.user.set_status":
        return "access"
    if (code.startswith(("finance.", "pricing.", "legal.")) and code != "pricing.view") or code.endswith(".refund"):
        return "money"
    if code.startswith(("ai_control.", "ai_agent.")):
        return "ai"
    return None


ROLE_MANAGEMENT = ("users.grant.configure", "users.grant.assign")


def require_holds(actor, codes, field=None):
    """403 unless the actor holds every assignable code in ``codes`` (no escalation)."""
    held = held_codes(actor)
    lacking = [c for c in codes if assignable(c) and c not in held]
    if lacking:
        raise RoleRefused("You cannot give rights you do not hold: " + ", ".join(lacking[:10]), 403, field)


def role_codes(role):
    return sorted(RolePermission.objects.filter(role=role).values_list("code", flat=True))


def role_json(role):
    return roles_json([role])[0]


def roles_json(role_list):
    """Role rows with permissions and active member counts in two queries, however many roles."""
    ids = [r.pk for r in role_list]
    codes = {}
    for rid, code in RolePermission.objects.filter(role_id__in=ids).order_by("code").values_list("role_id", "code"):
        codes.setdefault(rid, []).append(code)
    counts = dict(active(UserRole.objects.filter(role_id__in=ids)).values_list("role_id").annotate(n=Count("pk")))
    return [{"id": r.pk, "code": r.code, "name": r.name, "name_ar": r.name_ar, "is_system": r.is_system,
             "permissions": codes.get(r.pk, []), "members": counts.get(r.pk, 0)} for r in role_list]


def notify_in_app(title, body=""):
    """P06-S2-T05 channel: the staff inbox only (no email, mail is paused). Ids only, no personal data.
    Best effort: a failure here must not undo the audited change, so it is logged and dropped."""
    try:
        from api.admin_ai.admin_notifications import notify_admins

        notify_admins("warning", "access", title, body)
    except Exception:  # noqa: BLE001
        logger.exception("access notification failed")


def _audit(actor, action, role, request, reason, **changes):
    record(actor, action, "Role", object_id=role.pk, object_repr=role.code, changes=changes,
           request=request, reason=reason)


def _set_codes(role, codes):
    have = set(role_codes(role))
    want = set(codes)
    RolePermission.objects.filter(role=role, code__in=have - want).delete()
    RolePermission.objects.bulk_create([RolePermission(role=role, code=c) for c in sorted(want - have)])
    return sorted(want - have), sorted(have - want)


def _check_code(data):
    code = data.get("code")
    if not isinstance(code, str) or not CODE_RE.match(code):
        raise RoleRefused("code must be 2 to 63 characters: a to z, 0 to 9, - and _.", field="code")
    return code


def create_role(actor, data, request=None):
    refuse_forbidden_fields(data)
    code = _check_code(data)
    name = clean_text(data, "name", 120)
    name_ar = clean_text(data, "name_ar", 120, required=False) or ""
    reason = clean_text(data, "reason", MAX_REASON)
    codes = clean_permissions(actor, data.get("permissions", []))
    try:
        with transaction.atomic():
            role = Role.objects.create(code=code, name=name, name_ar=name_ar, is_system=False)
            _set_codes(role, codes)
            _audit(actor, "role_created", role, request, reason, permissions=codes)
    except IntegrityError:
        raise RoleRefused("A role with this code exists.", 409, "code")
    return role


def clone_role(actor, source, data, request=None):
    refuse_forbidden_fields(data)
    code = _check_code(data)
    name = clean_text(data, "name", 120, required=False) or f"{source.name} (copy)"[:120]
    name_ar = clean_text(data, "name_ar", 120, required=False)
    name_ar = (f"{source.name_ar} (نسخة)"[:120] if source.name_ar else "") if name_ar is None else name_ar
    reason = clean_text(data, "reason", MAX_REASON)
    codes = [c for c in role_codes(source) if assignable(c)]
    require_holds(actor, codes, field="permissions")
    try:
        with transaction.atomic():
            role = Role.objects.create(code=code, name=name, name_ar=name_ar, is_system=False)
            _set_codes(role, codes)
            _audit(actor, "role_cloned", role, request, reason, source=source.code, permissions=codes)
    except IntegrityError:
        raise RoleRefused("A role with this code exists.", 409, "code")
    return role


def update_role(actor, pk, data, request=None):
    refuse_forbidden_fields(data)
    reason = clean_text(data, "reason", MAX_REASON)
    with transaction.atomic():
        role = Role.objects.select_for_update().filter(pk=pk).first()
        if role is None:
            raise RoleRefused("No such role.", 404)
        if role.is_system:
            raise RoleRefused("System roles cannot be changed. Clone the role instead.", 409)
        old = role_codes(role)
        # Holding the old codes too: a person with less power cannot strip a stronger role.
        require_holds(actor, old, field="permissions")
        changes = {}
        for key in ("name", "name_ar"):
            if key in data:
                new = clean_text(data, key, 120, required=key == "name") or ""
                if new != getattr(role, key):
                    changes[key] = {"from": getattr(role, key), "to": new}
                    setattr(role, key, new)
        if "permissions" in data:
            added, removed = _set_codes(role, clean_permissions(actor, data["permissions"]))
            if added or removed:
                changes["permissions"] = {"added": added, "removed": removed}
        if not changes:
            raise RoleRefused("Nothing to change. Send name, name_ar or permissions.")
        role.save()
        _audit(actor, "role_updated", role, request, reason, **changes)
    return role


def _target(user_id):
    from django.contrib.auth import get_user_model

    if isinstance(user_id, bool) or not isinstance(user_id, int):
        raise RoleRefused("user_id must be a number.", field="user_id")
    user = get_user_model().objects.filter(pk=user_id).first()
    if user is None:
        raise RoleRefused("No such user.", 404, "user_id")
    return user


def _expiry(data):
    raw = data.get("expires_at")
    if raw in (None, ""):
        return None
    when = parse_datetime(raw) if isinstance(raw, str) else None
    if when is None or when.tzinfo is None:
        raise RoleRefused("expires_at must be a date and time with a time zone.", field="expires_at")
    if when <= timezone.now():
        raise RoleRefused("expires_at must be in the future.", field="expires_at")
    return when


def assign_role(actor, pk, data, request=None):
    refuse_forbidden_fields(data)
    target = _target(data.get("user_id"))
    reason = clean_text(data, "reason", MAX_REASON)
    expires_at = _expiry(data)
    with transaction.atomic():
        role = Role.objects.select_for_update().filter(pk=pk).first()
        if role is None:
            raise RoleRefused("No such role.", 404)
        if target.pk == actor.pk:
            raise RoleRefused("You cannot change your own roles.", 409, "user_id")
        if not target.is_active:
            raise RoleRefused("This account is not active.", 409, "user_id")
        require_holds(actor, role_codes(role), field="role")
        row = UserRole.objects.select_for_update().filter(user=target, role=role).first()
        before = None
        if row is None:
            row = UserRole.objects.create(user=target, role=role, granted_by=actor, expires_at=expires_at,
                                          reason=reason)
        else:
            before = {"expires_at": row.expires_at.isoformat() if row.expires_at else None, "reason": row.reason}
            row.expires_at, row.reason, row.granted_by = expires_at, reason, actor
            row.granted_at = timezone.now()
            row.save(update_fields=["expires_at", "reason", "granted_by", "granted_at"])
        record(actor, "role_assigned", "User", object_id=target.pk, object_repr=f"user {target.pk}",
               changes={"role": role.code, "expires_at": expires_at.isoformat() if expires_at else None,
                        "renewed": before is not None, "before": before},
               request=request, reason=reason)
    return row


def unassign_role(actor, pk, data, request=None):
    refuse_forbidden_fields(data)
    target = _target(data.get("user_id"))
    reason = clean_text(data, "reason", MAX_REASON)
    with transaction.atomic():
        role = Role.objects.select_for_update().filter(pk=pk).first()
        if role is None:
            raise RoleRefused("No such role.", 404)
        if target.pk == actor.pk:
            raise RoleRefused("You cannot change your own roles.", 409, "user_id")
        require_holds(actor, role_codes(role), field="role")
        row = UserRole.objects.select_for_update().filter(user=target, role=role).first()
        if row is None:
            raise RoleRefused("This person does not have this role.", 404, "user_id")
        if set(ROLE_MANAGEMENT) & set(role_codes(role)) and \
                not active(UserRole.objects.filter(role=role)).exclude(pk=row.pk).exists():
            raise RoleRefused("This is the last holder of a role that manages roles. Give the role to someone else first.",
                              409, "user_id")
        row.delete()
        record(actor, "role_unassigned", "User", object_id=target.pk, object_repr=f"user {target.pk}",
               changes={"role": role.code}, request=request, reason=reason)
    return role.code, target.pk


def compare_roles(a, b):
    ca, cb = set(role_codes(a)), set(role_codes(b))
    return {"a": a.code, "b": b.code, "only_a": sorted(ca - cb), "only_b": sorted(cb - ca), "both": sorted(ca & cb)}
