"""P06-S2-T13: admin API to see and end staff sessions.

GET  /api/v1/admin/security/sessions/            list active staff sessions
POST /api/v1/admin/security/sessions/<id>/end/   end one (step-up MFA, reason, audit row)

Permission first (anonymous 401, learner and plain staff 403), then the
admin_session_list flag (404 while off). Codes users.session.list and
users.session.delete are role-only in the catalogue; Super Admin holds both.
"""
from django.db import transaction
from django.http import Http404
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core import audit
from api.core.permission_classes import HasPermission
from api.core.tokens import session_key

from . import staff_sessions
from .models import StaffSession
from .staff_mfa import StepUpRequired, require_recent_mfa

MAX_REASON = 500


class _Base(APIView):
    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)  # sign-in and permission first, so anon never sees 404
        if not staff_sessions.flag_on(request.user):
            raise Http404()


class StaffSessionListView(_Base):
    permission_classes = [HasPermission.for_code("users.session.list")]

    def get(self, request):
        current = session_key(request)
        rows = staff_sessions.active_sessions()[:200]
        return Response({"results": [staff_sessions.present(r, current) for r in rows]})


class StaffSessionEndView(_Base):
    permission_classes = [HasPermission.for_code("users.session.delete")]

    def post(self, request, pk):
        data = request.data
        if not hasattr(data, "get"):
            return Response({"detail": "Send a JSON object."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            require_recent_mfa(request, force=True)  # even when ADMIN_MFA_REQUIRED is off
        except StepUpRequired:
            # Own body with a code: the page shows the step-up message only for this code.
            return Response({"detail": "Recent second-factor verification required.",
                             "code": "mfa_step_up_required"}, status=status.HTTP_403_FORBIDDEN)
        reason = data.get("reason")
        if not isinstance(reason, str) or not reason.strip() or len(reason) > MAX_REASON:
            return Response({"detail": f"reason is required, {MAX_REASON} characters or fewer."},
                            status=status.HTTP_400_BAD_REQUEST)
        with transaction.atomic():
            row = (StaffSession.objects.select_for_update().select_related("user")
                   .filter(pk=pk).first())
            if row is None:
                raise Http404()
            if row.user.is_superuser and not request.user.is_superuser:
                return Response({"detail": "Only a super admin can end a super admin's session.",
                                 "code": "superuser_required"}, status=status.HTTP_403_FORBIDDEN)
            if row.user_id == request.user.pk and row.session_key == session_key(request):
                return Response({"detail": "This is your own session. Sign out instead."},
                                status=status.HTTP_400_BAD_REQUEST)
            if row.revoked_at is None:  # a second end is a no-op: one write, one audit row
                row.revoked_at, row.revoked_by = timezone.now(), request.user
                row.save(update_fields=["revoked_at", "revoked_by"])
                audit.record(
                    request.user, "update", "StaffSession", object_id=row.pk,
                    object_repr=f"session {row.pk} of user {row.user_id}",
                    changes={"op": "session_end", "target_user": row.user_id},
                    request=request, reason=reason.strip())
        return Response({"id": row.pk, "ended": True})
