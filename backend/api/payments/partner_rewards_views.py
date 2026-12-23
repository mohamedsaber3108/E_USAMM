"""
Partner Rewards API. Every route answers 404 while PARTNER_REWARDS_ENABLED is off
(sign-in and permission are checked first). A learner only ever sees own rewards.
"""
from django.conf import settings
from django.utils.dateparse import parse_date
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from api.core.decorators import client_ip

from . import partner_rewards as pr
from .partner_rewards_models import PartnerReward
from .permissions import CanViewPayments


class PartnerRewardClaimThrottle(SimpleRateThrottle):
    scope = "partner_reward_claim"

    def get_rate(self):
        return getattr(settings, "PARTNER_REWARD_CLAIM_THROTTLE_RATE", "10/hour")

    def get_cache_key(self, request, view):
        user = getattr(request, "user", None)
        if user is None or not user.is_authenticated:
            return None
        return self.cache_format % {"scope": self.scope, "ident": f"u{user.pk}"}


def _off():
    return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)


def _learner_row(r):
    return {
        "id": r.pk,
        "partner": r.partner,
        "status": pr.display_status(r),
        "qualifier_type": r.qualifier_type,
        "qualifier_id": r.qualifier_id,
        "milestone_met": pr.milestone_met(r) if r.status == "pending" else r.status == "claimed",
        "expires_at": r.expires_at,
        "claimed_at": r.claimed_at,
        "voucher_code": r.voucher_code if r.status == "claimed" else "",
    }


class MyRewardsView(APIView):
    """GET own rewards (the code shows only on a claimed reward)."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not pr.enabled():
            return _off()
        rows = PartnerReward.objects.filter(user=request.user)[:100]
        return Response({"results": [_learner_row(r) for r in rows]})


class ClaimRewardView(APIView):
    """POST claim one own reward."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [PartnerRewardClaimThrottle]

    def post(self, request, pk):
        if not pr.enabled():
            return _off()
        try:
            reward = pr.claim(request.user, pk, ip=client_ip(request))
        except pr.ClaimRefused as exc:
            return Response({"detail": exc.code, "code": exc.code}, status=exc.http_status)
        return Response(_learner_row(reward))


class AdminClaimsView(APIView):
    """GET claims for staff. Filters: reward (id), user (id or email part), date_from, date_to (YYYY-MM-DD)."""

    permission_classes = [CanViewPayments]

    def get(self, request):
        if not pr.enabled():
            return _off()
        q = request.query_params
        qs = PartnerReward.objects.filter(status="claimed").select_related("user")
        reward = q.get("reward")
        if reward:
            if not reward.isdigit() or len(reward) > 9:
                return Response({"detail": "reward must be a whole number."}, status=400)
            qs = qs.filter(pk=int(reward))
        user = (q.get("user") or "").strip()
        if user:
            qs = qs.filter(user_id=int(user)) if user.isdigit() and len(user) <= 9 else qs.filter(user__email__icontains=user[:100])
        for key, lookup in (("date_from", "claimed_at__date__gte"), ("date_to", "claimed_at__date__lte")):
            raw = q.get(key)
            if raw:
                d = parse_date(raw) if len(raw) <= 10 else None
                if d is None:
                    return Response({"detail": f"{key} must be YYYY-MM-DD."}, status=400)
                qs = qs.filter(**{lookup: d})
        rows = qs.order_by("-claimed_at")[:200]
        return Response({"results": [
            {
                "id": r.pk,
                "user_id": r.user_id,
                "user_email": r.user.email,
                "partner": r.partner,
                "voucher_code": r.voucher_code,
                "qualifier_type": r.qualifier_type,
                "qualifier_id": r.qualifier_id,
                "claimed_at": r.claimed_at,
            }
            for r in rows
        ]})
