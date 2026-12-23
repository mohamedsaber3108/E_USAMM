"""C5a: staff API for the inbox (tier ADMIN, the same staff check as AdminInbox).

  GET   notifications/admin/inbox/messages/   list stored messages (stripped text), newest first
  POST  notifications/admin/inbox/sync/       read one mailbox now, store new mail, return counts

Order of checks: sign-in and staff first (anonymous 401, learner 403), then INBOX_FETCH_ENABLED
(exactly True, otherwise 404 for staff). Messages hold learner mail: nothing is logged here.
"""
from django.conf import settings
from django.db import transaction
from django.db.models import Case, IntegerField, Value, When
from django.http import Http404
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework import status
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core import audit
from api.core.models import GmailAccount

from . import inbox_draft
from . import inbox_review as review
from .inbox_fetch import InboxReadError, sync_mailbox
from .models_inbox import InboxMessage

PAGE = 50
MAX_PAGE = 100
MAX_SYNC = 50


class _Base(APIView):
    permission_classes = [IsAdminUser]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if getattr(settings, "INBOX_FETCH_ENABLED", False) is not True:
            raise Http404()


def present(m, user=None):
    """The sender address is masked unless the caller is a superuser."""
    due = review.effective_sla(m)
    full = bool(user is not None and getattr(user, "is_superuser", False))
    sources = [s for s in (m.draft_sources or []) if isinstance(s, dict) and s.get("type") in ("course", "kb")]
    return {
        "id": m.pk, "thread_id": m.thread_id, "mailbox_id": m.mailbox_id,
        "sender_email": m.sender_email if full else review.mask_email(m.sender_email), "subject": m.subject, "body_text": m.body_text,
        "received_at": m.received_at.isoformat(), "status": m.status,
        "user_id": m.user_id, "link_state": m.link_state,
        "created_at": m.created_at.isoformat(),
        # C6
        "category": m.category, "urgent": review.is_urgent(m), "human_only": review.is_human_only(m),
        "review_state": m.review_state, "draft_text": m.draft_text, "draft_confidence": m.draft_confidence,
        "draft_sources": [{"type": s.get("type"), "id": s.get("id"), "title": s.get("title")} for s in sources],
        "edited": inbox_draft.is_edited(m),
        "assigned_to": m.assigned_to_id, "assigned_to_email": m.assigned_to.email if m.assigned_to_id else None,
        "approved_by": m.approved_by_id, "approved_at": m.approved_at.isoformat() if m.approved_at else None,
        "rejected_by": m.rejected_by_id, "rejected_at": m.rejected_at.isoformat() if m.rejected_at else None,
        "reject_reason": m.reject_reason,
        "sla_due_at": due.isoformat(), "sla_breached": due < timezone.now() and m.review_state not in ("approved", "sent", "rejected"),
    }


def _error(code, en, ar, http=status.HTTP_400_BAD_REQUEST, **extra):
    return Response({"code": code, "detail": en, "detail_ar": ar, **extra}, status=http)


class InboxMessageListView(_Base):
    def get(self, request):
        # Read only: no row is written here (classifying is the POST classify action).
        qs = InboxMessage.objects.select_related("assigned_to")
        params = request.query_params
        if params.get("status") in dict(InboxMessage.STATUS_CHOICES):
            qs = qs.filter(status=params["status"])
        if params.get("review_state") in dict(InboxMessage.REVIEW_CHOICES):
            qs = qs.filter(review_state=params["review_state"])
        if params.get("assigned") == "me":
            qs = qs.filter(assigned_to=request.user)
        elif params.get("assigned") == "none":
            qs = qs.filter(assigned_to__isnull=True)
        elif params.get("assigned"):
            try:
                qs = qs.filter(assigned_to_id=int(params["assigned"]))
            except ValueError:
                return _error("bad_filter", "assigned must be me, none or a staff id.", "قيمة assigned يجب أن تكون me أو none أو رقم موظف.")
        for name, lookup in (("received_from", "received_at__date__gte"), ("received_to", "received_at__date__lte")):
            if params.get(name):
                day = parse_date(params[name])
                if day is None:
                    return _error("bad_date", f"{name} must be a date like 2026-12-31.", f"قيمة {name} يجب أن تكون تاريخاً مثل 2026-12-31.")
                qs = qs.filter(**{lookup: day})
        if params.get("urgent") in ("1", "true"):
            qs = qs.filter(category__in=review.URGENT)
        # Urgent mail (crisis, deletion, legal) is pinned on top, then newest first.
        qs = qs.annotate(_pin=Case(When(category__in=review.URGENT, then=Value(0)), default=Value(1),
                                   output_field=IntegerField())).order_by("_pin", "-received_at", "-id")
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
        try:
            limit = min(max(int(params.get("limit", PAGE)), 1), MAX_PAGE)
        except ValueError:
            return _error("bad_limit", "limit must be a number.", "قيمة limit يجب أن تكون رقماً.")
        total = qs.count()
        return Response({"count": total, "offset": offset, "limit": limit, "ai_draft_enabled": review.ai_enabled(),
                         "results": [present(m, request.user) for m in qs[offset:offset + limit]]})


class _Item(_Base):
    """One message. Every change runs under a row lock and writes an audit row in the same transaction."""

    def _error_response(self, exc):
        return _error(exc.code, exc.en, exc.ar, exc.http)

    def _run(self, request, pk, action):
        try:
            with transaction.atomic():
                try:
                    m = InboxMessage.objects.select_for_update(of=("self",)).select_related("assigned_to").get(pk=pk)
                except InboxMessage.DoesNotExist:
                    raise Http404()
                changes = action(m)
                audit.record(
                    request.user, "update", "InboxMessage", object_id=m.pk,
                    object_repr=f"inbox message {m.pk}", changes=changes, request=request,
                    reason=changes.get("op", "inbox review"),
                )
        except review.ReviewError as exc:
            return self._error_response(exc)
        m = InboxMessage.objects.select_related("assigned_to").get(pk=pk)
        return Response({**present(m, request.user), "outbox_id": changes.get("outbox_id"), "outbox_mode": changes.get("outbox_mode"),
                         "draft_status": changes.get("status")})


class InboxMessageDetailView(_Item):
    def get(self, request, pk):
        try:
            m = InboxMessage.objects.select_related("assigned_to").get(pk=pk)
        except InboxMessage.DoesNotExist:
            raise Http404()
        return Response(present(m, request.user))


class InboxDraftView(_Item):
    def post(self, request, pk):
        data = request.data if hasattr(request.data, "get") else {}
        force = data.get("force") is True

        def act(m):
            changes, _ = review.draft(m, force=force)
            return changes
        return self._run(request, pk, act)


class InboxEditView(_Item):
    def post(self, request, pk):
        data = request.data if hasattr(request.data, "get") else {}
        return self._run(request, pk, lambda m: review.edit(m, data.get("draft_text"), request.user))


class InboxApproveView(_Item):
    def post(self, request, pk):
        return self._run(request, pk, lambda m: review.approve(m, request.user, request))


class InboxHandledView(_Item):
    def post(self, request, pk):
        return self._run(request, pk, review.mark_handled)


class InboxClassifyView(_Base):
    """Explicit action: give unclassified mail a category so urgent mail can be pinned. The list GET never does this."""

    def post(self, request):
        return Response({"classified": review.classify_pending()})


class InboxRejectView(_Item):
    def post(self, request, pk):
        data = request.data if hasattr(request.data, "get") else {}
        return self._run(request, pk, lambda m: review.reject(m, data.get("reason"), request.user))


class InboxAssignView(_Item):
    def post(self, request, pk):
        from django.contrib.auth import get_user_model

        data = request.data if hasattr(request.data, "get") else {}
        raw = data.get("user_id")
        assignee = None
        if raw not in (None, ""):
            try:
                assignee = get_user_model().objects.get(pk=int(raw), is_staff=True, is_active=True)
            except (TypeError, ValueError, get_user_model().DoesNotExist):
                return _error("unknown_staff", "Unknown staff member.", "موظف غير معروف.")
        return self._run(request, pk, lambda m: review.assign(m, assignee))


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
