"""P20-A2-T3: "Send test" endpoint. Super Admin plus step-up, own address only."""
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog, GmailAccount
from api.users.models import StaffStepUp
from services.mailbox_adapters import SendResult

User = get_user_model()


def url(pk):
    return f"/api/v1/admin/mailboxes/{pk}/send-test/"


class FakeAdapter:
    def __init__(self, result):
        self.result, self.sent = result, []

    def send(self, msg):
        self.sent.append(msg)
        return self.result


@override_settings(MAILBOX_ADMIN_API_ENABLED=True)
class SendTestTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.root = User.objects.create_superuser(email="root@t.local", password="pw12345!")
        cls.staff = User.objects.create_user(email="staff@t.local", password="pw12345!", is_staff=True)
        cls.box = GmailAccount.objects.create(name="Ops", email="ops@t.local", provider="smtp")

    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(self.root)

    def mfa(self):
        # Step-up is per sign-in session now; force_authenticate has no token, so key is "".
        StaffStepUp.objects.update_or_create(
            user=self.root, session_key="", defaults={"verified_at": timezone.now()})

    def post(self, adapter, **body):
        with mock.patch("api.core.views_mailbox.get_adapter", return_value=adapter):
            return self.client.post(url(self.box.pk), body, format="json")

    def test_needs_step_up(self):
        fake = FakeAdapter(SendResult(True))
        self.assertEqual(self.post(fake).status_code, 403)
        self.assertEqual(fake.sent, [])

    def test_sends_only_to_own_address_ignoring_body(self):
        self.mfa()
        fake = FakeAdapter(SendResult(True))
        r = self.post(fake, to="victim@t.local", body="hi", subject="x")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {"ok": True, "error": "", "sent_to": "root@t.local"})
        self.assertEqual([m.to for m in fake.sent], ["root@t.local"])
        self.assertNotIn("victim", fake.sent[0].body + fake.sent[0].subject)

    def test_failure_is_recorded_as_label(self):
        self.mfa()
        r = self.post(FakeAdapter(SendResult(False, "TimeoutError")))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["error"], "TimeoutError")
        self.box.refresh_from_db()
        self.assertEqual(self.box.last_error, "TimeoutError")

    def test_audited(self):
        self.mfa()
        self.post(FakeAdapter(SendResult(True)))
        row = AdminAuditLog.objects.latest("id")
        self.assertEqual(row.changes["op"], "send_test")

    def test_staff_who_is_not_super_admin_refused(self):
        self.client.force_authenticate(self.staff)
        self.assertIn(self.post(FakeAdapter(SendResult(True))).status_code, (401, 403))

    def test_anonymous_refused(self):
        self.client.force_authenticate(None)
        self.assertIn(self.client.post(url(self.box.pk), {}, format="json").status_code, (401, 403))

    def test_unknown_mailbox_404(self):
        self.mfa()
        with mock.patch("api.core.views_mailbox.get_adapter"):
            self.assertEqual(self.client.post(url(99999), {}, format="json").status_code, 404)

    @override_settings(MAILBOX_ADMIN_API_ENABLED=False)
    def test_flag_off_404(self):
        self.mfa()
        self.assertEqual(self.client.post(url(self.box.pk), {}, format="json").status_code, 404)
