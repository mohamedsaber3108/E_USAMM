"""Staff routes for the role builder (P06-S2-T02), under /api/v1/admin/access/.

roles/                      GET list, POST create
roles/compare/?a=&b=        GET the codes only in a, only in b, and in both
roles/<id>/                 GET one role with its members, PATCH name or permissions
roles/<id>/clone/           POST copy a role under a new code
roles/<id>/assign/          POST give the role to a person (reason, optional expiry)
roles/<id>/unassign/        POST take it away
permissions/                GET the catalogue codes a role may hold

Order of answers: anonymous 401, non-staff 403, flag off 404 (staff only), no catalogue code 403,
write without a fresh second factor 403 (mfa_step_up_required). Every write is audited in the same
transaction. Nothing here deletes a role and nothing sets is_superuser or is_staff.
"""
from collections.abc import Mapping

from django.conf import settings
from django.http import Http404
from rest_framework import status
from rest_framework.permissions import SAFE_METHODS, IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.permission_catalogue import CATALOGUE, has_catalogue_permission
from api.users.staff_mfa import require_recent_mfa

from . import roles
from .masking import mask_email
from .models import Role, UserRole, active


def enabled():
    return bool(getattr(settings, "ADMIN_ACCESS_ENABLED", False))


def body(request):
    return request.data if isinstance(request.data, Mapping) else {}


class AccessBase(APIView):
    permission_classes = [IsAdminUser]
    read_code = "users.grant.view"
    write_code = "users.grant.configure"

    def check_permissions(self, request):
        super().check_permissions(request)
        if not enabled():
            raise Http404
        code = self.read_code if request.method in SAFE_METHODS else self.write_code
        if not has_catalogue_permission(request.user, code):
            self.permission_denied(request)

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if request.method not in SAFE_METHODS:
            require_recent_mfa(request, force=True)  # raises 403 mfa_step_up_required

    def handle_exception(self, exc):
        if isinstance(exc, roles.RoleRefused):
            return Response(exc.payload, status=exc.status)
        return super().handle_exception(exc)


def _member(row):
    u = row.user
    return {"user_id": u.pk, "email": mask_email(u.email), "expires_at": row.expires_at.isoformat() if row.expires_at else None,
            "reason": row.reason, "granted_at": row.granted_at.isoformat()}


class RoleListView(AccessBase):
    def get(self, request):
        return Response({"results": roles.roles_json(list(Role.objects.order_by("-is_system", "code")))})

    def post(self, request):
        role = roles.create_role(request.user, body(request), request)
        roles.notify_in_app(f"Role created: {role.code}", f"By user {request.user.pk}.")
        return Response(roles.role_json(role), status=status.HTTP_201_CREATED)


class RoleDetailView(AccessBase):
    def get(self, request, pk):
        role = Role.objects.filter(pk=pk).first()
        if role is None:
            raise Http404
        out = roles.role_json(role)
        rows = active(UserRole.objects.filter(role=role)).select_related("user").order_by("user_id")[:200]
        out["member_list"] = [_member(r) for r in rows]
        return Response(out)

    def patch(self, request, pk):
        role = roles.update_role(request.user, pk, body(request), request)
        roles.notify_in_app(f"Role changed: {role.code}", f"By user {request.user.pk}.")
        return Response(roles.role_json(role))


class RoleCloneView(AccessBase):
    def post(self, request, pk):
        source = Role.objects.filter(pk=pk).first()
        if source is None:
            raise Http404
        role = roles.clone_role(request.user, source, body(request), request)
        roles.notify_in_app(f"Role created: {role.code}", f"Cloned from {source.code} by user {request.user.pk}.")
        return Response(roles.role_json(role), status=status.HTTP_201_CREATED)


class RoleCompareView(AccessBase):
    def get(self, request):
        ids = []
        for key in ("a", "b"):
            raw = request.query_params.get(key, "")
            if not raw.isdigit():
                raise roles.RoleRefused(f"{key} must be a role id.", field=key)
            ids.append(int(raw))
        found = {r.pk: r for r in Role.objects.filter(pk__in=ids)}
        if len(found) != len(set(ids)):
            raise Http404
        return Response(roles.compare_roles(found[ids[0]], found[ids[1]]))


class RoleAssignView(AccessBase):
    write_code = "users.grant.assign"

    def post(self, request, pk):
        row = roles.assign_role(request.user, pk, body(request), request)
        roles.notify_in_app(f"Role given: {row.role.code} to user {row.user_id}", f"By user {request.user.pk}.")
        return Response(_member(row), status=status.HTTP_200_OK)


class RoleUnassignView(AccessBase):
    write_code = "users.grant.assign"

    def post(self, request, pk):
        target = roles.unassign_role(request.user, pk, body(request), request)
        roles.notify_in_app(f"Role removed: {target[0]} from user {target[1]}", f"By user {request.user.pk}.")
        return Response(status=status.HTTP_204_NO_CONTENT)


class PermissionListView(AccessBase):
    """Codes a role may hold. Marks the ones the signed-in person cannot give (they do not hold them)."""

    def get(self, request):
        held = roles.held_codes(request.user)  # once, not one query set per code
        rows = [
            {"code": p.code, "sensitivity": p.sensitivity, "description": p.description,
             "can_give": p.code in held, "risk": roles.risk_of(p.code)}
            for p in sorted(CATALOGUE.values(), key=lambda p: p.code) if roles.assignable(p.code)
        ]
        return Response({"results": rows})
