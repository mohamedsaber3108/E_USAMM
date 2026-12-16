"""P18 task 9: Super Admin API for AI provider credentials (write-only, masked).

/api/v1/admin/ai-control/credentials/
- The secret goes in on create and rotate and is never returned, logged or put in an audit row
  (the audit row holds the fingerprint only).
- Test connection only decrypts and validates. It never calls the provider (no network).
- Writes need ai_control.manage and a reason; the list needs ai_control.view_usage.
  Both codes are superuser-staff only today (permission_catalogue).
"""

import logging
from datetime import timezone as dt_timezone

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import status
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from api.core import audit
from api.core.permission_classes import HasPermission
from api.users import staff_mfa
from services import ai_providers, secret_box

from . import staff_codes
from .models import AIProviderCredential

logger = logging.getLogger(__name__)

MAX_REASON = 500
MAX_LABEL = 80
MAX_REGION = 40


def step_up_ok(request):
    """Step-up MFA gate for writes. Fails closed.

    ADMIN_MFA_REQUIRED off: True. On: needs a TOTP or recovery-code check by this user in the last
    STEP_UP_MINUTES (staff_mfa). Without one the write is refused with 403.
    """
    try:
        return staff_mfa.require_recent_mfa(request, minutes=staff_mfa.STEP_UP_MINUTES)
    except staff_mfa.StepUpRequired:
        return False


class CredentialWriteThrottle(SimpleRateThrottle):
    """Writes per signed-in user. Falls back to 20/hour if settings have no entry."""

    scope = "ai_credentials_write"

    def get_rate(self):
        return self.THROTTLE_RATES.get(self.scope) or "20/hour"

    def get_cache_key(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return None
        return self.cache_format % {"scope": self.scope, "ident": request.user.pk}


class CredentialTestThrottle(CredentialWriteThrottle):
    """Test connection has its own bucket, so testing cannot use up the write budget."""

    scope = "ai_credentials_test"

    def get_rate(self):
        return self.THROTTLE_RATES.get(self.scope) or "30/hour"


def _err(detail, code=status.HTTP_400_BAD_REQUEST):
    body = {"detail": detail}
    err_code = staff_codes.code_for(detail, staff_codes.FALLBACK if code == status.HTTP_400_BAD_REQUEST else None)
    if err_code:
        body["code"] = err_code
    return Response(body, status=code)


def _present(cred):
    """Public shape. Never the secret."""
    return {
        "id": cred.pk,
        "provider": cred.provider,
        "label": cred.label,
        "region": cred.region,
        "fingerprint": cred.fingerprint,
        "version": cred.version,
        "is_active": cred.is_active,
        "is_primary": cred.is_primary,
        "rotation_due_at": cred.rotation_due_at,
        "last_tested_at": cred.last_tested_at,
        "last_test_ok": cred.last_test_ok,
        "status": _status(cred),
    }


def _status(cred):
    """P18-S2-T13: disabled, untested, ok or failing. Derived, no new column."""
    if not cred.is_active:
        return "disabled"
    if cred.last_test_ok is None:
        return "untested"
    return "ok" if cred.last_test_ok else "failing"


def _reason(data):
    reason = data.get("reason")
    if not isinstance(reason, str) or not reason.strip() or len(reason) > MAX_REASON:
        return None
    return reason.strip()


def _audit(request, cred, op, reason, **extra):
    audit.record(
        request.user,
        "create" if op == "create" else "update",
        "AIProviderCredential",
        object_id=cred.pk,
        object_repr=f"{cred.provider}/{cred.label}"[:200],  # never a secret part
        changes={
            "op": op,
            "provider": cred.provider,
            "label": cred.label,
            "version": cred.version,
            "fingerprint": cred.fingerprint,
            "is_active": cred.is_active,
            "is_primary": cred.is_primary,
            **extra,
        },
        request=request,
        reason=reason,
    )


class _Base(APIView):
    """Writes: manage + throttle + step-up. Reads: view_usage."""

    def get_permissions(self):
        code = "ai_control.view_usage" if self.request.method == "GET" else "ai_control.manage"
        return [HasPermission.for_code(code)()]

    throttle_class = CredentialWriteThrottle

    def get_throttles(self):
        return [] if self.request.method == "GET" else [self.throttle_class()]

    def _guard(self, request):
        """Return an error Response, or (data, reason)."""
        data = request.data
        if not hasattr(data, "get"):
            return _err("Send a JSON object."), None
        if not step_up_ok(request):
            return _err("Recent MFA check required.", status.HTTP_403_FORBIDDEN), None
        reason = _reason(data)
        if reason is None:
            return _err(f"reason is required, {MAX_REASON} characters or fewer."), None
        return None, reason

    def _secret_error(self, exc):
        if isinstance(exc, ValidationError):
            return _err({"secret": [str(m) for m in exc.messages]})
        # Master key missing or bad: say so without detail.
        return _err("The credential vault is not available.", status.HTTP_503_SERVICE_UNAVAILABLE)


class CredentialListCreateView(_Base):
    def get(self, request):
        rows = AIProviderCredential.objects.all()
        return Response({"results": [_present(c) for c in rows]})

    def post(self, request):
        bad, reason = self._guard(request)
        if bad:
            return bad
        data = request.data
        provider = data.get("provider")
        if not isinstance(provider, str) or not ai_providers.is_known(provider):
            return _err("provider is not known.")
        label = data.get("label")
        if not isinstance(label, str) or not label.strip() or len(label.strip()) > MAX_LABEL:
            return _err(f"label is required, {MAX_LABEL} characters or fewer.")
        region = data.get("region") or ""
        if not isinstance(region, str) or len(region) > MAX_REGION:
            return _err(f"region must be text, {MAX_REGION} characters or fewer.")
        label = label.strip()
        cred = AIProviderCredential(
            provider=provider, label=label, region=region.strip(), created_by=request.user, is_active=True
        )
        try:
            cred.set_secret(data.get("secret"))
        except (ValidationError, secret_box.SecretBoxUnavailable) as exc:
            return self._secret_error(exc)
        try:
            with transaction.atomic():
                if AIProviderCredential.objects.filter(provider=provider, label=label).exists():
                    return _err("A credential with this provider and label exists.", status.HTTP_409_CONFLICT)
                cred.save()
                _audit(request, cred, "create", reason)
        except IntegrityError:
            return _err("Could not save the credential.", status.HTTP_409_CONFLICT)
        return Response(_present(cred), status=status.HTTP_201_CREATED)


class CredentialRotateView(_Base):
    def post(self, request, pk):
        bad, reason = self._guard(request)
        if bad:
            return bad
        # Optional ISO date-time. Omitted keeps the stored value; null or empty clears it.
        supplied = "rotation_due_at" in request.data
        due = request.data.get("rotation_due_at")
        due_at = None
        if supplied and due:
            try:
                due_at = parse_datetime(due) if isinstance(due, str) else None
            except ValueError:  # well-formed but impossible, e.g. month 13
                due_at = None
            if due_at is None:
                return _err("rotation_due_at must be an ISO date-time. / يجب أن يكون rotation_due_at تاريخًا ووقتًا بصيغة ISO.")
            if timezone.is_naive(due_at):
                due_at = timezone.make_aware(due_at, dt_timezone.utc)
        with transaction.atomic():
            cred = get_object_or_404(AIProviderCredential.objects.select_for_update(), pk=pk)
            try:
                cred.set_secret(request.data.get("secret"))
            except (ValidationError, secret_box.SecretBoxUnavailable) as exc:
                return self._secret_error(exc)
            if supplied:
                cred.rotation_due_at = due_at
            cred.save()
            _audit(request, cred, "rotate", reason)
        return Response(_present(cred))


class CredentialPrimaryView(_Base):
    """P18-S2-T09: make one active credential the primary for its provider (clears the old one)."""

    def post(self, request, pk):
        bad, reason = self._guard(request)
        if bad:
            return bad
        try:
            with transaction.atomic():
                cred = get_object_or_404(AIProviderCredential.objects.select_for_update(), pk=pk)
                if not cred.is_active:
                    return _err("Only an active credential can be primary.", status.HTTP_409_CONFLICT)
                if cred.is_primary:
                    return _err("Credential is already primary.", status.HTTP_409_CONFLICT)
                # Clear the old primary first: the one-primary constraint is checked per statement.
                AIProviderCredential.objects.filter(provider=cred.provider, is_primary=True).update(is_primary=False)
                cred.is_primary = True
                cred.save(update_fields=["is_primary"])
                _audit(request, cred, "set_primary", reason)
        except IntegrityError:  # a concurrent request won the one-primary constraint
            return _err("Another credential became primary first. Try again.", status.HTTP_409_CONFLICT)
        return Response(_present(cred))


class CredentialDeactivateView(_Base):
    def post(self, request, pk):
        bad, reason = self._guard(request)
        if bad:
            return bad
        with transaction.atomic():
            cred = get_object_or_404(AIProviderCredential.objects.select_for_update(), pk=pk)
            if not cred.is_active:
                return _err("Credential is already inactive.", status.HTTP_409_CONFLICT)
            cred.is_active = False
            cred.is_primary = False  # an inactive key is never primary
            cred.save(update_fields=["is_active", "is_primary"])
            _audit(request, cred, "deactivate", reason)
        return Response(_present(cred))


class CredentialTestView(_Base):
    """Decrypt and validate only. Never calls the provider."""

    throttle_class = CredentialTestThrottle

    def post(self, request, pk):
        bad, reason = self._guard(request)
        if bad:
            return bad
        with transaction.atomic():
            cred = get_object_or_404(AIProviderCredential.objects.select_for_update(), pk=pk)
            try:
                errors = ai_providers.validate_secret(cred.provider, cred.get_secret())
                ok = not errors
            except Exception:  # bad master key or token: no cause text in the response or log
                ok = False
            cred.last_tested_at = timezone.now()
            cred.last_test_ok = ok
            cred.save(update_fields=["last_tested_at", "last_test_ok"])
            _audit(request, cred, "test", reason, ok=ok)
        return Response(
            {
                "ok": None if ok else False,  # null = not connected, never a live "ok"
                "validated": ok,
                "checked": "decrypt and validate only",
                "message": "format valid, not connected" if ok else "format not valid or cannot be decrypted",
                "code": "ai.credential_test_ok" if ok else "ai.credential_test_failed",
                "credential": _present(cred),
            }
        )
