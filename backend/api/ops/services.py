"""Approval workflow. Self-approval is never allowed."""

from datetime import timedelta

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from api.core.audit import record
from api.core.permission_catalogue import has_catalogue_permission
from api.ops.models import ApprovalRequest

DEFAULT_TTL = timedelta(days=7)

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
    req.save()
    return req


def _may_decide(user, kind):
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
