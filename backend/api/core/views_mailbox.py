"""P20-A2-T2: Super Admin API for mailbox credentials (write-only, masked).

/api/v1/admin/mailboxes/
- GET lists mailboxes in a masked shape: has_secret and fingerprint, never the secret.
- POST <pk>/credential/ sets or rotates the secret. Needs Super Admin, a fresh MFA
  step-up (always, even when ADMIN_MFA_REQUIRED is off) and a reason.
- Off by default: MAILBOX_ADMIN_API_ENABLED must be true, else 404.
"""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.http import Http404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core import audit
from api.core.models import GmailAccount
from api.core.permission_classes import HasPermission
from api.users.staff_mfa import require_recent_mfa
from services import secret_box
from services.mailbox_adapters import OutMessage, get_adapter
from services.mailbox_secrets import write_credential

MAX_REASON = 500


def present(box):
    """Public shape. Never the secret or its ciphertext."""
    return {
        "id": box.pk,
        "name": box.name,
        "email": box.email,
        "provider": box.provider,
        "display_name": box.display_name,
        "is_active": box.is_active,
        "daily_send_limit": box.daily_send_limit,
        "has_secret": box.has_secret,
        "fingerprint": box.secret_fingerprint,
        "uses_file_fallback": (not box.has_secret) and bool(box.credentials_file),
        "updated_at": box.updated_at.isoformat() if box.updated_at else None,
    }


MAX_KEY = "ops.mailboxes_max"


def mailboxes_max():
    """Limit from the P13B registry row, or None when the row is not seeded. No default in code."""
    from api.billing.models import FeatureDefinition
    row = FeatureDefinition.objects.filter(key=MAX_KEY).first()
    value = row.default_value if row else None
    return value if isinstance(value, int) and not isinstance(value, bool) else None


class _Base(APIView):
    permission_classes = [HasPermission.for_code("mailbox.manage_credentials")]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)  # sign-in and Super Admin first, so anon never sees 404
        if not getattr(settings, "MAILBOX_ADMIN_API_ENABLED", False):
            raise Http404()


class MailboxListView(_Base):
    def get(self, request):
        return Response({
            "results": [present(b) for b in GmailAccount.objects.all()],
            "max_mailboxes": mailboxes_max(),  # -1 means unlimited, null means not configured
        })


class MailboxSendTestView(_Base):
    """POST <pk>/send-test/. Sends one fixed test mail to the signed-in admin only.

    No recipient or text is taken from the request, so it cannot be used to mail others.
    """

    def post(self, request, pk):
        require_recent_mfa(request, force=True)  # raises 403 mfa_step_up_required
        try:
            box = GmailAccount.objects.get(pk=pk)
        except GmailAccount.DoesNotExist:
            raise Http404()
        to = getattr(request.user, "email", "") or ""
        if not to:
            return Response({"detail": "Your account has no email address."},
                            status=status.HTTP_400_BAD_REQUEST)
        try:
            adapter = get_adapter(box)
        except KeyError:
            return Response({"detail": "Unknown provider."}, status=status.HTTP_400_BAD_REQUEST)
        result = adapter.send(OutMessage(
            to=to, subject="USAM mailbox test",
            body=f"This is a test from mailbox {box.name}. No action is needed.",
        ))
        box.last_error = "" if result.ok else result.error[:300]
        box.save(update_fields=["last_error", "updated_at"])
        audit.record(
            request.user, "update", "GmailAccount", object_id=box.pk,
            object_repr=f"mailbox {box.pk} ({box.provider})",
            changes={"op": "send_test", "ok": result.ok, "error": result.error},
            request=request, reason="send test to own address",
        )
        return Response({"ok": result.ok, "error": result.error,
                         "sent_to": to if result.ok else ""})


class MailboxCredentialView(_Base):
    def post(self, request, pk):
        data = request.data
        if not hasattr(data, "get"):
            return Response({"detail": "Send a JSON object."}, status=status.HTTP_400_BAD_REQUEST)
        require_recent_mfa(request, force=True)  # raises 403 mfa_step_up_required
        reason = data.get("reason")
        if not isinstance(reason, str) or not reason.strip() or len(reason) > MAX_REASON:
            return Response({"detail": f"reason is required, {MAX_REASON} characters or fewer."},
                            status=status.HTTP_400_BAD_REQUEST)
        try:
            box = write_credential(request, pk, data.get("secret"), reason.strip())
        except GmailAccount.DoesNotExist:
            raise Http404()
        except ValidationError as exc:
            return Response({"secret": [str(m) for m in exc.messages]}, status=status.HTTP_400_BAD_REQUEST)
        except secret_box.SecretBoxUnavailable:
            return Response({"detail": "The credential vault is not available."},
                            status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response(present(box))
