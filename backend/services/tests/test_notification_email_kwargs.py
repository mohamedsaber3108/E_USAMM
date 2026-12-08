"""P20-A2-T1: send_email_with_retry must call send_email with html_body."""

import inspect
from unittest import mock

from django.test import TestCase

from services.email_service import GmailEmailService
from services.notification_service import NotificationService


class _Fake:
    """Same send_email signature as the real service, records the call."""

    sig = inspect.signature(GmailEmailService.send_email)

    def __init__(self, result=True):
        self.result = result
        self.calls = []

    def send_email(self, **kwargs):
        # bind() raises TypeError on an unknown keyword, like the real method
        self.sig.bind(None, **kwargs)
        self.calls.append(kwargs)
        return self.result


class SendEmailWithRetryTests(TestCase):
    def test_html_reaches_send_email_as_html_body(self):
        fake = _Fake()
        with mock.patch(
            "services.notification_service.get_email_service", return_value=fake
        ):
            ok = NotificationService.send_email_with_retry(
                "Hi", "a@example.com", "<p>x</p>", "plain", category="transactional"
            )
        self.assertTrue(ok)
        self.assertEqual(len(fake.calls), 1)
        self.assertEqual(fake.calls[0]["html_body"], "<p>x</p>")
        self.assertEqual(fake.calls[0]["body"], "plain")
        self.assertNotIn("html", fake.calls[0])

    def test_failure_is_logged_clearly(self):
        fake = _Fake(result=False)
        with mock.patch(
            "services.notification_service.get_email_service", return_value=fake
        ), mock.patch("services.notification_service.time.sleep"):
            with self.assertLogs("services.notification_service", "ERROR") as cm:
                ok = NotificationService.send_email_with_retry(
                    "Hi", "a@example.com", "<p>x</p>", max_retries=2, category="transactional"
                )
        self.assertFalse(ok)
        self.assertEqual(len(fake.calls), 2)
        self.assertIn("Email failed after 2 attempts", cm.output[0])
        self.assertNotIn("a@example.com", cm.output[0])
        self.assertIn("Error class: Exception", cm.output[0])

    def test_exception_text_with_an_address_is_never_logged(self):
        fake = _Fake()
        fake.send_email = mock.Mock(side_effect=ValueError("bad rcpt a@example.com"))
        with mock.patch(
            "services.notification_service.get_email_service", return_value=fake
        ), mock.patch("services.notification_service.time.sleep"):
            with self.assertLogs("services.notification_service", "WARNING") as cm:
                NotificationService.send_email_with_retry(
                    "Hi", "a@example.com", "<p>x</p>", max_retries=2, category="transactional"
                )
        text = "\n".join(cm.output)
        self.assertIn("ValueError", text)
        self.assertNotIn("a@example.com", text)
        self.assertNotIn("bad rcpt", text)
