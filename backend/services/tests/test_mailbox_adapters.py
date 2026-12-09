"""P20-A2-T3/T4: mailbox adapters with fakes, and the flag-gated pool send. No network."""
import json
from types import SimpleNamespace
from unittest import mock

from django.core import mail
from django.core.mail.backends.locmem import EmailBackend as LocmemBackend
from django.test import SimpleTestCase, TestCase, override_settings

from api.core.models import GmailAccount
from services import mailbox_adapters as ma
from services.mailbox_adapters import OutMessage, get_adapter

CANARY = "CANARY-pass-9876543210"
MSG = OutMessage(to="to@t.local", subject="Hi", body="Body", html_body="<b>Body</b>")


def box(provider, secret=None, **kw):
    """Stand-in for a GmailAccount row. get_secret returns plain text like the real model."""
    data = dict(pk=7, email="from@t.local", display_name="USAM", reply_to="", provider=provider,
                get_secret=lambda: secret)
    data.update(kw)
    return SimpleNamespace(**data)


class FakeGmail:
    def __init__(self, ok=True):
        self.ok, self.sent = ok, []
        self.service = mock.MagicMock()

    def send_email(self, **kw):
        self.sent.append(kw)
        return self.ok


class GmailAdapterTests(SimpleTestCase):
    def test_oauth_send_uses_row_credentials(self):
        svc, seen = FakeGmail(), {}

        def factory(creds, sender):
            seen.update(creds=creds, sender=sender)
            return svc

        info = {"refresh_token": CANARY}
        a = get_adapter(box("gmail_oauth", json.dumps(info)), credentials_factory=lambda i: ("creds", i),
                        service_factory=factory)
        self.assertTrue(a.send(MSG).ok)
        self.assertEqual(seen["creds"], ("creds", info))
        self.assertEqual(seen["sender"], "USAM <from@t.local>")
        self.assertEqual(svc.sent[0]["to"], "to@t.local")

    def test_oauth_without_secret_passes_none_so_file_token_path_is_used(self):
        seen = {}
        a = get_adapter(box("gmail_oauth", None),
                        service_factory=lambda c, s: seen.setdefault("c", c) or FakeGmail())
        a.send(MSG)
        self.assertIsNone(seen["c"])

    def test_failure_returns_label_and_never_the_secret(self):
        a = get_adapter(box("gmail_oauth", json.dumps({"refresh_token": CANARY})),
                        credentials_factory=lambda i: object(), service_factory=lambda c, s: FakeGmail(ok=False))
        with self.assertLogs("services.mailbox_adapters", "WARNING") as logs:
            r = a.send(MSG)
        self.assertFalse(r.ok)
        self.assertNotIn(CANARY, r.error + "".join(logs.output))

    def test_bad_secret_json_fails_without_leaking(self):
        a = get_adapter(box("gmail_oauth", "{" + CANARY), service_factory=lambda c, s: FakeGmail())
        with self.assertLogs("services.mailbox_adapters", "WARNING") as logs:
            r = a.send(MSG)
        self.assertFalse(r.ok)
        self.assertNotIn(CANARY, r.error + "".join(logs.output))

    def test_service_account_needs_key(self):
        r = get_adapter(box("gmail_service_account", None), service_factory=lambda c, s: FakeGmail()).send(MSG)
        self.assertFalse(r.ok)

    def test_service_account_scope_is_send_only_and_acts_as_mailbox(self):
        info = {"type": "service_account"}
        with mock.patch("google.oauth2.service_account.Credentials.from_service_account_info") as m:
            m.return_value = "creds"
            a = get_adapter(box("gmail_service_account", json.dumps(info)),
                            service_factory=lambda c, s: FakeGmail())
            self.assertTrue(a.send(MSG).ok)
        m.assert_called_once_with(info, scopes=["https://www.googleapis.com/auth/gmail.send"],
                                  subject="from@t.local")

    def test_health_refreshes_token_and_never_calls_profile(self):
        svc, refreshed = FakeGmail(), []
        a = get_adapter(box("gmail_oauth", "{}"), credentials_factory=lambda i: "creds",
                        service_factory=lambda c, s: svc, refresh=refreshed.append)
        self.assertTrue(a.health()["ok"])
        self.assertEqual(refreshed, ["creds"])
        svc.service.users.assert_not_called()  # getProfile needs a wider scope than gmail.send

    def test_health_refresh_failure_is_a_label(self):
        def boom(creds):
            raise TimeoutError(CANARY)

        a = get_adapter(box("gmail_oauth", "{}"), credentials_factory=lambda i: "c", refresh=boom)
        h = a.health()
        self.assertFalse(h["ok"])
        self.assertNotIn(CANARY, str(h))

    def test_health_without_stored_secret_is_unknown(self):
        h = get_adapter(box("gmail_oauth", None)).health()
        self.assertEqual(h, {"ok": None, "detail": "unknown (scope)"})


class SmtpAdapterTests(SimpleTestCase):
    cfg = {"host": "smtp.t.local", "port": 2525, "username": "u", "password": CANARY}

    def run_send(self, cfg, msg=MSG):
        seen = {}

        def factory(**kw):
            seen.update(kw)
            return LocmemBackend()

        mail.outbox = []
        r = get_adapter(box("smtp", json.dumps(cfg)), connection_factory=factory).send(msg)
        return r, seen

    def test_send(self):
        r, seen = self.run_send(self.cfg)
        self.assertTrue(r.ok)
        self.assertEqual((seen["host"], seen["port"], seen["use_tls"], seen["use_ssl"]),
                         ("smtp.t.local", 2525, True, False))
        self.assertEqual(seen["timeout"], ma.SMTP_TIMEOUT)
        m = mail.outbox[0]
        self.assertEqual((m.from_email, m.to), ("USAM <from@t.local>", ["to@t.local"]))
        self.assertEqual(m.alternatives[0][1], "text/html")
        self.assertNotIn(CANARY, str(m.message()))

    def test_ssl_default_port(self):
        _, seen = self.run_send({"host": "h", "security": "ssl"})
        self.assertEqual((seen["port"], seen["use_ssl"], seen["use_tls"]), (465, True, False))

    def test_bad_settings_fail(self):
        for cfg in ({}, {"host": "h", "security": "weird"}, {"host": "h", "port": "abc"}):
            r, _ = self.run_send(cfg)
            self.assertFalse(r.ok, cfg)
            self.assertNotIn(CANARY, r.error)

    def test_header_injection_refused(self):
        for bad in (OutMessage(to="a@t.local\nBcc: x@t.local", subject="s", body="b"),
                    OutMessage(to="a@t.local", subject="s\r\nBcc: x@t.local", body="b"),
                    OutMessage(to="nope", subject="s", body="b")):
            r, _ = self.run_send(self.cfg, bad)
            self.assertFalse(r.ok)
        self.assertEqual(mail.outbox, [])

    def test_health_opens_and_closes(self):
        conn = mock.MagicMock()
        a = get_adapter(box("smtp", json.dumps(self.cfg)), connection_factory=lambda **kw: conn)
        self.assertTrue(a.health()["ok"])
        conn.open.assert_called_once()
        conn.close.assert_called_once()


class SesAdapterTests(SimpleTestCase):
    def test_send_through_backend(self):
        mail.outbox = []
        r = get_adapter(box("ses"), backend_factory=LocmemBackend).send(MSG)
        self.assertTrue(r.ok)
        self.assertEqual(mail.outbox[0].from_email, "USAM <from@t.local>")

    def test_aws_error_is_a_label_only(self):
        class Boom(LocmemBackend):
            def send_messages(self, msgs):
                e = RuntimeError(f"secret {CANARY} to@t.local")
                e.response = {"Error": {"Code": "MessageRejected"}}
                raise e

        with self.assertLogs("services.mailbox_adapters", "WARNING") as logs:
            r = get_adapter(box("ses"), backend_factory=Boom).send(MSG)
        self.assertEqual(r.error, "RuntimeError code=MessageRejected")
        self.assertNotIn(CANARY, "".join(logs.output))

    def test_default_backend_is_the_existing_ses_backend_without_own_log_rows(self):
        with mock.patch("boto3.client"):
            b = ma.SesAdapter(box("ses"))._backend()
        from services.ses_email_backend import SESEmailBackend

        self.assertIsInstance(b, SESEmailBackend)
        self.assertFalse(b.write_log_rows)

    def test_health_checks_quota(self):
        backend = SimpleNamespace(client=mock.MagicMock())
        self.assertTrue(get_adapter(box("ses"), backend_factory=lambda: backend).health()["ok"])
        backend.client.get_send_quota.assert_called_once()


class RegistryTests(SimpleTestCase):
    def test_every_provider_choice_has_an_adapter(self):
        self.assertEqual({c[0] for c in GmailAccount.PROVIDER_CHOICES}, set(ma.ADAPTERS))

    def test_fetch_is_empty_for_now(self):
        self.assertEqual(get_adapter(box("ses")).fetch(), [])


class FakeAdapter:
    def __init__(self, ok=True, error=""):
        self.ok, self.error, self.sent = ok, error, []

    def send(self, msg):
        self.sent.append(msg)
        return ma.SendResult(self.ok, self.error)


class PoolSendTests(TestCase):
    """Live path unchanged when the flag is off; pool used when on; fallback on failure."""

    @classmethod
    def setUpTestData(cls):
        cls.box = GmailAccount.objects.create(name="P", email="p@t.local", provider="smtp", pool="main")

    def send(self):
        from services.notification_service import NotificationService

        return NotificationService.send_email_with_retry(
            "Subj", "to@t.local", "<p>x</p>", "x", max_retries=1, category="transactional")

    @override_settings(MAILBOX_POOLS_ENABLED=False)
    def test_flag_off_pool_code_is_never_touched(self):
        legacy = mock.MagicMock()
        legacy.send_email.return_value = True
        with mock.patch("services.notification_service.get_email_service", return_value=legacy), \
                mock.patch("services.mailbox_send.get_adapter") as ga, \
                mock.patch("services.mailbox_send.pick_mailbox") as pm:
            self.assertTrue(self.send())
        legacy.send_email.assert_called_once()
        ga.assert_not_called()
        pm.assert_not_called()

    @override_settings(MAILBOX_POOLS_ENABLED=True)
    def test_flag_on_sends_through_pool_and_counts(self):
        from api.notifications.models import EmailLog

        fake = FakeAdapter()
        with mock.patch("services.notification_service.get_email_service") as legacy, \
                mock.patch("services.mailbox_send.get_adapter", return_value=fake):
            self.assertTrue(self.send())
        legacy.assert_not_called()
        self.assertEqual(len(fake.sent), 1)
        self.box.refresh_from_db()
        self.assertEqual(self.box.sent_today, 1)
        row = EmailLog.objects.latest("id")
        self.assertEqual((row.status, row.error_message), ("sent", f"via=mailbox:{self.box.pk}"))

    @override_settings(MAILBOX_POOLS_ENABLED=True)
    def test_pool_failure_falls_back_to_old_path(self):
        legacy = mock.MagicMock()
        legacy.send_email.return_value = True
        with mock.patch("services.notification_service.get_email_service", return_value=legacy), \
                mock.patch("services.mailbox_send.get_adapter", return_value=FakeAdapter(False, "Timeout")):
            self.assertTrue(self.send())
        legacy.send_email.assert_called_once()
        self.box.refresh_from_db()
        self.assertEqual((self.box.last_error, self.box.sent_today), ("Timeout", 0))

    @override_settings(MAILBOX_POOLS_ENABLED=True)
    def test_blocked_category_is_not_sent_by_pool(self):
        from services.notification_service import NotificationService

        with mock.patch("services.mailbox_send.get_adapter") as ga:
            ok = NotificationService.send_email_with_retry("S", "to@t.local", "h", "t", category="digest")
        self.assertFalse(ok)
        ga.assert_not_called()

    @override_settings(MAILBOX_POOLS_ENABLED=True, MAILBOX_GLOBAL_PAUSE=True)
    def test_global_pause_uses_old_path(self):
        legacy = mock.MagicMock()
        legacy.send_email.return_value = True
        with mock.patch("services.notification_service.get_email_service", return_value=legacy), \
                mock.patch("services.mailbox_send.get_adapter") as ga:
            self.assertTrue(self.send())
        ga.assert_not_called()

    @override_settings(MAILBOX_POOLS_ENABLED=True)
    def test_count_failure_after_acceptance_does_not_resend(self):
        fake = FakeAdapter()
        legacy = mock.MagicMock()
        with mock.patch("services.notification_service.get_email_service", return_value=legacy), \
                mock.patch("services.mailbox_send.get_adapter", return_value=fake), \
                mock.patch("services.mailbox_send._count_sent", side_effect=RuntimeError("db")):
            self.assertTrue(self.send())
        self.assertEqual(len(fake.sent), 1)
        legacy.send_email.assert_not_called()

    @override_settings(MAILBOX_POOLS_ENABLED=True)
    def test_log_failure_after_acceptance_does_not_resend(self):
        fake = FakeAdapter()
        with mock.patch("services.mailbox_send.get_adapter", return_value=fake), \
                mock.patch("services.notification_service._record_send", side_effect=RuntimeError("db")):
            self.assertTrue(self.send())
        self.assertEqual(len(fake.sent), 1)

    @override_settings(MAILBOX_POOLS_ENABLED=True,
                       CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
    def test_same_key_is_sent_once(self):
        from django.core.cache import cache
        from services.mailbox_send import try_pool_send

        cache.clear()
        fake = FakeAdapter()
        with mock.patch("services.mailbox_send.get_adapter", return_value=fake):
            first = try_pool_send("to@t.local", "S", "<p>x</p>", "x", "transactional", key="outbox:9")
            again = try_pool_send("to@t.local", "S", "<p>x</p>", "x", "transactional", key="outbox:9")
        self.assertEqual(first, (True, self.box.pk))
        self.assertEqual(again, (True, self.box.pk))
        self.assertEqual(len(fake.sent), 1)
        self.assertEqual(cache.get("mailbox-sent:outbox:9")["box"], self.box.pk)

    @override_settings(MAILBOX_POOLS_ENABLED=True)
    def test_daily_count_uses_cairo_day(self):
        from datetime import datetime, timezone as tz
        from services.mailbox_pool import to_candidate
        from services.mailbox_send import try_pool_send

        late = datetime(2026, 1, 10, 22, 30, tzinfo=tz.utc)  # 00:30 on Jan 11 in Cairo
        with mock.patch("services.mailbox_send.get_adapter", return_value=FakeAdapter()), \
                mock.patch("services.mailbox_send.timezone.now", return_value=late):
            try_pool_send("to@t.local", "S", "h", "t", "transactional")
        self.box.refresh_from_db()
        self.assertEqual(str(self.box.last_sent_date), "2026-01-11")
        # Same Cairo day: still counted. Next Cairo day: reset.
        same = datetime(2026, 1, 11, 21, 30, tzinfo=tz.utc)  # 23:30 Jan 11 Cairo, Jan 11 UTC
        nxt = datetime(2026, 1, 11, 22, 30, tzinfo=tz.utc)  # 00:30 Jan 12 Cairo
        self.assertEqual(self.box.daily_send_limit - to_candidate(self.box, same).daily_left, 1)
        self.assertEqual(to_candidate(self.box, nxt).daily_left, self.box.daily_send_limit)

    @override_settings(MAILBOX_POOLS_ENABLED=True)
    def test_mailbox_without_pool_name_is_not_used(self):
        GmailAccount.objects.filter(pk=self.box.pk).update(pool="")
        with mock.patch("services.mailbox_send.get_adapter") as ga, \
                mock.patch("services.notification_service.get_email_service") as legacy:
            legacy.return_value.send_email.return_value = True
            self.assertTrue(self.send())
        ga.assert_not_called()
