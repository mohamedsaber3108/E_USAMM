"""EDU-ADM-22 part 1: user timeline, staff notes, time-limited feature grants, "why access".

Staff read everything here. Notes: staff. Grants and their revoke: superuser only, like the
existing is_active / is_staff switch (AdminUserDetailView). Every write records an
AdminAuditLog row in the same transaction (fail closed).
"""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.permissions import BasePermission, IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.audit import record

from .flags import DEFAULTS
from .models import FeatureGrant, UserNote

TIMELINE_LIMIT = 100
# Audit detail keys staff may see on the timeline; any other key a writer stores is dropped.
TIMELINE_CHANGE_KEYS = frozenset({
    "is_active", "is_staff", "sessions_revoked", "sessions_ended",
    "note_id", "grant_id", "key", "days",
})
# "message" (free text from the Django admin mirror) is left off: a later writer could put personal data in it.


class _IsSuperuser(BasePermission):
    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and u.is_active and u.is_superuser)


def _target(user_id):
    return get_object_or_404(get_user_model(), pk=user_id)


def _grant_json(g, now):
    return {
        "id": g.id,
        "key": g.key,
        "reason": g.reason,
        "expires_at": g.expires_at.isoformat(),
        "created_at": g.created_at.isoformat(),
        "granted_by": getattr(g.granted_by, "email", None),
        "revoked_at": g.revoked_at.isoformat() if g.revoked_at else None,
        "active": g.is_active(now),
    }


def _note_json(n):
    return {"id": n.id, "text": n.text, "author": getattr(n.author, "email", None), "created_at": n.created_at.isoformat()}


class AdminUserTimelineView(APIView):
    """GET /api/v1/admin/users/<id>/timeline/: newest first, at most 100 events."""

    permission_classes = [IsAdminUser]

    def get(self, request, user_id):
        target = _target(user_id)
        return Response({"user_id": target.pk, "events": build_timeline(target), "limit": TIMELINE_LIMIT})


def build_timeline(target):
    """Newest-first list of at most TIMELINE_LIMIT events for one user (shared with Learner 360)."""
    from api.core.models import AdminAuditLog
    from api.courses.models import CourseEnrollment
    from api.payments.models import Order

    events = [(target.date_joined, {"kind": "joined"})]
    if target.last_login:
        events.append((target.last_login, {"kind": "last_login"}))
    # "User" from our own writers, "user" from the Django admin LogEntry mirror (core/signals.py).
    audit = AdminAuditLog.objects.filter(model_name__iexact="user", object_id=str(target.pk)).select_related("user")
    for row in audit.order_by("-created_at")[:TIMELINE_LIMIT]:
        changes = row.changes if isinstance(row.changes, dict) else {}
        events.append((row.created_at, {"kind": "admin_" + row.action, "by": getattr(row.user, "email", None),
                                        "changes": {k: v for k, v in changes.items() if k in TIMELINE_CHANGE_KEYS}}))
    enrols = CourseEnrollment.objects.filter(user=target).select_related("course").order_by("-enrolled_at")
    for e in enrols[:TIMELINE_LIMIT]:
        events.append((e.enrolled_at, {"kind": "enrolled", "course": e.course.title}))
        if e.completed_at:
            events.append((e.completed_at, {"kind": "completed", "course": e.course.title}))
    for o in Order.objects.filter(user=target).order_by("-created_at")[:TIMELINE_LIMIT]:
        events.append((o.created_at, {"kind": "order", "status": o.status, "item_type": o.item_type}))
    # Sort on the datetimes themselves (ISO text without microseconds sorts wrong).
    events.sort(key=lambda ev: ev[0], reverse=True)
    out = [dict(body, at=at.isoformat()) for at, body in events[:TIMELINE_LIMIT]]
    return out


class AdminUserNotesView(APIView):
    """GET / POST /api/v1/admin/users/<id>/notes/ (append-only)."""

    permission_classes = [IsAdminUser]

    def get(self, request, user_id):
        target = _target(user_id)
        notes = UserNote.objects.filter(user=target).select_related("author")[:TIMELINE_LIMIT]
        return Response({"results": [_note_json(n) for n in notes]})

    def post(self, request, user_id):
        target = _target(user_id)
        text = request.data.get("text") if hasattr(request.data, "get") else None
        if not isinstance(text, str) or not text.strip() or len(text.strip()) > 2000:
            return Response({"error": "text must be 1 to 2000 characters", "code": "invalid_text"}, status=400)
        with transaction.atomic():
            note = UserNote.objects.create(user=target, author=request.user, text=text.strip())
            record(request.user, "note_added", "User", object_id=target.pk, object_repr=target.email or "",
                   changes={"note_id": note.id}, request=request)
        return Response(_note_json(note), status=201)


class AdminUserGrantsView(APIView):
    """GET (staff) / POST (superuser) /api/v1/admin/users/<id>/grants/."""

    def get_permissions(self):
        return [_IsSuperuser()] if self.request.method == "POST" else [IsAdminUser()]

    def get(self, request, user_id):
        target = _target(user_id)
        now = timezone.now()
        return Response({"results": [_grant_json(g, now) for g in FeatureGrant.objects.filter(user=target)]})

    def post(self, request, user_id):
        target = _target(user_id)
        if target == request.user:
            return Response({"error": "Cannot grant to your own account", "code": "self_grant"}, status=400)
        data = request.data if hasattr(request.data, "get") else {}
        key, reason, days = data.get("key"), data.get("reason"), data.get("days")
        if key not in DEFAULTS:
            return Response({"error": "unknown module", "code": "invalid_key"}, status=400)
        if not isinstance(reason, str) or not 3 <= len(reason.strip()) <= 300:
            return Response({"error": "reason must be 3 to 300 characters", "code": "invalid_reason"}, status=400)
        if isinstance(days, bool) or not isinstance(days, int) or not 1 <= days <= FeatureGrant.MAX_DAYS:
            return Response({"error": f"days must be 1 to {FeatureGrant.MAX_DAYS}", "code": "invalid_days"}, status=400)
        now = timezone.now()
        with transaction.atomic():
            # Lock the user row so two grants of the same module at once cannot both pass the check.
            get_user_model().objects.select_for_update().filter(pk=target.pk).first()
            if FeatureGrant.objects.filter(user=target, key=key).active(now).exists():
                return Response({"error": "an active grant for this module exists; revoke it first",
                                 "code": "grant_exists"}, status=409)
            grant = FeatureGrant.objects.create(user=target, key=key, reason=reason.strip(),
                                                expires_at=now + timedelta(days=days), granted_by=request.user)
            record(request.user, "grant_added", "User", object_id=target.pk, object_repr=target.email or "",
                   changes={"grant_id": grant.id, "key": key, "days": days, "reason": grant.reason}, request=request)
        return Response(_grant_json(grant, now), status=201)


class AdminUserGrantRevokeView(APIView):
    """POST /api/v1/admin/users/<id>/grants/<grant_id>/revoke/ (superuser)."""

    permission_classes = [_IsSuperuser]

    def post(self, request, user_id, grant_id):
        target = _target(user_id)
        now = timezone.now()
        with transaction.atomic():
            # Row lock: two revokes at once write one end time and one audit row.
            grant = get_object_or_404(FeatureGrant.objects.select_for_update(), pk=grant_id, user=target)
            if grant.revoked_at is None:
                grant.revoked_at, grant.revoked_by = now, request.user
                grant.save(update_fields=["revoked_at", "revoked_by"])
                record(request.user, "grant_revoked", "User", object_id=target.pk, object_repr=target.email or "",
                       changes={"grant_id": grant.id, "key": grant.key}, request=request)
        return Response(_grant_json(grant, now))


class AdminUserAccessView(APIView):
    """GET /api/v1/admin/users/<id>/access/: why this person can reach what they reach."""

    permission_classes = [IsAdminUser]

    def get(self, request, user_id):
        from .flags import build_status

        target = _target(user_id)
        now = timezone.now()
        active = list(FeatureGrant.objects.filter(user=target).active(now))
        reasons = []
        if not target.is_active:
            reasons.append({"code": "suspended"})
        if target.is_superuser:
            reasons.append({"code": "superuser"})
        if target.is_staff:
            reasons.append({"code": "staff"})
        groups = sorted(target.groups.values_list("name", flat=True))
        reasons += [{"code": "group", "name": name} for name in groups]
        reasons += [{"code": "grant", "key": g.key, "until": g.expires_at.isoformat(), "reason": g.reason} for g in active]
        granted = {g.key: g.expires_at.isoformat() for g in active}
        modules = [{"key": m["key"], "on_for_everyone": m["enabled"], "granted_until": granted.get(m["key"])}
                   for m in build_status()]
        return Response({
            "user_id": target.pk,
            "is_active": target.is_active,
            "is_staff": target.is_staff,
            "is_superuser": target.is_superuser,
            "groups": groups,
            "reasons": reasons,
            "modules": modules,
            "grants_enforced": False,
        })
