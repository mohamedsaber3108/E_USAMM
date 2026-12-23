"""
Partner Rewards API. Every route answers 404 while PARTNER_REWARDS_ENABLED is off
(sign-in and permission are checked first). A learner only ever sees own rewards.
"""
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from api.core.decorators import client_ip

from . import partner_rewards as pr
from .partner_rewards_models import PartnerReward, PartnerRewardAudit, PartnerVoucherCode
from .permissions import CanEditPricing, CanViewPayments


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


def _staff_reward_row(r):
    return {
        "id": r.pk,
        "user_id": r.user_id,
        "user_email": r.user.email,
        "partner": r.partner,
        "status": pr.display_status(r),
        "qualifier_type": r.qualifier_type,
        "qualifier_id": r.qualifier_id,
        "expires_at": r.expires_at,
        "claimed_at": r.claimed_at,
        "created_at": r.created_at,
    }


PARTNERS = [p for p, _ in PartnerReward.PARTNER_CHOICES]
MAX_CODES_PER_REQUEST = 1000


class AdminOffersView(APIView):
    """
    Staff: GET rewards offered to learners (filters: status, user id or email part),
    POST to offer one reward to one learner. Writes need pricing_edit. The voucher
    code is never shown here; it is handed out on claim.
    """

    def get_permissions(self):
        return [CanEditPricing() if self.request.method == "POST" else CanViewPayments()]

    def get(self, request):
        if not pr.enabled():
            return _off()
        qs = PartnerReward.objects.select_related("user")
        st = request.query_params.get("status")
        if st in {s for s, _ in PartnerReward.STATUS_CHOICES}:
            qs = qs.filter(status=st)
        user = (request.query_params.get("user") or "").strip()
        if user:
            qs = qs.filter(user_id=int(user)) if user.isdigit() and len(user) <= 9 else qs.filter(user__email__icontains=user[:100])
        return Response({"results": [_staff_reward_row(r) for r in qs.order_by("-created_at")[:200]]})

    def post(self, request):
        if not pr.enabled():
            return _off()
        d = request.data
        partner = d.get("partner")
        if partner not in PARTNERS:
            return Response({"detail": "Unknown partner.", "code": "bad_partner"}, status=400)
        qtype = d.get("qualifier_type")
        if qtype not in pr.MILESTONE_TYPES:
            return Response({"detail": "Unknown milestone type.", "code": "bad_qualifier_type"}, status=400)
        qid = d.get("qualifier_id")
        if isinstance(qid, bool) or not isinstance(qid, int) or qid <= 0:
            return Response({"detail": "qualifier_id must be a course id.", "code": "bad_qualifier_id"}, status=400)
        from api.courses.models import Course

        if not Course.objects.filter(pk=qid).exists():
            return Response({"detail": "Course not found.", "code": "course_not_found"}, status=400)
        ident = str(d.get("user") or "").strip()[:254]
        User = get_user_model()
        learner = User.objects.filter(pk=int(ident)).first() if ident.isdigit() and len(ident) <= 9 else User.objects.filter(email__iexact=ident).first() if ident else None
        if learner is None:
            return Response({"detail": "Learner not found.", "code": "user_not_found"}, status=400)
        expires_at = None
        if d.get("expires_at"):
            expires_at = parse_datetime(str(d["expires_at"])[:40])
            if expires_at is None:
                return Response({"detail": "expires_at must be an ISO date-time.", "code": "bad_expires_at"}, status=400)
            if timezone.is_naive(expires_at):
                expires_at = timezone.make_aware(expires_at)
            if expires_at <= timezone.now():
                return Response({"detail": "expires_at is in the past.", "code": "bad_expires_at"}, status=400)
        if PartnerReward.objects.filter(
            user=learner, partner=partner, qualifier_type=qtype, qualifier_id=qid, status__in=("pending", "claimed")
        ).exists():
            return Response({"detail": "Already offered.", "code": "duplicate"}, status=409)
        with transaction.atomic():
            reward = PartnerReward.objects.create(
                user=learner, partner=partner, qualifier_type=qtype, qualifier_id=qid, expires_at=expires_at
            )
            PartnerRewardAudit.objects.create(
                reward=reward, action="created", actor=request.user,
                details={"qualifier_type": qtype, "qualifier_id": qid},
            )
        reward.user = learner
        return Response(_staff_reward_row(reward), status=status.HTTP_201_CREATED)


class AdminOfferCancelView(APIView):
    """Staff: cancel a reward that is still pending. A claimed reward stays."""

    permission_classes = [CanEditPricing]

    def post(self, request, pk):
        if not pr.enabled():
            return _off()
        with transaction.atomic():
            reward = PartnerReward.objects.select_for_update().select_related("user").filter(pk=pk).first()
            if reward is None:
                return Response({"detail": "Not found.", "code": "not_found"}, status=404)
            if reward.status != "pending":
                return Response({"detail": "Only a pending reward can be cancelled.", "code": "not_pending"}, status=409)
            reward.status = "cancelled"
            reward.save(update_fields=["status", "updated_at"])
            PartnerRewardAudit.objects.create(reward=reward, action="cancelled", actor=request.user, details={})
        return Response(_staff_reward_row(reward))


class AdminCodesView(APIView):
    """
    Staff: GET how many codes are free and used per partner (codes are never listed).
    POST {partner, codes: [..]} loads codes into the pool. Repeats are skipped.
    """

    def get_permissions(self):
        return [CanEditPricing() if self.request.method == "POST" else CanViewPayments()]

    def get(self, request):
        if not pr.enabled():
            return _off()
        rows = []
        for p in PARTNERS:
            pool = PartnerVoucherCode.objects.filter(partner=p)
            rows.append({"partner": p, "free": pool.filter(reward__isnull=True).count(), "used": pool.filter(reward__isnull=False).count()})
        return Response({"results": rows})

    def post(self, request):
        if not pr.enabled():
            return _off()
        partner = request.data.get("partner")
        if partner not in PARTNERS:
            return Response({"detail": "Unknown partner.", "code": "bad_partner"}, status=400)
        raw = request.data.get("codes")
        if not isinstance(raw, list) or not raw:
            return Response({"detail": "codes must be a list.", "code": "bad_codes"}, status=400)
        if len(raw) > MAX_CODES_PER_REQUEST:
            return Response({"detail": f"At most {MAX_CODES_PER_REQUEST} codes per request.", "code": "too_many"}, status=400)
        codes = []
        for c in raw:
            c = c.strip() if isinstance(c, str) else ""
            if not c or len(c) > 100:
                return Response({"detail": "Each code must be 1 to 100 characters.", "code": "bad_codes"}, status=400)
            codes.append(c)
        unique = list(dict.fromkeys(codes))
        have = set(PartnerVoucherCode.objects.filter(partner=partner, code__in=unique).values_list("code", flat=True))
        new = [c for c in unique if c not in have]
        PartnerVoucherCode.objects.bulk_create([PartnerVoucherCode(partner=partner, code=c) for c in new], ignore_conflicts=True)
        return Response({"added": len(new), "skipped": len(codes) - len(new)}, status=status.HTTP_201_CREATED)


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
