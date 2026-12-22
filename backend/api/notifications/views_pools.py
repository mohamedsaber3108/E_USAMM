"""Mailbox pools: staff API (tier ADMIN, the same staff check as the inbox).

  GET   notifications/admin/mailbox-pools/        list pools with members and open counts
  POST  notifications/admin/mailbox-pools/        {"name", "routing"?, "member_ids"?, "is_active"?}
  PATCH notifications/admin/mailbox-pools/<id>/   change name, routing, members or is_active

No delete: set is_active false. Order of checks: sign-in and staff first (anonymous 401,
learner 403), then MAILBOX_POOLS_ENABLED (exactly True, else 404). Every write is audited in
the same transaction. Members are mailbox ids; secrets are never shown.
"""
from django.conf import settings
from django.db import IntegrityError, transaction
from django.http import Http404
from rest_framework import status
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core import audit
from api.core.models import GmailAccount

from . import inbox_pool
from .models_inbox import MailboxPool

NAME_MAX = 100


def _err(code, detail, http=status.HTTP_400_BAD_REQUEST):
    return Response({"code": code, "detail": detail}, status=http)


def present(pool):
    counts = inbox_pool.open_counts(pool)
    return {
        "id": pool.pk, "name": pool.name, "routing": pool.routing, "is_active": pool.is_active,
        "members": [{"id": m.pk, "name": m.name, "email": m.email, "is_active": m.is_active,
                     "open": counts.get(m.pk, 0)} for m in pool.members.order_by("id")],
        "created_at": pool.created_at.isoformat(), "updated_at": pool.updated_at.isoformat(),
    }


def _clean(data, partial):
    """(fields, member_ids or None, error Response or None)."""
    if not isinstance(data, dict):
        return None, None, _err("bad_body", "Send a JSON object.")
    fields, members = {}, None
    if "name" in data or not partial:
        name = data.get("name")
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > NAME_MAX:
            return None, None, _err("bad_name", f"name is required, {NAME_MAX} characters or fewer.")
        fields["name"] = name.strip()
    if "routing" in data:
        if data["routing"] not in dict(MailboxPool.ROUTING_CHOICES):
            return None, None, _err("bad_routing", "routing must be round_robin or least_open.")
        fields["routing"] = data["routing"]
    if "is_active" in data:
        if not isinstance(data["is_active"], bool):
            return None, None, _err("bad_is_active", "is_active must be true or false.")
        fields["is_active"] = data["is_active"]
    if "member_ids" in data:
        ids = data["member_ids"]
        if (not isinstance(ids, list) or len(ids) > 100
                or any(not isinstance(i, int) or isinstance(i, bool) for i in ids)):
            return None, None, _err("bad_members", "member_ids must be a list of mailbox ids.")
        members = sorted(set(ids))
        if GmailAccount.objects.filter(pk__in=members).count() != len(members):
            return None, None, _err("bad_members", "A mailbox in member_ids does not exist.")
    return fields, members, None


class _Base(APIView):
    permission_classes = [IsAdminUser]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if getattr(settings, "MAILBOX_POOLS_ENABLED", False) is not True:
            raise Http404()


class MailboxPoolListView(_Base):
    def get(self, request):
        pools = MailboxPool.objects.prefetch_related("members")
        return Response({"results": [present(p) for p in pools]})

    def post(self, request):
        fields, members, bad = _clean(request.data, partial=False)
        if bad is not None:
            return bad
        try:
            with transaction.atomic():
                pool = MailboxPool.objects.create(**fields)
                if members:
                    pool.members.set(members)
                audit.record(request.user, "create", "MailboxPool", object_id=pool.pk,
                             object_repr=f"mailbox pool {pool.pk}",
                             changes={"fields": fields, "member_ids": members or []}, request=request)
        except IntegrityError:
            return _err("name_taken", "A pool with this name exists.", status.HTTP_409_CONFLICT)
        return Response(present(pool), status=status.HTTP_201_CREATED)


class MailboxPoolDetailView(_Base):
    def patch(self, request, pk):
        fields, members, bad = _clean(request.data, partial=True)
        if bad is not None:
            return bad
        try:
            with transaction.atomic():
                try:
                    pool = MailboxPool.objects.select_for_update().get(pk=pk)
                except MailboxPool.DoesNotExist:
                    raise Http404()
                for key, value in fields.items():
                    setattr(pool, key, value)
                pool.save()
                if members is not None:
                    pool.members.set(members)
                audit.record(request.user, "update", "MailboxPool", object_id=pool.pk,
                             object_repr=f"mailbox pool {pool.pk}",
                             changes={"fields": fields, "member_ids": members}, request=request)
        except IntegrityError:
            return _err("name_taken", "A pool with this name exists.", status.HTTP_409_CONFLICT)
        return Response(present(pool))
