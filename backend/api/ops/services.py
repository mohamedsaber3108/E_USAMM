"""Approval workflow. Self-approval is never allowed."""

from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from api.core.audit import record
from api.core.permission_catalogue import has_catalogue_permission
from api.ops.models import ApprovalPolicy, ApprovalRequest

DEFAULT_TTL = timedelta(days=7)

# Owner decision 2026-12-05: these kinds are decided by a super admin only.
SUPERUSER_KINDS = {"refund", "export", "pricing"}

# Catalogue code that lets someone decide each kind. A kind not listed has no
# catalogue code yet, so only a superuser may decide it (see ADR-P06-007).
KIND_CODES = {
    "export": "finance.report.export",
    "refund": "finance.refund.approve",
}


def request(kind, payload, user, reason, ttl=DEFAULT_TTL):
    if kind not in dict(ApprovalRequest.KIND_CHOICES):
        raise ValidationError("Unknown approval kind.")
    if not (reason or "").strip():
        raise ValidationError("A reason is required.")
    req = ApprovalRequest(
        kind=kind,
        payload=payload or {},
        requested_by=user,
        reason=reason.strip(),
        expires_at=timezone.now() + ttl,
    )
    req.full_clean()
    with transaction.atomic():
        req.save()
        record(
            user,
            "approval_requested",
            "ApprovalRequest",
            object_id=req.pk,
            object_repr=req.kind,
            changes={"kind": req.kind},
            reason=req.reason,
            approval_id=str(req.pk),
        )
    return req


def _amount_over(threshold, context):
    try:
        limit = Decimal(str(threshold["amount_gt"]))
        if not limit.is_finite():
            return True
        if context.get("currency") != threshold["currency"]:
            return True
        amount = Decimal(str(context["amount"]))
        if not amount.is_finite() or amount <= 0:
            return True
        return amount > limit
    except (KeyError, TypeError, ValueError, ArithmeticError):
        return True


def requires_approval(kind, context=None):
    """Fail closed: approval is required unless an enabled policy threshold says it is not.

    refund: context {"amount", "currency"}; needed when amount > threshold amount_gt.
    export: context {"contains_pii"}; needed when true or unknown.
    Any other kind, or an unreadable threshold or context, means approval is required.
    """
    policy = ApprovalPolicy.objects.filter(kind=kind).first()
    if policy is None or not policy.enabled or not isinstance(policy.threshold, dict):
        return True
    context = context if isinstance(context, dict) else {}
    if kind == "refund":
        return _amount_over(policy.threshold, context)
    if kind == "export":
        return context.get("contains_pii") is not False
    if kind == "pricing":
        return _pricing_needs_approval(policy.threshold, context)
    return True


def _pricing_needs_approval(threshold, context):
    """percent_gt null (owner has not given X) or unreadable means approval is required."""
    limit = threshold.get("percent_gt")
    if limit is None:
        return True
    if threshold.get("feature_removal", True) and context.get("feature_removal") is not False:
        return True
    try:
        limit = Decimal(str(limit))
        percent = Decimal(str(context["percent"]))
        if not limit.is_finite() or not percent.is_finite():
            return True
        return percent > limit
    except (KeyError, TypeError, ValueError, ArithmeticError):
        return True


def mark_executed(req, user):
    with transaction.atomic():
        req = ApprovalRequest.objects.select_for_update().get(pk=req.pk)
        if req.status != "approved":
            raise ValidationError("Only an approved request can be executed.")
        req.status = "executed"
        req.save(update_fields=["status"])
        record(
            user,
            "approval_executed",
            "ApprovalRequest",
            object_id=req.pk,
            object_repr=req.kind,
            changes={"kind": req.kind},
            reason=req.reason,
            approval_id=str(req.pk),
        )
    return req


def mark_expired(now=None):
    now = now or timezone.now()
    count = 0
    with transaction.atomic():
        for req in ApprovalRequest.objects.select_for_update().filter(status="pending", expires_at__lte=now):
            req.status = "expired"
            req.save(update_fields=["status"])
            record(
                req.requested_by,
                "approval_expired",
                "ApprovalRequest",
                object_id=req.pk,
                object_repr=req.kind,
                changes={"kind": req.kind},
                reason="expired",
                approval_id=str(req.pk),
            )
            count += 1
    return count


def _may_decide(user, kind):
    if kind in SUPERUSER_KINDS and not (user.is_active and user.is_staff and user.is_superuser):
        return False
    code = KIND_CODES.get(kind)
    if code is None:
        return bool(user.is_active and user.is_superuser)
    return has_catalogue_permission(user, code)


def decide(req, user, approve, note=""):
    with transaction.atomic():
        req = ApprovalRequest.objects.select_for_update().get(pk=req.pk)
        if req.status != "pending":
            raise ValidationError("This request is already decided.")
        if req.expires_at <= timezone.now():
            raise ValidationError("This request has expired.")
        if user.pk == req.requested_by_id:
            raise PermissionDenied("You cannot decide your own request.")
        if not (user.is_active and user.is_staff):
            raise PermissionDenied("Only active staff may decide.")
        if not _may_decide(user, req.kind):
            raise PermissionDenied("You lack the permission to decide this kind.")
        req.status = "approved" if approve else "rejected"
        req.decided_by = user
        req.decided_at = timezone.now()
        req.decision_note = note or ""
        req.save(update_fields=["status", "decided_by", "decided_at", "decision_note"])
        record(
            user,
            "approval_approved" if approve else "approval_rejected",
            "ApprovalRequest",
            object_id=req.pk,
            object_repr=req.kind,
            changes={"kind": req.kind, "requested_by": req.requested_by_id},
            reason=note or req.reason,
            approval_id=str(req.pk),
        )
    return req
