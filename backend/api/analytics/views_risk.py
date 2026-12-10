"""P20-A1 T10: staff at-risk score API, mounted at /api/v1/admin/learner-risk/ (tier ADMIN).

Permission first (anonymous 401/403, learner 403), then the flag: OPS_AT_RISK_ENABLED off gives
404 to staff. Reading is for staff. Changing the settings is for super admins only and is audited.
"""

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.http import Http404
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from services import at_risk


class _Gated(APIView):
    permission_classes = [IsAdminUser]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)  # permission check first
        if not at_risk.enabled():
            raise Http404


class AtRiskSettingsView(_Gated):
    def get(self, request):
        return Response({"config": at_risk.load_config(), "defaults": at_risk.DEFAULTS})

    def put(self, request):
        if not request.user.is_superuser:
            raise PermissionDenied(
                {"detail": "Only a super admin can change the at-risk settings.",
                 "detail_en": "Only a super admin can change the at-risk settings.",
                 "detail_ar": "تغيير إعدادات التعرض للتعثر للمشرف الأعلى فقط."}
            )
        reason = str(request.data.get("reason") or "").strip()
        if not reason:
            return Response(
                {"code": "reason_required", "detail": "A reason is required.",
                 "detail_en": "A reason is required.", "detail_ar": "السبب مطلوب."}, status=400)
        try:
            clean = at_risk.save_config(request.data.get("config"), request.user, request, reason=reason[:300])
        except ValidationError as e:
            return Response({"code": "invalid_config", "detail": "; ".join(e.messages)}, status=400)
        return Response({"config": clean})


class AtRiskLearnerView(_Gated):
    def get(self, request, user_id):
        user = get_user_model().objects.filter(pk=user_id, is_active=True).first()
        if user is None:
            raise Http404
        return Response(at_risk.score(user))
