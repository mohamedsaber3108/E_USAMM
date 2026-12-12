"""P20-A3-T2/T4/T8: templates, automation engine (6 seeds OFF), bounce suppression."""

from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from django.utils import timezone

from api.core.models import PlatformSettings
from api.notifications import automations, mail_templates, outbox, suppression, unsubscribe
from api.notifications.models import (
    EmailAutomation, EmailLog, EmailSuppression, EmailTemplate, NotificationPreference, OutboxEmail,
)
from services.notification_service import NotificationService

User = get_user_model()
PW = "Str0ng-Test-Pass!42"
UNLOCKED = dict(
    EMAIL_REMINDERS_MARKETING_BLOCKED=False,
    EMAIL_UNSUBSCRIBE_LIVE=True,
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    EMAIL_UNSUBSCRIBE_BASE_URL="https://app.test",
)


def make_user(email, **kw):
    user = User.objects.create_user(email=email, password=PW, first_name="Sam")
    profile = user.profile
    for k, v in kw.items():
        setattr(profile, k, v)
    profile.save()
    return user


class SeedTests(TestCase):
    def test_ten_seeds_exist_and_are_all_off(self):  # 6 from P20-A3-T4 and 4 from P20-A3-T5
        rows = EmailAutomation.objects.all()
        self.assertEqual(rows.count(), 10)
        self.assertFalse(rows.filter(enabled=True).exists())
        self.assertFalse(rows.exclude(send_mode="draft").exists())

    def test_seed_is_idempotent_and_keeps_owner_changes(self):
        EmailAutomation.objects.filter(key="inactive_7d").update(enabled=True)
        mail_templates.seed(EmailTemplate, EmailAutomation)
        self.assertEqual(EmailAutomation.objects.count(), 10)
        self.assertTrue(EmailAutomation.objects.get(key="inactive_7d").enabled)

    def test_every_template_has_en_and_ar_and_valid_slots(self):
        self.assertEqual(EmailTemplate.objects.count(), 10)
        for tpl in EmailTemplate.objects.all():
            mail_templates.validate_template(tpl)
            self.assertTrue(any("\u0600" <= c <= "\u06ff" for c in tpl.body_ar), tpl.key)
            self.assertFalse(any("\u0600" <= c <= "\u06ff" for c in tpl.body_en), tpl.key)

    def test_seed_categories_are_engagement_so_unsubscribe_applies(self):
        for a in EmailAutomation.objects.all():
            self.assertTrue(unsubscribe.is_engagement(a.category), a.key)


class RendererTests(TestCase):
    def test_values_are_escaped(self):
        out = mail_templates.render_text("Hi {{ first_name }}", {"first_name": "<script>x</script>"})
        self.assertNotIn("<script>", out)
        self.assertIn("&lt;script&gt;", out)

    def test_subject_is_plain_text_not_html_escaped_and_has_no_line_breaks(self):
        tpl = EmailTemplate(key="k", category="reminder", subject_en="Hi {{ first_name }}", subject_ar="x",
                            body_en="b", body_ar="c")
        subject, html, _ = mail_templates.render(tpl, "en", {"first_name": "Tom & Jerry"})
        self.assertEqual(subject, "Hi Tom & Jerry")
        self.assertIn("Tom &amp; Jerry", mail_templates.render_text("{{ first_name }}", {"first_name": "Tom & Jerry"}))
        subject, _, _ = mail_templates.render(tpl, "en", {"first_name": "A\r\nBcc: x@evil.test"})
        self.assertNotIn("\n", subject)
        self.assertNotIn("\r", subject)

    def test_unknown_slot_is_refused(self):
        for bad in ("{{ user.password }}", "{{ __class__ }}", "{{ secret }}"):
            with self.assertRaises(ValidationError):
                mail_templates.render_text(bad, {})

    def test_no_code_runs(self):
        with self.assertRaises(ValidationError):
            mail_templates.render_text("{{ first_name|upper }}", {"first_name": "a"})
        # Django tag syntax is left as plain text, never run.
        self.assertEqual(mail_templates.render_text("{% load x %}", {}), "{% load x %}")

    def test_missing_ar_is_refused(self):
        tpl = EmailTemplate(key="k", category="reminder", subject_en="a", subject_ar="", body_en="b", body_ar="c")
        with self.assertRaises(ValidationError):
            mail_templates.validate_template(tpl)

    def test_render_picks_language_and_falls_back_to_en(self):
        tpl = mail_templates.latest("inactive_7d")
        ctx = {"first_name": "Sam", "next_card_url": "https://a/b"}
        self.assertIn("Sam", mail_templates.render(tpl, "ar", ctx)[0])
        self.assertEqual(mail_templates.render(tpl, "fr", ctx)[0], mail_templates.render(tpl, "en", ctx)[0])


@override_settings(EMAIL_UNSUBSCRIBE_BASE_URL="https://app.test")
class EngineTests(TestCase):
    def setUp(self):
        PlatformSettings.objects.update_or_create(pk=1, defaults={"email_automation_enabled": True})
        self.now = timezone.now()
        self.user = make_user("a@example.com")
        User.objects.filter(pk=self.user.pk).update(last_login=self.now - timedelta(days=8))
        self.auto = EmailAutomation.objects.get(key="inactive_7d")
        NotificationPreference.objects.update_or_create(user=self.user, defaults={"email_promotions": True})

    def test_user_who_never_opted_in_to_reengagement_is_skipped(self):
        NotificationPreference.objects.filter(user=self.user).update(email_promotions=False)
        EmailAutomation.objects.filter(pk=self.auto.pk).update(enabled=True)
        self.auto.refresh_from_db()
        self.assertEqual(automations.run_automation(self.auto, self.now)["skipped"], {"unsubscribed": 1})

    def test_off_automation_stores_nothing(self):
        res = automations.run_automation(self.auto, self.now)
        self.assertEqual(res["stored"], 0)
        self.assertEqual(OutboxEmail.objects.count(), 0)

    def test_platform_switch_off_stores_nothing(self):
        EmailAutomation.objects.filter(pk=self.auto.pk).update(enabled=True)
        PlatformSettings.objects.filter(pk=1).update(email_automation_enabled=False)
        self.auto.refresh_from_db()
        self.assertEqual(automations.run_automation(self.auto, self.now)["stored"], 0)

    def test_on_automation_stores_one_draft_once(self):
        EmailAutomation.objects.filter(pk=self.auto.pk).update(enabled=True)
        self.auto.refresh_from_db()
        self.assertEqual(automations.run_automation(self.auto, self.now)["stored"], 1)
        row = OutboxEmail.objects.get()
        self.assertEqual((row.status, row.mode, row.category), ("draft", "draft", "reengagement"))
        res = automations.run_automation(self.auto, self.now)  # same run again
        self.assertEqual(res["stored"], 0)
        self.assertEqual(OutboxEmail.objects.count(), 1)

    def test_capped_users_do_not_use_up_batch_slots(self):
        # Same logic as 600 users with 500 capped, scaled down: limit 5, 8 users.
        for i in range(7):
            u = make_user(f"b{i}@example.com")
            User.objects.filter(pk=u.pk).update(last_login=self.now - timedelta(days=8))
            NotificationPreference.objects.update_or_create(user=u, defaults={"email_promotions": True})
        EmailAutomation.objects.filter(pk=self.auto.pk).update(enabled=True)
        self.auto.refresh_from_db()
        with mock.patch.object(automations, "BATCH_LIMIT", 5):
            self.assertEqual(automations.run_automation(self.auto, self.now)["stored"], 5)
            res = automations.run_automation(self.auto, self.now)  # first 5 are capped now
        self.assertEqual(res["stored"], 3)
        self.assertEqual(res["skipped"]["frequency_cap"], 5)
        self.assertEqual(OutboxEmail.objects.values("user").distinct().count(), 8)

    def test_arabic_user_gets_arabic_mail(self):
        UserProfile = type(self.user.profile)
        UserProfile.objects.filter(user=self.user).update(language="ar")
        EmailAutomation.objects.filter(pk=self.auto.pk).update(enabled=True)
        self.auto.refresh_from_db()
        automations.run_automation(self.auto, self.now)
        self.assertTrue(any("\u0600" <= c <= "\u06ff" for c in OutboxEmail.objects.get().subject))

    def test_opted_out_suppressed_inactive_and_no_notifications_are_skipped(self):
        EmailAutomation.objects.filter(pk=self.auto.pk).update(enabled=True)
        self.auto.refresh_from_db()
        NotificationPreference.objects.update_or_create(user=self.user, defaults={"email_promotions": False})
        self.assertEqual(automations.run_automation(self.auto, self.now)["skipped"], {"unsubscribed": 1})
        NotificationPreference.objects.filter(user=self.user).update(email_promotions=True)
        EmailSuppression.objects.create(email=self.user.email, reason="hard_bounce")
        self.assertEqual(automations.run_automation(self.auto, self.now)["skipped"], {"suppressed": 1})
        EmailSuppression.objects.all().delete()
        type(self.user.profile).objects.filter(user=self.user).update(email_notifications=False)
        self.assertEqual(automations.run_automation(self.auto, self.now)["skipped"], {"unsubscribed": 1})

    def test_known_minor_is_skipped(self):
        EmailAutomation.objects.filter(pk=self.auto.pk).update(enabled=True)
        self.auto.refresh_from_db()
        NotificationPreference.objects.update_or_create(user=self.user, defaults={"email_promotions": True})
        with mock.patch(
            "api.notifications.management.commands.resend_critical_emails.is_known_minor", return_value=True
        ):
            self.assertEqual(automations.run_automation(self.auto, self.now)["skipped"], {"known_minor": 1})

    def test_learner_with_unconfirmed_age_is_not_skipped(self):
        # Pins today's rule: no birth date is stored, so nobody is a known minor.
        type(self.user.profile).objects.filter(user=self.user).update(age_confirmed_at=None)
        EmailAutomation.objects.filter(pk=self.auto.pk).update(enabled=True)
        self.auto.refresh_from_db()
        self.assertEqual(automations.run_automation(self.auto, self.now)["stored"], 1)

    def test_user_outside_window_is_not_picked(self):
        User.objects.filter(pk=self.user.pk).update(last_login=self.now - timedelta(days=3))
        EmailAutomation.objects.filter(pk=self.auto.pk).update(enabled=True)
        self.auto.refresh_from_db()
        self.assertEqual(automations.run_automation(self.auto, self.now), {"stored": 0, "skipped": {}})

    def test_mode_off_stores_nothing(self):
        EmailAutomation.objects.filter(pk=self.auto.pk).update(enabled=True, send_mode="off")
        self.auto.refresh_from_db()
        res = automations.run_automation(self.auto, self.now)
        self.assertEqual((res["stored"], OutboxEmail.objects.count()), (0, 0))

    def test_auto_mode_row_is_still_blocked_while_unsubscribe_flag_is_off(self):
        EmailAutomation.objects.filter(pk=self.auto.pk).update(enabled=True, send_mode="auto")
        self.auto.refresh_from_db()
        automations.run_automation(self.auto, self.now)
        row = OutboxEmail.objects.get()
        self.assertEqual(row.status, "queued")
        with override_settings(EMAIL_REMINDERS_MARKETING_BLOCKED=False, EMAIL_UNSUBSCRIBE_LIVE=False):
            with mock.patch.object(NotificationService, "send_email_with_retry") as send:
                self.assertEqual(outbox.release(row.pk), "blocked")
                send.assert_not_called()
        with override_settings(EMAIL_REMINDERS_MARKETING_BLOCKED=True, EMAIL_UNSUBSCRIBE_LIVE=True):
            row.status = "queued"
            row.save()
            self.assertEqual(outbox.release(row.pk), "blocked")

    def test_streak_trigger(self):
        today = self.now.date()
        u = make_user("s@example.com", current_streak=5, last_activity_date=today - timedelta(days=1))
        auto = EmailAutomation.objects.get(key="streak_at_risk")
        EmailAutomation.objects.filter(pk=auto.pk).update(enabled=True)
        auto.refresh_from_db()
        self.assertEqual(automations.run_automation(auto, self.now)["stored"], 1)
        self.assertEqual(OutboxEmail.objects.get().user, u)


@override_settings(**UNLOCKED)
class BounceTests(TestCase):
    def setUp(self):
        self.user = make_user("b@example.com")
        NotificationPreference.objects.update_or_create(user=self.user, defaults={"email_promotions": True})

    def _queued(self):
        return outbox.enqueue(self.user, "reengagement", "Hi", "<p>x</p>", mode="auto")

    def test_hard_bounce_suppresses_and_marks_log(self):
        log = EmailLog.objects.create(
            user=self.user, email_type="notification", subject="s", recipient_email=self.user.email, status="sent"
        )
        self.assertTrue(suppression.process_event("B@Example.com ", "hard_bounce"))
        self.assertTrue(EmailSuppression.objects.filter(email="b@example.com", reason="hard_bounce").exists())
        log.refresh_from_db()
        self.assertEqual(log.status, "bounced")

    def test_soft_bounce_does_not_suppress(self):
        self.assertFalse(suppression.process_event(self.user.email, "soft_bounce"))
        self.assertEqual(EmailSuppression.objects.count(), 0)

    def test_complaint_suppresses_and_opts_out_of_every_category(self):
        self.assertTrue(suppression.process_event(self.user.email, "complaint"))
        for category in unsubscribe.CATEGORY_FIELDS:
            self.assertFalse(unsubscribe.is_opted_in(self.user, category), category)

    def test_unknown_kind_and_empty_email(self):
        with self.assertRaises(ValueError):
            suppression.process_event(self.user.email, "delivered")
        self.assertFalse(suppression.process_event("  ", "hard_bounce"))

    def test_waiting_mail_is_cancelled_and_never_sent(self):
        row = self._queued()
        suppression.process_event(self.user.email, "hard_bounce")
        row.refresh_from_db()
        self.assertEqual(row.status, "suppressed")
        self.assertEqual(outbox.release(row.pk), "suppressed")

    def test_release_checks_suppression_even_if_row_was_queued_before(self):
        row = self._queued()
        EmailSuppression.objects.create(email=self.user.email, reason="hard_bounce")
        with mock.patch.object(NotificationService, "send_email_with_retry") as send:
            self.assertEqual(outbox.release(row.pk), "suppressed")
            send.assert_not_called()

    def test_send_path_refuses_suppressed_address_for_engagement(self):
        EmailSuppression.objects.create(email=self.user.email, reason="complaint")
        ok = NotificationService.send_email_with_retry(
            "s", self.user.email, "<p>x</p>", user=self.user, category="reengagement", from_outbox=True
        )
        self.assertFalse(ok)
        from django.core import mail
        self.assertEqual(len(mail.outbox), 0)

    def test_account_mail_is_not_affected_by_suppression(self):
        EmailSuppression.objects.create(email=self.user.email, reason="hard_bounce")
        from django.core import mail
        with mock.patch("services.notification_service.get_email_service", side_effect=RuntimeError("no gmail")):
            ok = NotificationService.send_email_with_retry(
                "s", self.user.email, "<p>x</p>", user=self.user, category="transactional"
            )
        self.assertTrue(ok)
        self.assertEqual(len(mail.outbox), 1)

    def test_unsuppressed_engagement_mail_still_sends(self):
        row = self._queued()
        with mock.patch("services.notification_service.get_email_service", side_effect=RuntimeError("no gmail")):
            self.assertEqual(outbox.release(row.pk), "sent")
