"""Public one-click unsubscribe endpoint (RFC 8058). No login.

GET shows a small confirmation page and changes nothing (mail scanners open links).
POST unsubscribes. A mail client sends POST with body List-Unsubscribe=One-Click.
"""

import logging

from django.contrib.auth import get_user_model
from django.http import HttpResponse
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from . import unsubscribe

logger = logging.getLogger(__name__)

_PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>USAM</title>
<style>body{{font-family:system-ui,sans-serif;max-width:32rem;margin:3rem auto;padding:0 1rem;line-height:1.6}}
button{{font:inherit;padding:.6rem 1.2rem}}</style></head><body>
{body}
</body></html>"""

_CONFIRM = """<div dir="ltr"><h1>Unsubscribe</h1><p>Unsubscribe from these emails? Account and security emails (password reset, receipts, certificates) will still be sent.</p>
<form method="post"><input type="hidden" name="List-Unsubscribe" value="One-Click">
<button type="submit">Unsubscribe</button></form></div>
<hr>
<div dir="rtl" lang="ar"><h1>إلغاء الاشتراك</h1><p>هل تريد إلغاء الاشتراك في هذه الرسائل؟ ستستمر رسائل الحساب والأمان (استعادة كلمة المرور، الإيصالات، الشهادات).</p>
<form method="post"><input type="hidden" name="List-Unsubscribe" value="One-Click">
<button type="submit">إلغاء الاشتراك</button></form></div>"""

_DONE = """<div dir="ltr"><h1>Done</h1><p>You are unsubscribed from these emails. Account and security emails (password reset, receipts, certificates) will still be sent.</p></div>
<hr>
<div dir="rtl" lang="ar"><h1>تم</h1><p>تم إلغاء اشتراكك في هذه الرسائل. ستستمر رسائل الحساب والأمان (استعادة كلمة المرور، الإيصالات، الشهادات).</p></div>"""

_BAD = """<div dir="ltr"><h1>Link not valid</h1><p>This link is damaged or has expired.</p></div>
<hr>
<div dir="rtl" lang="ar"><h1>الرابط غير صالح</h1><p>هذا الرابط تالف أو انتهت صلاحيته.</p></div>"""


def _page(body, status=200):
    resp = HttpResponse(_PAGE.format(body=body), status=status, content_type="text/html; charset=utf-8")
    resp["Cache-Control"] = "no-store"
    resp["Referrer-Policy"] = "no-referrer"
    return resp


class UnsubscribeView(APIView):
    """Public by design: the signed token is the only credential."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, token):
        if unsubscribe.read_token(token) is None:
            return _page(_BAD, 400)
        return _page(_CONFIRM)

    def post(self, request, token):
        parsed = unsubscribe.read_token(token)
        if parsed is None:
            return _page(_BAD, 400)
        user_id, category = parsed
        user = get_user_model().objects.filter(pk=user_id).first()
        if user is not None:
            unsubscribe.record_choice(user, category, False, unsubscribe.SOURCE_ONE_CLICK)
            logger.info("Unsubscribed category=%s", category)
        # Same answer for a deleted user: do not reveal which accounts exist.
        return _page(_DONE)
