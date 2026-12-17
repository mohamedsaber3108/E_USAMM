"""C5a: staff API for the inbox (tier ADMIN, the same staff check as AdminInbox).

  GET   notifications/admin/inbox/messages/   list stored messages (stripped text), newest first
  POST  notifications/admin/inbox/sync/       read one mailbox now, store new mail, return counts

Order of checks: sign-in and staff first (anonymous 401, learner 403), then INBOX_FETCH_ENABLED
(exactly True, otherwise 404 for staff). Messages hold learner mail: nothing is logged here.
"""
from django.conf import settings
from django.http import Http404
from rest_framework import status
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core import audit
from api.core.models import GmailAccount

from .inbox_fetch import InboxReadError, sync_mailbox
from .models_inbox import InboxMessage

PAGE = 50
MAX_SYNC = 50


class _Base(APIView):
    permission_classes = [IsAdminUser]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if getattr(settings, "INBOX_FETCH_ENABLED", False) is not True:
            raise Http404()


def present(m):
    return {
        "id": m.pk, "thread_id": m.thread_id, "mailbox_id": m.mailbox_id,
        "sender_email": m.sender_email, "subject": m.subject, "body_text": m.body_text,
        "received_at": m.received_at.isoformat(), "status": m.status,
        "user_id": m.user_id, "link_state": m.link_state,
        "created_at": m.created_at.isoformat(),
    }


def _error(code, en, ar, http=status.HTTP_400_BAD_REQUEST, **extra):
    return Response({"code": code, "detail": en, "detail_ar": ar, **extra}, status=http)


class InboxMessageListView(_Base):
    def get(self, request):
        qs = InboxMessage.objects.all()
        params = request.query_params
        if params.get("status") in dict(InboxMessage.STATUS_CHOICES):
            qs = qs.filter(status=params["status"])
        for name, column in (("mailbox", "mailbox_id"), ("thread", "thread_id"), ("user", "user_id")):
            if params.get(name):
                try:
                    qs = qs.filter(**{column: int(params[name])})
                except ValueError:
                    return _error("bad_filter", f"{name} must be a number.", f"قيمة {name} يجب أن تكون رقماً.")
        try:
            offset = max(int(params.get("offset", 0)), 0)
        except ValueError:
            return _error("bad_offset", "offset must be a number.", "قيمة offset يجب أن تكون رقماً.")
        total = qs.count()
        return Response({"count": total, "offset": offset,
                         "results": [present(m) for m in qs[offset:offset + PAGE]]})


class InboxSyncView(_Base):
    def post(self, request):
        data = request.data if hasattr(request.data, "get") else {}
        try:
            mailbox = GmailAccount.objects.get(pk=int(data.get("mailbox_id")), is_active=True)
        except (TypeError, ValueError, GmailAccount.DoesNotExist):
            return _error("unknown_mailbox", "Unknown mailbox.", "صندوق البريد غير معروف.")
        try:
            limit = min(max(int(data.get("limit", 20)), 1), MAX_SYNC)
        except (TypeError, ValueError):
            return _error("bad_limit", "limit must be a number.", "قيمة limit يجب أن تكون رقماً.")
        try:
            counts = sync_mailbox(mailbox, limit)
        except InboxReadError as exc:
            return _error("mailbox_read_failed", "Could not read the mailbox.", "تعذّرت قراءة صندوق البريد.",
                          status.HTTP_502_BAD_GATEWAY, reason=str(exc)[:80])
        audit.record(
            request.user, "update", "GmailAccount", object_id=mailbox.pk,
            object_repr=f"mailbox {mailbox.pk} inbox sync", changes={"op": "inbox_sync", **counts},
            request=request, reason="inbox sync",
        )
        return Response(counts)
