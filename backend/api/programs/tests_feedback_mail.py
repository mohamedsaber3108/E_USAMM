"""C9 (A6-T4): released grade feedback goes to the learner only through the outbox."""
from unittest import mock

from django.core import mail
from django.test import override_settings

from api.notifications import outbox
from api.notifications.models import NotificationPreference, OutboxEmail
from api.programs import assessment
from api.programs.models import Grade
from api.programs.tests_assignments import AssBase

FLAG = dict(PROGRAMS_FEEDBACK_MAIL_ENABLED=True)
SEND = "services.notification_service.NotificationService.send_email_with_retry"


class FeedbackBase(AssBase):
    def setUp(self):
        super().setUp()
        self.sub_ = self.mksub(self.learner, text="my work")
        self.claim(self.instr, self.sub_)

    def release(self, user=None, **extra):
        data = dict(points=80, feedback="Good <b>work</b>", release=True)
        data.update(extra)
        return self.grade(user or self.instr, self.sub_, **data)


class FlagOffTests(FeedbackBase):
    def test_flag_off_stores_nothing_and_grade_still_releases(self):
        r = self.release()
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Grade.objects.get(submission=self.sub_).status, "released")
        self.assertEqual(OutboxEmail.objects.count(), 0)

    def test_anonymous_and_learner_are_refused_before_the_flag(self):
        for override in ({}, FLAG):
            with override_settings(**override):
                self.assertEqual(self.api().post(self.surl("cohort-submission-grade", self.sub_.pk), {}, format="json").status_code, 401)
                self.assertEqual(self.grade(self.learner, self.sub_, points=5, release=True).status_code, 403)
        self.assertEqual(OutboxEmail.objects.count(), 0)


@override_settings(**FLAG)
class FlagOnTests(FeedbackBase):
    def test_release_stores_one_draft_row_for_the_learner_only(self):
        with mock.patch(SEND) as send:
            r = self.release()
        self.assertEqual(r.status_code, 200)
        row = OutboxEmail.objects.get()
        self.assertEqual(row.user_id, self.learner.pk)
        self.assertEqual((row.category, row.mode, row.status), ("reminder", "draft", "draft"))
        self.assertTrue(row.idempotency_key.startswith("feedback:"))
        self.assertIn("/api/v1/notifications/unsubscribe/", row.html_content)  # existing footer link
        self.assertIn("Good &lt;b&gt;work&lt;/b&gt;", row.html_content)  # escaped
        send.assert_not_called()
        self.assertEqual(len(mail.outbox), 0)

    def test_nothing_is_sent_directly_even_when_the_outbox_runs(self):
        with mock.patch(SEND) as send:
            self.release()
            outbox.release_ready()
        send.assert_not_called()
        self.assertEqual(len(mail.outbox), 0)
        self.assertEqual(OutboxEmail.objects.get().status, "draft")

    def test_arabic_learner_gets_arabic_mail(self):
        self.learner.profile.language = "ar"
        self.learner.profile.save()
        self.release()
        row = OutboxEmail.objects.get()
        self.assertIn("ملاحظات", row.subject)
        self.assertIn('lang="ar"', row.html_content)

    def test_english_mail_has_english_subject(self):
        self.release()
        self.assertIn("Feedback on your work", OutboxEmail.objects.get().subject)

    def test_opted_out_learner_gets_nothing(self):
        NotificationPreference.objects.update_or_create(user=self.learner, defaults={"email_reminders": False})
        self.release()
        self.assertEqual(OutboxEmail.objects.count(), 0)

    def test_account_level_opt_out_gets_nothing(self):
        self.learner.profile.email_notifications = False
        self.learner.profile.save()
        self.release()
        self.assertEqual(OutboxEmail.objects.count(), 0)

    def test_suppressed_address_gets_nothing(self):
        with mock.patch("api.notifications.suppression.is_suppressed", return_value=True):
            self.release()
        self.assertEqual(OutboxEmail.objects.count(), 0)

    def test_same_grade_twice_makes_one_row(self):
        self.release()
        grade = Grade.objects.get(submission=self.sub_)
        self.assertIsNone(assessment.queue_feedback_mail(grade))
        self.assertEqual(OutboxEmail.objects.count(), 1)

    def test_draft_grade_stores_nothing(self):
        self.release(release=False)
        self.assertEqual(OutboxEmail.objects.count(), 0)

    def test_approve_each_opens_a_request_by_the_grader(self):
        with override_settings(EMAIL_OUTBOX_DEFAULT_MODE="approve_each"):
            self.release()
        row = OutboxEmail.objects.select_related("approval").get()
        self.assertEqual((row.mode, row.status), ("approve_each", "pending_approval"))
        self.assertEqual(row.approval.requested_by_id, self.instr.pk)

    def test_auto_default_becomes_approve_each(self):
        with override_settings(EMAIL_OUTBOX_DEFAULT_MODE="auto"):
            self.release()
        self.assertEqual(OutboxEmail.objects.get().mode, "approve_each")

    def test_flag_turned_off_after_storing_cancels_at_release(self):
        self.release()
        row = OutboxEmail.objects.get()
        OutboxEmail.objects.filter(pk=row.pk).update(mode="auto", status="queued")
        with override_settings(PROGRAMS_FEEDBACK_MAIL_ENABLED=False), mock.patch(SEND) as send:
            self.assertEqual(outbox.release(row.pk), "cancelled")
        send.assert_not_called()

    def test_no_email_address_or_feedback_text_in_logs(self):
        with self.assertLogs("api.programs.assessment", level="INFO") as cm:
            self.release()
        text = "\n".join(cm.output)
        self.assertNotIn(self.learner.email, text)
        self.assertNotIn("Good", text)

    def test_mail_failure_does_not_undo_the_grade(self):
        with mock.patch.object(outbox, "enqueue", side_effect=RuntimeError("x")):
            r = self.release()
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Grade.objects.get(submission=self.sub_).status, "released")
