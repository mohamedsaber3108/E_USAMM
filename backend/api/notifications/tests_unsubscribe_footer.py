"""Owner-approved unsubscribe footer (EN/AR) in engagement mail; none in transactional mail."""

from unittest import mock

from django.core import mail
from django.test import TestCase, override_settings

from api.legal.models import ConsentPurpose
from api.notifications import unsubscribe
from api.notifications.models import NotificationPreference
from api.notifications.tests_unsubscribe_outbox import UNLOCKED, make_user
from services.notification_service import NotificationService

EN_START = "You're receiving this because you have a USAM account."
AR_START = "وصلتك هذه الرسالة لأن لديك حسابًا على USAM."
ENGAGEMENT = ["reminder", "streak_reminder", "digest", "reengagement", "promotion", "new_course_announcement"]


def send(user, category):
    field = unsubscribe.CATEGORY_FIELDS.get(category, (None,))[0]
    if field:  # opt-in categories default to off; turn this one on
        NotificationPreference.objects.update_or_create(user=user, defaults={field: True})
    with mock.patch("services.notification_service.get_email_service", side_effect=FileNotFoundError("x")):
        return NotificationService.send_email_with_retry(
            "Hi", user.email, "<html><body><p>x</p></body></html>", "plain body",
            user=user, category=category, from_outbox=True,
        )


@override_settings(**UNLOCKED)
class FooterTests(TestCase):
    def html_and_text(self):
        msg = mail.outbox[-1]
        return msg.alternatives[0][0], msg.body

    def test_every_engagement_category_has_footer_in_html_and_text(self):
        for i, cat in enumerate(ENGAGEMENT):
            user = make_user(f"e{i}@example.com")
            self.assertTrue(send(user, cat))
            html, text = self.html_and_text()
            link = unsubscribe.unsubscribe_url(user, cat)
            for part in (html, text):
                self.assertIn(EN_START, part)
                self.assertIn("will still be sent.", part)
            self.assertIn(link, text)
            self.assertIn(link.replace("&", "&amp;"), html)
            self.assertLess(html.index("unsubscribe"), html.index("</body>"))

    def test_link_in_footer_verifies_for_the_right_user_and_category(self):
        user = make_user("v@example.com")
        send(user, "digest")
        token = mail.outbox[0].body.split("/unsubscribe/")[1].split("/")[0]
        from urllib.parse import unquote

        self.assertEqual(unsubscribe.read_token(unquote(token)), (user.pk, "digest"))

    def test_arabic_user_gets_arabic_footer(self):
        user = make_user("ar@example.com")
        user.profile.language = "ar"
        user.profile.save()
        send(user, "reminder")
        html, text = self.html_and_text()
        for part in (html, text):
            self.assertIn(AR_START, part)
            self.assertNotIn(EN_START, part)
        self.assertIn('dir="rtl"', html)

    def test_transactional_mail_has_no_footer(self):
        user = make_user("t@example.com")
        for cat in ("course_completion", "certificate", "enrollment", "transactional"):
            self.assertTrue(send(user, cat))
            html, text = self.html_and_text()
            self.assertNotIn(EN_START, html + text)
            self.assertNotIn("/unsubscribe/", html + text)

    def test_consent_purpose_gets_short_names_en_ar(self):
        user = make_user("c@example.com")
        unsubscribe.record_choice(user, "digest", False, "email_one_click")
        p = ConsentPurpose.objects.get(code="email_digest")
        self.assertEqual((p.name, p.name_ar), unsubscribe.PURPOSE_NAMES["email_digest"])
        self.assertEqual(p.name, "Daily/weekly digest")
