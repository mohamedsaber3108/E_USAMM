"""One-click unsubscribe (RFC 8058) and consent records for engagement email (P20-A3).

- A signed token names one user and one category. No login is needed to use it.
- The choice is written to the existing NotificationPreference (the field the send path
  already reads) and to the existing legal.ConsentRecord (when, how, and history).
- Transactional categories are not here: they have no unsubscribe and are not blocked.
"""

import logging
from html import escape as html_escape
from urllib.parse import quote

from django.conf import settings
from django.core import signing
from django.db import transaction
from django.utils import timezone

logger = logging.getLogger(__name__)

SALT = "notifications.unsubscribe.v1"
# A link in an old mail must keep working for a while. After this it is refused.
MAX_AGE_SECONDS = 180 * 24 * 3600

# send category -> (NotificationPreference field, consent purpose code)
CATEGORY_FIELDS = {
    "reminder": ("email_reminders", "email_reminders"),
    "streak_reminder": ("email_streak_warnings", "email_streak_warnings"),
    "digest": ("email_newsletter", "email_digest"),
    "reengagement": ("email_promotions", "email_reengagement"),
    "promotion": ("email_promotions", "email_promotions"),
    "new_course_announcement": ("email_course_updates", "email_course_updates"),
}

# Source labels written to ConsentRecord.source.
SOURCE_ONE_CLICK = "email_one_click"
SOURCE_LINK = "email_link"


def is_engagement(category):
    return category in CATEGORY_FIELDS


def make_token(user_id, category):
    return signing.dumps({"u": int(user_id), "c": category}, salt=SALT, compress=True)


def read_token(token):
    """Return (user_id, category) or None when the token is forged, damaged, expired or unknown."""
    try:
        data = signing.loads(token, salt=SALT, max_age=MAX_AGE_SECONDS)
        user_id, category = int(data["u"]), data["c"]
    except (signing.BadSignature, KeyError, TypeError, ValueError):
        return None
    return (user_id, category) if category in CATEGORY_FIELDS else None


def unsubscribe_url(user, category):
    base = str(getattr(settings, "EMAIL_UNSUBSCRIBE_BASE_URL", "")).rstrip("/")
    return f"{base}/api/v1/notifications/unsubscribe/{quote(make_token(user.pk, category), safe='')}/"


# Owner-approved footer text (2026-12-08). {link} is the signed one-click URL.
FOOTER_TEXT = {
    "en": (
        "You're receiving this because you have a USAM account. "
        "Unsubscribe from these emails with one click: {link}. "
        "Account and security emails (password reset, receipts, certificates) will still be sent."
    ),
    "ar": (
        "وصلتك هذه الرسالة لأن لديك حسابًا على USAM. "
        "لإلغاء الاشتراك في هذه الرسائل بضغطة واحدة: {link}. "
        "ستستمر رسائل الحساب والأمان (استعادة كلمة المرور، الإيصالات، الشهادات)."
    ),
}

# Short consent names, by purpose code: (EN, AR).
PURPOSE_NAMES = {
    "email_reminders": ("Email reminders", "تذكيرات البريد الإلكتروني"),
    "email_streak_warnings": ("Learning streak emails", "رسائل سلسلة التعلم"),
    "email_digest": ("Daily/weekly digest", "الملخص اليومي/الأسبوعي"),
    "email_reengagement": ("Come-back emails", "رسائل العودة"),
    "email_promotions": ("Product announcements", "إعلانات المنتج"),
    "email_course_updates": ("Course updates", "تحديثات الدورات"),
}


LINK_MARKER = "/api/v1/notifications/unsubscribe/"


def add_footer(user, category, html_content, text_content, link=None):
    """Return (html, text) with the approved footer added. Language: user.language, default EN.

    link: use this URL (a campaign stores the hash of the link it sends). A body that already
    has the footer link is returned as it is, so the footer is never added twice.
    """
    if LINK_MARKER in (html_content or ""):
        return html_content, text_content
    profile = getattr(user, "profile", None)  # absent profile -> EN
    lang = "ar" if getattr(profile, "language", "en") == "ar" else "en"
    link = link or unsubscribe_url(user, category)
    html_link = html_escape(link, quote=True)
    sentence = FOOTER_TEXT[lang]
    html_line = html_escape(sentence.replace("{link}", "\x00"), quote=False).replace("\x00", f'<a href="{html_link}">{html_link}</a>')
    block = (
        f'<hr><p dir="{"rtl" if lang == "ar" else "ltr"}" lang="{lang}" '
        f'style="font-size:12px;color:#666">{html_line}</p>'
    )
    html = html_content or ""
    idx = html.lower().rfind("</body>")
    html = html + block if idx < 0 else html[:idx] + block + html[idx:]
    text = text_content
    if text is not None:
        text = f"{text}\n\n--\n{sentence.replace('{link}', link)}\n"
    return html, text


def mail_headers(user, category):
    """RFC 8058 headers. The POST form of the link unsubscribes with no page."""
    return {
        "List-Unsubscribe": f"<{unsubscribe_url(user, category)}>",
        "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
    }


def _prefs(user):
    from api.notifications.models import NotificationPreference

    prefs, _ = NotificationPreference.objects.get_or_create(user=user)
    return prefs


def is_opted_in(user, category):
    """False when the user turned this category off (or never turned on an opt-in one)."""
    field = CATEGORY_FIELDS[category][0]
    return bool(getattr(_prefs(user), field))


def record_choice(user, category, opted_in, source):
    """Set the preference and write a ConsentRecord (the previous one is superseded)."""
    from api.legal.models import ConsentPurpose, ConsentRecord
    from api.notifications.models import NotificationPreference

    field, code = CATEGORY_FIELDS[category]
    now = timezone.now()
    with transaction.atomic():
        prefs, _ = NotificationPreference.objects.select_for_update().get_or_create(user=user)
        setattr(prefs, field, bool(opted_in))
        prefs.save(update_fields=[field, "updated_at"])
        purpose, _ = ConsentPurpose.objects.get_or_create(
            code=code, defaults={"name": PURPOSE_NAMES[code][0], "name_ar": PURPOSE_NAMES[code][1], "optional": True}
        )
        if (purpose.name, purpose.name_ar) != PURPOSE_NAMES[code]:
            # Placeholder names from earlier releases become the approved short names.
            purpose.name, purpose.name_ar = PURPOSE_NAMES[code]
            purpose.save(update_fields=["name", "name_ar", "updated_at"])
        ConsentRecord.objects.filter(user=user, purpose=purpose, superseded_at__isnull=True).update(
            superseded_at=now
        )
        return ConsentRecord.objects.create(
            user=user,
            purpose=purpose,
            status="granted" if opted_in else "withdrawn",
            source=source,
        )
