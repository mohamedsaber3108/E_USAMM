"""C8: staff API for the mail pause (tier ADMIN).

  GET  notifications/admin/mail-pause/          active pauses and how many mails are held
  POST notifications/admin/mail-pause/          {"scope", "target_id"?, "reason"} start a pause
  POST notifications/admin/mail-pause/resume/   {"scope", "target_id"?} end it

Read needs ops.campaigns.manage. Pause and resume need ops.campaigns.send (critical). The brake
is not behind a module flag: it must work whatever else is switched off. Every change is audited
in mail_pause (who, when, why). Held mail is kept; resume does not send it, the next release does.
"""

from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework.views import APIView

from . import mail_pause
from .models_campaign import Campaign
from .views_campaigns import MANAGE, SEND, _allowed, _err


class PausePermission(BasePermission):
    def has_permission(self, request, view):
        return _allowed(request.user, MANAGE if request.method == "GET" else SEND)


def _json(p):
    return {
        "id": p.pk, "scope": p.scope, "target_id": p.target_id, "reason": p.reason,
        "paused_by": p.paused_by_id, "paused_at": p.paused_at,
    }


def _state():
    return {"results": [_json(p) for p in mail_pause.active()], "held": mail_pause.held_count()}


def _target(data):
    """(scope, target_id) or an error Response."""
    scope = data.get("scope")
    if scope not in mail_pause.SCOPES:
        return _err("invalid_scope", "Scope must be global, mailbox or campaign.",
                    "النطاق يجب أن يكون عاما أو صندوق بريد أو حملة.", 400)
    if scope == "global":
        return scope, 0
    tid = data.get("target_id")
    if not isinstance(tid, int) or isinstance(tid, bool) or tid <= 0:
        return _err("invalid_target", "target_id must be a positive number.",
                    "معرف الهدف يجب أن يكون رقما موجبا.", 400)
    if scope == "campaign":
        exists = Campaign.objects.filter(pk=tid).exists()
    else:
        from api.core.models import GmailAccount

        exists = GmailAccount.objects.filter(pk=tid).exists()
    if not exists:
        return _err("not_found", "That target does not exist.", "الهدف غير موجود.", 404)
    return scope, tid


class MailPauseView(APIView):
    permission_classes = [PausePermission]

    def get(self, request):
        return Response(_state())

    def post(self, request):
        data = request.data if isinstance(request.data, dict) else {}
        target = _target(data)
        if isinstance(target, Response):
            return target
        reason = data.get("reason")
        if not isinstance(reason, str) or len(reason.strip()) < 3:
            return _err("reason_required", "Say why you are pausing mail.",
                        "اكتب سبب إيقاف البريد.", 400)
        _row, created = mail_pause.pause(target[0], request.user, reason.strip(), target[1], request=request)
        return Response(_state(), status=201 if created else 200)


class MailResumeView(APIView):
    permission_classes = [PausePermission]

    def post(self, request):
        data = request.data if isinstance(request.data, dict) else {}
        target = _target(data)
        if isinstance(target, Response):
            return target
        row, held = mail_pause.resume(target[0], request.user, target[1], request=request)
        if row is None:
            return _err("not_paused", "That target is not paused.", "هذا الهدف غير موقوف.", 404)
        return Response({**_state(), "held": held})
