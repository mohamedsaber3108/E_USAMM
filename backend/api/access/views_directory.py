"""Masked user directory for staff (P06-S2-T06), under /api/v1/admin/access/directory/.

directory/                   GET page of people: masked email and name, status, dates
directory/<id>/              GET one person in tabs: overview, access, learning (all masked)
directory/<id>/reveal/       POST show the real email and name once: reason, fresh second factor,
                             audited, rate limited

Same order of answers as the role builder. The existing /admin/users/ list is not changed.
"""
import hashlib

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Count, Q
from django.http import Http404
from rest_framework.response import Response

from api.core.audit import record
from api.core.permission_catalogue import has_catalogue_permission
from api.courses.models import CourseEnrollment

from . import roles
from .masking import mask_email, mask_name
from .models import Grant, UserRole, active
from .views import AccessBase, body
from api.users.throttles import AdminDirectorySearchThrottle, AdminPiiRevealThrottle

PAGE_MAX = 50
MIN_SEARCH = 3


def _row(u):
    return {
        "id": u.pk, "email": mask_email(u.email), "name": mask_name(u.first_name, u.last_name),
        "is_active": u.is_active, "is_staff": u.is_staff,
        "date_joined": u.date_joined.isoformat() if u.date_joined else None,
        "last_login": u.last_login.isoformat() if u.last_login else None,
    }


def _user(pk):
    user = get_user_model().objects.filter(pk=pk).first()
    if user is None:
        raise Http404
    return user


REVEAL_CODE = "users.pii.reveal"


class DirectoryListView(AccessBase):
    read_code = "users.user.list"

    def get_throttles(self):
        # Only searches are throttled; browsing the masked list is not.
        if self.request.query_params.get("search", "").strip():
            return [AdminDirectorySearchThrottle()]
        return []

    def get(self, request):
        q = request.query_params
        try:
            page = max(1, int(q.get("page", 1)))
            size = min(PAGE_MAX, max(1, int(q.get("page_size", 20))))
        except ValueError:
            raise roles.RoleRefused("page and page_size must be numbers.")
        search = q.get("search", "").strip()
        qs = get_user_model().objects.order_by("-date_joined", "-pk")
        can_reveal = has_catalogue_permission(request.user, REVEAL_CODE)
        if search:
            if len(search) < MIN_SEARCH:
                raise roles.RoleRefused(f"search needs at least {MIN_SEARCH} characters.", field="search")
            if can_reveal:
                qs = qs.filter(Q(email__icontains=search) | Q(first_name__icontains=search) | Q(last_name__icontains=search))
            else:
                # Without the reveal code only a whole email matches, so counts cannot leak an email by prefix.
                qs = qs.filter(email__iexact=search)
        total = qs.count()
        rows = list(qs[(page - 1) * size: page * size])
        if search:
            # Never the term itself (it can be an email): its length, a short hash and the result count.
            record(request.user, "directory_search", "User", object_id="search", object_repr="directory search",
                   changes={"term_len": len(search), "term_sha256": hashlib.sha256(search.lower().encode()).hexdigest()[:12],
                            "mode": "partial" if can_reveal else "exact_email", "results": total},
                   request=request)
        return Response({"results": [_row(u) for u in rows], "count": total, "page": page, "page_size": size,
                         "total_pages": (total + size - 1) // size, "can_reveal": can_reveal})


class DirectoryDetailView(AccessBase):
    read_code = "users.user.view"

    def get(self, request, pk):
        u = _user(pk)
        role_rows = active(UserRole.objects.filter(user=u)).select_related("role").order_by("role__code")
        grant_rows = active(Grant.objects.filter(user=u)).order_by("code")
        by_status = dict(CourseEnrollment.objects.filter(user=u).values_list("status").annotate(n=Count("pk")))
        return Response({
            "overview": {**_row(u), "is_superuser": u.is_superuser},
            "access": {
                "roles": [{"code": r.role.code, "name": r.role.name, "expires_at": r.expires_at.isoformat() if r.expires_at else None,
                           "reason": r.reason} for r in role_rows],
                "grants": [{"code": g.code, "expires_at": g.expires_at.isoformat() if g.expires_at else None,
                            "reason": g.reason} for g in grant_rows],
            },
            "learning": {"enrollments": by_status, "total": sum(by_status.values())},
            "can_reveal": has_catalogue_permission(request.user, REVEAL_CODE),
        })


class DirectoryRevealView(AccessBase):
    read_code = REVEAL_CODE
    write_code = REVEAL_CODE
    throttle_classes = [AdminPiiRevealThrottle]

    def post(self, request, pk):
        u = _user(pk)
        reason = roles.clean_text(body(request), "reason", roles.MAX_REASON)
        # The audit row is written before the data is returned, in the same transaction (fail closed).
        with transaction.atomic():
            record(request.user, "user_pii_revealed", "User", object_id=u.pk, object_repr=f"user {u.pk}",
                   changes={"fields": ["email", "first_name", "last_name"]}, request=request, reason=reason)
        response = Response({"id": u.pk, "email": u.email, "first_name": u.first_name, "last_name": u.last_name})
        response["Cache-Control"] = "no-store"
        return response
