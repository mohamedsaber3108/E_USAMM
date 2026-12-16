"""P20 A3-T6 (C4c): staff API for manual campaigns (tier ADMIN).

  GET/POST  notifications/admin/campaigns/                  list, create a draft
  GET/PATCH notifications/admin/campaigns/<id>/             read, edit (draft only)
  GET       notifications/admin/campaigns/<id>/preview/     recipient count only
  POST      notifications/admin/campaigns/<id>/test-send/   one mail, to the caller only
  POST      notifications/admin/campaigns/<id>/submit/      draft -> pending_approval
  POST      notifications/admin/campaigns/<id>/approve/     a DIFFERENT staff user approves
  POST      notifications/admin/campaigns/<id>/send/        now, or at send_at (scheduled)
  POST      notifications/admin/campaigns/<id>/send-next-batch/  next 500, completes when all done (no cron)
  POST      notifications/admin/campaigns/<id>/cancel/      stop, cancel unsent mail
  GET       notifications/admin/campaigns/<id>/report/      counts only

Order of checks: permission code first (anonymous 401/403, staff without the code 403),
then EMAIL_CAMPAIGNS_ENABLED (exactly True, otherwise 404 for staff). Every write is audited
in the same transaction as the change. Sending still goes through campaign_engine and
outbox.release, so the mail settings decide whether anything leaves.

Permission codes (role-only, in api.core.permission_catalogue): ops.campaigns.manage,
ops.campaigns.approve, ops.campaigns.send. A superuser or an access Grant/Role passes.
"""

import zoneinfo
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count, Exists, OuterRef
from django.db.models.functions import Lower
from django.http import Http404
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework.exceptions import ParseError
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework.settings import api_settings
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from api.core.audit import record
from api.core.permission_catalogue import CATALOGUE, has_catalogue_permission
from api.ops import services as approvals

from . import campaign_engine, mail_templates, outbox
from .models import EmailSuppression, OutboxEmail
from .models_campaign import Campaign, CampaignRecipient, CampaignSchedule, InvalidCampaignTransition

MANAGE = "ops.campaigns.manage"
APPROVE = "ops.campaigns.approve"
SEND = "ops.campaigns.send"
EDITABLE = ("name", "segment_id", "template_key", "category", "mailbox_id", "send_mode")
MODES = [m for m, _ in Campaign.MODE_CHOICES]


def _allowed(user, code):
    if code in CATALOGUE:
        return has_catalogue_permission(user, code)
    if not (user and user.is_authenticated and user.is_active and user.is_staff):
        return False
    if user.is_superuser:
        return True
    from api.core.permission_catalogue import _has_access_grant

    return _has_access_grant(user, code)


class CodePermission(BasePermission):
    def has_permission(self, request, view):
        return _allowed(request.user, view.code)


def _err(code, en, ar, status):
    return Response({"code": code, "detail": en, "detail_en": en, "detail_ar": ar}, status=status)


def _json(c):
    sched = getattr(c, "schedule", None)
    return {
        "id": c.pk, "name": c.name, "segment": c.segment_id, "template_key": c.template_key,
        "category": c.category, "mailbox": c.mailbox_id, "send_mode": c.send_mode, "status": c.status,
        "created_by": c.created_by_id, "approved_by": c.approved_by_id,
        "approved_at": c.approved_at.isoformat() if c.approved_at else None,
        "started_at": c.started_at.isoformat() if c.started_at else None,
        "send_at": sched.send_at.isoformat() if sched and sched.send_at else None,
        "timezone": sched.timezone if sched else "Africa/Cairo",
        "quiet_hours_enabled": sched.quiet_hours_enabled if sched else True,
        "created_at": c.created_at.isoformat(),
    }


class TestSendThrottle(UserRateThrottle):
    scope = "campaign_test_send"
    fallback_rate = "20/hour"

    def get_rate(self):
        return self.THROTTLE_RATES.get(self.scope) or self.fallback_rate


class SendThrottle(UserRateThrottle):
    """Send and send-next-batch share this limit per staff user."""

    scope = "campaign_send"
    fallback_rate = "60/hour"

    def get_rate(self):
        return self.THROTTLE_RATES.get(self.scope) or self.fallback_rate


class _Base(APIView):
    permission_classes = [CodePermission]
    code = MANAGE

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)  # permission check first
        if not campaign_engine.enabled():  # one flag test for engine and views: exactly True
            raise Http404
        if request.method in ("POST", "PATCH", "PUT") and not isinstance(request.data, dict):
            raise ParseError("The body must be a JSON object.")

    @staticmethod
    def campaign(pk):
        c = Campaign.objects.select_related("schedule", "segment").filter(pk=pk).first()
        if c is None:
            raise Http404
        return c


def _parse_schedule(data):
    """Return (fields dict, error Response or None). Only keys present in data are read."""
    out = {}
    if "send_at" in data:
        raw = data.get("send_at")
        if raw in (None, ""):
            out["send_at"] = None
        else:
            dt = parse_datetime(str(raw))
            if dt is None or timezone.is_naive(dt):
                return None, _err("bad_send_at", "send_at must be an ISO time with a zone.",
                                  "يجب أن يكون وقت الإرسال بصيغة ISO مع المنطقة الزمنية.", 400)
            out["send_at"] = dt
    if "timezone" in data:
        try:
            zoneinfo.ZoneInfo(str(data["timezone"]))
        except (zoneinfo.ZoneInfoNotFoundError, ValueError):
            return None, _err("bad_timezone", "Unknown time zone.", "منطقة زمنية غير معروفة.", 400)
        out["timezone"] = str(data["timezone"])
    if "quiet_hours_enabled" in data:
        if not isinstance(data["quiet_hours_enabled"], bool):
            return None, _err("bad_quiet_hours", "quiet_hours_enabled must be true or false.",
                              "يجب أن تكون القيمة صحيحة أو خاطئة.", 400)
        out["quiet_hours_enabled"] = data["quiet_hours_enabled"]
    return out, None


def _check_refs(data):
    from api.analytics.models import Segment
    from api.core.models import GmailAccount

    if data.get("segment_id") not in (None, "") and not Segment.objects.filter(pk=data["segment_id"]).exists():
        return _err("unknown_segment", "Unknown segment.", "الشريحة غير موجودة.", 400)
    if data.get("mailbox_id") not in (None, "") and not GmailAccount.objects.filter(pk=data["mailbox_id"]).exists():
        return _err("unknown_mailbox", "Unknown mailbox.", "صندوق البريد غير موجود.", 400)
    if "template_key" in data and mail_templates.latest(str(data["template_key"])) is None:
        return _err("unknown_template", "No active template with this key.", "لا يوجد قالب فعّال بهذا المفتاح.", 400)
    if "send_mode" in data and data["send_mode"] not in MODES:
        return _err("bad_send_mode", "Unknown send mode.", "وضع الإرسال غير معروف.", 400)
    return None


def _apply(c, data, user, sched_fields):
    for f in EDITABLE:
        if f in data:
            v = data[f]
            setattr(c, f, None if (f.endswith("_id") and v in ("", None)) else v)
    c.full_clean(exclude=["segment", "mailbox", "approval", "created_by", "approved_by"])
    c.save()
    if sched_fields:
        sched, _ = CampaignSchedule.objects.get_or_create(campaign=c, defaults={"created_by": user})
        for k, v in sched_fields.items():
            setattr(sched, k, v)
        sched.save()
    c.refresh_from_db()


class CampaignListView(_Base):
    def get(self, request):
        rows = Campaign.objects.select_related("schedule").order_by("-created_at")[:100]
        return Response({"results": [_json(c) for c in rows]})

    def post(self, request):
        data = request.data
        bad = _check_refs(data)
        sched, bad2 = _parse_schedule(data)
        if bad or bad2:
            return bad or bad2
        if not str(data.get("name") or "").strip() or not data.get("template_key"):
            return _err("missing_fields", "name and template_key are required.",
                        "الاسم ومفتاح القالب مطلوبان.", 400)
        try:
            with transaction.atomic():
                c = Campaign(created_by=request.user, status="draft")
                _apply(c, {"send_mode": "draft", **{k: v for k, v in data.items() if k in EDITABLE}}, request.user, sched)
                record(request.user, "campaign_created", "Campaign", object_id=c.pk, object_repr=c.name,
                       changes={"template_key": c.template_key, "send_mode": c.send_mode}, request=request)
        except ValidationError as e:
            return _err("invalid", "; ".join(e.messages), "بيانات غير صالحة.", 400)
        return Response(_json(c), status=201)


class CampaignDetailView(_Base):
    def get(self, request, pk):
        return Response(_json(self.campaign(pk)))

    def patch(self, request, pk):
        c = self.campaign(pk)
        if c.status != "draft":
            return _err("not_draft", "Only a draft can be edited.", "لا يمكن تعديل إلا المسودة.", 409)
        data = request.data
        bad = _check_refs(data)
        sched, bad2 = _parse_schedule(data)
        if bad or bad2:
            return bad or bad2
        try:
            with transaction.atomic():
                _apply(c, {k: v for k, v in data.items() if k in EDITABLE}, request.user, sched)
                record(request.user, "campaign_edited", "Campaign", object_id=c.pk, object_repr=c.name,
                       changes={"fields": sorted(list(k for k in data if k in EDITABLE) + list(sched))}, request=request)
        except ValidationError as e:
            return _err("invalid", "; ".join(e.messages), "بيانات غير صالحة.", 400)
        return Response(_json(c))


class CampaignPreviewView(_Base):
    def get(self, request, pk):
        c = self.campaign(pk)
        # Aggregate only: a count, never names or addresses.
        count = campaign_engine._candidates(c, timezone.now()).count()
        return Response({"recipients": count})


class CampaignTestSendView(_Base):
    """One mail to the signed-in staff user. There is no address parameter."""

    throttle_classes = [*api_settings.DEFAULT_THROTTLE_CLASSES, TestSendThrottle]

    def post(self, request, pk):
        c = self.campaign(pk)
        if c.status in ("completed", "cancelled", "failed"):
            return _err("closed", "This campaign is closed.", "هذه الحملة مغلقة.", 409)
        tpl = mail_templates.latest(c.template_key)
        if tpl is None:
            return _err("unknown_template", "No active template with this key.", "لا يوجد قالب فعّال بهذا المفتاح.", 400)
        user = request.user
        base = str(getattr(settings, "EMAIL_UNSUBSCRIBE_BASE_URL", "")).rstrip("/")
        lang = getattr(getattr(user, "profile", None), "language", "en")
        subject, html, text = mail_templates.render(tpl, lang, {
            "first_name": user.first_name or "", "app_url": base, "next_card_url": f"{base}/dashboard",
            "streak_days": 0,
        })
        key = f"camptest:{c.pk}:{user.pk}:{timezone.now().timestamp():.0f}"
        row = outbox.enqueue(user, campaign_engine.mail_category(c), f"[TEST] {subject}"[:200], html, text,
                             mode="auto", idempotency_key=key)
        status = outbox.release(row.pk) if row is not None else "off"
        record(user, "campaign_test_sent", "Campaign", object_id=c.pk, object_repr=c.name,
               changes={"to": "requester", "result": status}, request=request)
        return Response({"status": status, "to": "requester"})


class CampaignSubmitView(_Base):
    def post(self, request, pk):
        with transaction.atomic():
            c = Campaign.objects.select_for_update().filter(pk=pk).first()
            if c is None:
                raise Http404
            if c.segment_id is None or mail_templates.latest(c.template_key) is None:
                return _err("incomplete", "A segment and an active template are required.",
                            "الشريحة والقالب الفعّال مطلوبان.", 409)
            try:
                c.transition_to("pending_approval")
            except InvalidCampaignTransition:
                return _err("bad_state", f"Cannot submit from {c.status}.", "لا يمكن الإرسال للاعتماد في هذه الحالة.", 409)
            c.save(update_fields=["status", "updated_at"])
            record(request.user, "campaign_submitted", "Campaign", object_id=c.pk, object_repr=c.name, request=request)
        return Response(_json(self.campaign(pk)))


class CampaignApproveView(_Base):
    code = APPROVE

    def post(self, request, pk):
        with transaction.atomic():
            c = Campaign.objects.select_for_update().filter(pk=pk).first()
            if c is None:
                raise Http404
            # A null creator (user deleted) must not skip the check: nobody can prove who made it.
            if c.created_by_id is None or c.created_by_id == request.user.pk:
                return _err("self_approval", "You cannot approve your own campaign.",
                            "لا يمكنك اعتماد حملتك بنفسك.", 403)
            if c.status != "pending_approval":  # the model also allows draft -> approved; the API does not
                return _err("bad_state", f"Cannot approve from {c.status}.", "لا يمكن الاعتماد في هذه الحالة.", 409)
            c.transition_to("approved")
            c.approved_by = request.user
            c.approved_at = timezone.now()
            c.save(update_fields=["status", "approved_by", "approved_at", "updated_at"])
            record(request.user, "campaign_approved", "Campaign", object_id=c.pk, object_repr=c.name,
                   changes={"created_by": c.created_by_id}, request=request)
        return Response(_json(self.campaign(pk)))


def _approved_request(c, payload, summary):
    req = approvals.request("other", payload, c.created_by, summary, ttl=timedelta(days=7))
    req.status, req.decided_by, req.decided_at = "approved", c.approved_by, timezone.now()
    req.decision_note = "campaign approval"
    req.save(update_fields=["status", "decided_by", "decided_at", "decision_note"])
    return req


def _gate_rows(c):
    """Approve the rows still waiting, by the campaign approver (never the creator).

    approve_each: one approved request per recipient row.
    approve_batch: one approved request for the rows of this call.
    Returns the number of rows approved.
    """
    if c.approved_by_id is None or c.created_by_id is None or c.approved_by_id == c.created_by_id:
        return 0
    rows = list(OutboxEmail.objects.filter(
        idempotency_key__startswith=f"camp:{c.pk}:", status="pending_approval", approval__isnull=True
    ).order_by("pk"))
    if not rows:
        return 0
    if c.send_mode == "approve_each":
        for r in rows:
            req = _approved_request(c, {"campaign_id": c.pk, "mode": c.send_mode, "outbox_ids": [r.pk]},
                                    f"Campaign #{c.pk}: 1 email, mode approve_each")
            OutboxEmail.objects.filter(pk=r.pk).update(approval=req)
    else:
        req = _approved_request(c, {"campaign_id": c.pk, "mode": c.send_mode, "emails": len(rows)},
                                f"Campaign #{c.pk}: {len(rows)} email(s), mode {c.send_mode}")
        OutboxEmail.objects.filter(pk__in=[r.pk for r in rows]).update(approval=req)
    return len(rows)


def _run_batch(c, now, scheduled):
    """Store the next batch, approve it, release what the limits allow, close if all is done."""
    enq = campaign_engine.enqueue_campaign(c, now)
    with transaction.atomic():
        gated = _gate_rows(c)
    result = {"stored": enq["stored"], "skipped": enq["skipped"], "approved_rows": gated,
              "more": enq["more"]}
    if not scheduled:
        result["dispatch"] = campaign_engine.dispatch(c, now)
    c.refresh_from_db()
    if not scheduled:
        campaign_engine.finish_if_done(c)  # covers the case where dispatch waited (quiet hours)
        c.refresh_from_db()
    result["status"] = c.status
    result["completed"] = c.status == "completed"
    return result


class CampaignSendNextBatchView(_Base):
    """Explicit step for a segment larger than one batch. No cron does this."""

    code = SEND
    throttle_classes = [*api_settings.DEFAULT_THROTTLE_CLASSES, SendThrottle]

    def post(self, request, pk):
        now = timezone.now()
        with transaction.atomic():
            c = Campaign.objects.select_for_update(of=("self",)).select_related("schedule").filter(pk=pk).first()
            if c is None:
                raise Http404
            sched = getattr(c, "schedule", None)
            if c.status == "scheduled":
                if sched is not None and sched.send_at and sched.send_at > now:
                    return _err("not_yet", "The send time has not come yet.", "لم يحن وقت الإرسال بعد.", 409)
                c.transition_to("sending")
                c.save(update_fields=["status", "updated_at"])
            if c.status != "sending":
                return _err("bad_state", f"Cannot send a batch from {c.status}.",
                            "لا يمكن إرسال دفعة في هذه الحالة.", 409)
            if c.approved_by_id is None or c.created_by_id is None or c.approved_by_id == c.created_by_id:
                return _err("not_approved", "A different staff user must approve this campaign first.",
                            "يجب أن يعتمد الحملة مستخدم آخر من الفريق أولاً.", 409)
            record(request.user, "campaign_next_batch", "Campaign", object_id=c.pk, object_repr=c.name,
                   request=request)
        c = self.campaign(pk)
        return Response(_run_batch(c, now, scheduled=False))


class CampaignSendView(_Base):
    code = SEND
    throttle_classes = [*api_settings.DEFAULT_THROTTLE_CLASSES, SendThrottle]

    def post(self, request, pk):
        data = request.data
        sched_fields, bad = _parse_schedule(data)
        if bad:
            return bad
        with transaction.atomic():
            c = Campaign.objects.select_for_update(of=("self",)).select_related("schedule").filter(pk=pk).first()
            if c is None:
                raise Http404
            if (c.status != "approved" or c.approved_by_id is None or c.created_by_id is None
                    or c.approved_by_id == c.created_by_id):
                return _err("not_approved", "A different staff user must approve this campaign first.",
                            "يجب أن يعتمد الحملة مستخدم آخر من الفريق أولاً.", 409)
            if c.send_mode == "draft":
                return _err("draft_mode", "Draft mode never sends. Change the send mode first.",
                            "وضع المسودة لا يرسل أبداً. غيّر وضع الإرسال أولاً.", 409)
            sched, _ = CampaignSchedule.objects.get_or_create(campaign=c, defaults={"created_by": request.user})
            for k, v in sched_fields.items():
                setattr(sched, k, v)
            sched.save()
            now = timezone.now()
            scheduled = sched.send_at is not None and sched.send_at > now
            c.transition_to("scheduled" if scheduled else "sending")
            c.started_at = now
            c.save(update_fields=["status", "started_at", "updated_at"])
            record(request.user, "campaign_send_started", "Campaign", object_id=c.pk, object_repr=c.name,
                   changes={"mode": c.send_mode, "scheduled": scheduled,
                            "send_at": sched.send_at.isoformat() if sched.send_at else None}, request=request)
        return Response(_run_batch(self.campaign(pk), now, scheduled))


class CampaignCancelView(_Base):
    def post(self, request, pk):
        with transaction.atomic():
            c = Campaign.objects.select_for_update().filter(pk=pk).first()
            if c is None:
                raise Http404
            try:
                c.transition_to("cancelled")
            except InvalidCampaignTransition:
                return _err("bad_state", f"Cannot cancel from {c.status}.", "لا يمكن الإلغاء في هذه الحالة.", 409)
            c.finished_at = timezone.now()
            c.save(update_fields=["status", "finished_at", "updated_at"])
            rows = OutboxEmail.objects.filter(
                idempotency_key__startswith=f"camp:{c.pk}:", status__in=("draft", "pending_approval", "queued")
            )
            stopped = rows.update(status="cancelled", error_message="campaign cancelled", updated_at=timezone.now())
            CampaignRecipient.objects.filter(campaign=c, status="queued", outbox__status="cancelled").update(
                status="skipped", error_message="cancelled", updated_at=timezone.now())
            record(request.user, "campaign_cancelled", "Campaign", object_id=c.pk, object_repr=c.name,
                   changes={"unsent_cancelled": stopped}, request=request)
        return Response({"status": "cancelled", "unsent_cancelled": stopped})


class CampaignReportView(_Base):
    """Counts only. bounced = recipients whose address is on the hard-bounce list."""

    def get(self, request, pk):
        c = self.campaign(pk)
        counts = dict(CampaignRecipient.objects.filter(campaign=c).values_list("status").annotate(n=Count("id")))
        bounced = CampaignRecipient.objects.filter(campaign=c).filter(
            Exists(EmailSuppression.objects.filter(email=Lower(OuterRef("user__email")), reason="hard_bounce"))
        ).count()
        return Response({
            "campaign": c.pk, "status": c.status, "total": sum(counts.values()),
            "sent": counts.get("sent", 0), "failed": counts.get("failed", 0), "bounced": bounced,
            "unsubscribed": counts.get("unsubscribed", 0), "queued": counts.get("queued", 0),
            "pending": counts.get("pending", 0), "suppressed": counts.get("suppressed", 0),
            "skipped": counts.get("skipped", 0),
            # held by the mail block, still queued (not skipped); they go again on the next batch
            "blocked": CampaignRecipient.objects.filter(
                campaign=c, status="queued", error_message="blocked").count(),
        })
