"""P13C T7: publish a package version through a pricing approval (ADR-P13C-002).

request_publish makes the approval with a hash of the draft's features and prices.
execute_publish re-checks the hash, makes the version active and marks the approval executed,
all in one transaction. A draft edited after the request fails the check.
Archiving other versions is not done here (plan row T7).
"""

import hashlib
import json

from django.core.exceptions import ValidationError
from django.db import transaction

from api.core import audit
from api.ops import services as approvals
from api.ops.models import ApprovalRequest

from .models import Package


def payload_hash(package):
    """SHA-256 over the sorted feature values and prices. Money stays in minor units."""
    features = sorted((pf.feature.key, pf.value) for pf in package.features.select_related("feature"))
    prices = sorted(
        (p.interval, p.amount_minor, p.student_amount_minor, p.valid_from.isoformat())
        for p in package.prices.all()
    )
    blob = json.dumps({"features": features, "prices": prices}, sort_keys=True, default=str, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def _open_requests(package):
    return ApprovalRequest.objects.filter(
        kind="pricing", status__in=("pending", "approved"), payload__package_id=package.pk
    )


def open_requests_for(packages):
    """{package id: newest open request} for these packages, in one query."""
    ids = [p.pk for p in packages if p.status == "draft"]
    found = {}  # always one query, so the count does not depend on the rows
    for req in ApprovalRequest.objects.filter(
        kind="pricing", status__in=("pending", "approved"), payload__package_id__in=ids
    ).order_by("pk"):
        found[req.payload["package_id"]] = req
    return found


class PayloadChanged(ValidationError):
    """The draft was edited after the approval was requested."""


def request_publish(package, user, reason):
    """Create the pricing approval for a draft. Returns the ApprovalRequest."""
    with transaction.atomic():
        pkg = Package.objects.select_for_update().get(pk=package.pk)
        if pkg.status != "draft":
            raise ValidationError("Only a draft version can be published.")
        if _open_requests(pkg).exists():
            raise ValidationError("This version already has an open publish request.")
        payload = {
            "package_id": pkg.pk,
            "code": pkg.code,
            "version": pkg.version,
            "payload_hash": payload_hash(pkg),
        }
        return approvals.request("pricing", payload, user, reason)


def cancel_stale(approval, user):
    """Cancel an approved request whose draft changed, so a new request can be made."""
    with transaction.atomic():
        req = ApprovalRequest.objects.select_for_update().get(pk=approval.pk)
        if req.status not in ("pending", "approved"):
            return req
        req.status = "cancelled"
        req.save(update_fields=["status"])
        audit.record(
            user, "approval_cancelled", "ApprovalRequest", object_id=req.pk, object_repr=req.kind,
            changes={"kind": req.kind}, reason="draft changed after the request", approval_id=str(req.pk),
        )
    return req


def execute_publish(approval, user):
    """Make the approved version active. Raises ValidationError on any mismatch."""
    with transaction.atomic():
        req = ApprovalRequest.objects.select_for_update().get(pk=approval.pk)
        if req.kind != "pricing":
            raise ValidationError("This is not a pricing approval.")
        if req.status != "approved":
            raise ValidationError("Only an approved request can be executed.")
        pkg = Package.objects.select_for_update().filter(pk=req.payload.get("package_id")).first()
        if pkg is None:
            raise ValidationError("The version no longer exists.")
        if pkg.status != "draft":
            raise ValidationError("Only a draft version can be published.")
        if payload_hash(pkg) != req.payload.get("payload_hash"):
            raise PayloadChanged("The draft changed after the request. Request approval again.")
        pkg.status = "active"
        pkg.save(update_fields=["status", "updated_at"])
        audit.record(
            user,
            "publish",
            "Package",
            object_id=pkg.pk,
            object_repr=str(pkg),
            changes={"before": {"status": "draft"}, "after": {"status": "active"}, "payload_hash": req.payload["payload_hash"]},
            reason=req.reason,
            approval_id=str(req.pk),
        )
        approvals.mark_executed(req, user)
    return pkg
