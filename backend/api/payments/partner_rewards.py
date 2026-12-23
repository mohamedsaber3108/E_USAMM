"""
Partner Rewards learner flow (Item D). Flag PARTNER_REWARDS_ENABLED (default OFF).

A PartnerReward row is a reward offered to one learner. It names the milestone in
qualifier_type + qualifier_id:
  course_completed : the learner's CourseEnrollment for that course is completed
  certificate      : the learner holds a Certificate for that course
A claim hands out one code from the PartnerVoucherCode pool, once, inside one
transaction. Any other qualifier_type can never be claimed.

Limit per learner and partner: settings.PARTNER_REWARD_MAX_CLAIMS_PER_USER (default 1).
"""
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .partner_rewards_models import PartnerReward, PartnerRewardAudit, PartnerVoucherCode

MILESTONE_TYPES = ("course_completed", "certificate")


class ClaimRefused(Exception):
    def __init__(self, code, http_status):
        super().__init__(code)
        self.code = code
        self.http_status = http_status


def enabled() -> bool:
    return bool(getattr(settings, "PARTNER_REWARDS_ENABLED", False))


def max_claims() -> int:
    return int(getattr(settings, "PARTNER_REWARD_MAX_CLAIMS_PER_USER", 1))


def is_expired(reward, now=None) -> bool:
    return reward.expires_at is not None and reward.expires_at <= (now or timezone.now())


def milestone_met(reward) -> bool:
    if reward.qualifier_id is None:
        return False
    if reward.qualifier_type == "course_completed":
        from api.courses.models import CourseEnrollment

        return CourseEnrollment.objects.filter(
            user_id=reward.user_id, course_id=reward.qualifier_id, status="completed"
        ).exists()
    if reward.qualifier_type == "certificate":
        from api.courses.models import Certificate

        return Certificate.objects.filter(user_id=reward.user_id, course_id=reward.qualifier_id).exists()
    return False


def display_status(reward) -> str:
    if reward.status == "pending" and is_expired(reward):
        return "expired"
    return reward.status


def _take_code(partner, reward):
    """Attach one free pool code to the reward. The conditional UPDATE decides a race."""
    for _ in range(5):
        cand = PartnerVoucherCode.objects.filter(partner=partner, reward__isnull=True).order_by("id").first()
        if cand is None:
            return None
        if PartnerVoucherCode.objects.filter(pk=cand.pk, reward__isnull=True).update(reward=reward) == 1:
            return cand.code
    return None


def claim(user, reward_id, ip=None):
    """Claim one of the learner's own rewards. Returns the reward or raises ClaimRefused."""
    expired_now = False
    with transaction.atomic():
        # Lock every reward of this learner for the partner: two claims cannot pass the limit together.
        own = PartnerReward.objects.filter(user=user)
        target = own.filter(pk=reward_id).first()
        if target is None:
            raise ClaimRefused("not_found", 404)
        rows = list(own.select_for_update().filter(partner=target.partner))
        reward = next(r for r in rows if r.pk == target.pk)
        if reward.status == "claimed":
            raise ClaimRefused("already_claimed", 409)
        if reward.status != "pending":
            raise ClaimRefused("not_available", 409)
        if is_expired(reward):
            reward.status = "expired"
            reward.save(update_fields=["status", "updated_at"])
            PartnerRewardAudit.objects.create(reward=reward, action="expired", actor=user, details={"on": "claim"})
            expired_now = True
        elif not milestone_met(reward):
            raise ClaimRefused("milestone_not_met", 403)
        elif sum(1 for r in rows if r.status == "claimed") >= max_claims():
            raise ClaimRefused("limit_reached", 409)
        else:
            code = _take_code(reward.partner, reward)
            if code is None:
                raise ClaimRefused("no_codes_left", 409)
            reward.voucher_code = code
            reward.status = "claimed"
            reward.claimed_at = timezone.now()
            reward.ip_address = ip or None
            reward.save(update_fields=["voucher_code", "status", "claimed_at", "ip_address", "updated_at"])
            PartnerRewardAudit.objects.create(
                reward=reward, action="claimed", actor=user,
                details={"qualifier_type": reward.qualifier_type, "qualifier_id": reward.qualifier_id},
            )
            return reward
    if expired_now:
        raise ClaimRefused("expired", 410)
    raise ClaimRefused("not_available", 409)  # unreachable, keeps the contract explicit
