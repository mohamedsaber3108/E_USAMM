"""Outbox release hooks: guards registered by other apps and the suppression recheck."""
from django.contrib.auth import get_user_model
from django.test import TestCase

from api.notifications import outbox
from api.notifications.models import EmailSuppression, OutboxEmail


class ReleaseGuardTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(email="g@t.com", password="x-Pw-12345")

    def row(self, category="program", key="k1"):
        return OutboxEmail.objects.create(
            user=self.user, category=category, subject="s", mode="auto", status="queued", idempotency_key=key)

    def test_a_guard_reason_cancels_the_row_unsent(self):
        outbox.RELEASE_GUARDS.append(lambda r: "switched off" if r.idempotency_key == "k-guard" else None)
        self.addCleanup(outbox.RELEASE_GUARDS.pop)
        row = self.row(key="k-guard")
        self.assertEqual(outbox.release(row.pk), "cancelled")
        self.assertEqual(OutboxEmail.objects.get(pk=row.pk).error_message, "switched off")

    def test_program_mail_is_rechecked_against_suppression_at_release(self):
        EmailSuppression.objects.create(email=self.user.email.lower(), reason="hard_bounce")
        self.assertEqual(outbox.release(self.row().pk), "suppressed")
