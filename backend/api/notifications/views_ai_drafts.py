"""P20-A3-T7: staff routes for AI email template drafts (tier ADMIN).

  POST notifications/admin/templates/ai-draft/            make an inactive draft
  GET  notifications/admin/templates/ai-draft/            list drafts waiting for approval
  POST notifications/admin/templates/<id>/approve/        approve one draft

Permission first (anonymous 401/403, learner 403), then EMAIL_AI_TEMPLATE_DRAFTS_ENABLED: off
gives 404 to staff. A draft is never used until approved, and nothing here sends mail.
"""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.http import Http404
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from . import ai_drafts
from .models import EmailTemplate


class DraftThrottle(UserRateThrottle):
    """Each draft is a paid model call. Per-user limit on top of the AI budgets."""

    scope = "email_template_draft"
    fallback_rate = "20/hour"

    def get_rate(self):
        return self.THROTTLE_RATES.get(self.scope) or self.fallback_rate


def _json(t):
    return {
        "id": t.pk, "key": t.key, "version": t.version, "category": t.category,
        "subject_en": t.subject_en, "subject_ar": t.subject_ar, "body_en": t.body_en, "body_ar": t.body_ar,
        "is_active": t.is_active, "is_ai_draft": t.is_ai_draft,
        "drafted_by": t.drafted_by_id, "approved_by": t.approved_by_id,
        "approved_at": t.approved_at.isoformat() if t.approved_at else None,
        "created_at": t.created_at.isoformat(),
    }


class _Gated(APIView):
    permission_classes = [IsAdminUser]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)  # permission check first
        if not getattr(settings, "EMAIL_AI_TEMPLATE_DRAFTS_ENABLED", False):
            raise Http404


class AIDraftView(_Gated):
    def get_throttles(self):
        return [DraftThrottle()] if self.request.method == "POST" else []

    def get(self, request):
        rows = EmailTemplate.objects.filter(is_ai_draft=True, is_active=False).order_by("-created_at")[:100]
        return Response({"results": [_json(t) for t in rows]})

    def post(self, request):
        data = request.data
        try:
            tpl = ai_drafts.draft(
                request.user, data.get("key"), data.get("category") or "reminder", data.get("brief"),
                program_id=data.get("program_id"), course_id=data.get("course_id"), request=request,
            )
        except ai_drafts.DraftError as e:
            return Response(e.body, status=e.status)
        return Response(_json(tpl), status=201)


class AIDraftApproveView(_Gated):
    def post(self, request, pk):
        tpl = EmailTemplate.objects.filter(pk=pk).first()
        if tpl is None:
            raise Http404
        try:
            tpl = ai_drafts.approve(request.user, tpl, request=request)
        except ai_drafts.DraftError as e:
            return Response(e.body, status=e.status)
        except ValidationError as e:
            return Response({"code": "not_a_pending_draft", "detail": "; ".join(e.messages),
                             "detail_en": "; ".join(e.messages),
                             "detail_ar": "هذه ليست مسودة بانتظار الاعتماد."}, status=409)
        return Response(_json(tpl))
