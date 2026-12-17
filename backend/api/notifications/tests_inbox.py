"""C5a: inbox fetch (fake IMAP), link, strip quotes, views. No network."""
import importlib.util
import json
import os
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.core.models import GmailAccount
from api.notifications import inbox_fetch
from api.notifications.inbox_link import link_user
from api.notifications.models_inbox import InboxMessage, InboxThread

User = get_user_model()
HAS_PARSER = importlib.util.find_spec("email_reply_parser") is not None


_OLD_KEY = None


def setUpModule():
    """A throw-away Fernet key so mailbox secrets can be stored in tests."""
    global _OLD_KEY
    from cryptography.fernet import Fernet
    from services import secret_box

    _OLD_KEY = os.environ.get(secret_box.ENV_NAME)
    os.environ[secret_box.ENV_NAME] = Fernet.generate_key().decode()


def tearDownModule():
    from services import secret_box

    if _OLD_KEY is None:
        os.environ.pop(secret_box.ENV_NAME, None)
    else:
        os.environ[secret_box.ENV_NAME] = _OLD_KEY


def raw(mid="<a1@x>", sender="Ann <ann@t.local>", subject="Help", body="Hello team", refs="", date="Mon, 14 Dec 2026 10:00:00 +0000"):
    extra = f"References: {refs}\r\n" if refs else ""
    return (f"Message-ID: {mid}\r\nFrom: {sender}\r\nTo: ops@t.local\r\nSubject: {subject}\r\n"
            f"Date: {date}\r\n{extra}Content-Type: text/plain; charset=utf-8\r\n\r\n{body}\r\n").encode()


class FakeImap:
    """Stands in for imapclient.IMAPClient."""
    mails = {}
    calls = []

    def __init__(self, host, port=None, ssl=True, timeout=None):
        FakeImap.calls = [("init", host, port, ssl)]

    def starttls(self):
        FakeImap.calls.append(("starttls",))

    def login(self, user, pw):
        FakeImap.calls.append(("login", user))

    def select_folder(self, name, readonly=False):
        FakeImap.calls.append(("select", name, readonly))

    def search(self, crit):
        return list(FakeImap.mails)

    def fetch(self, ids, parts):
        return {i: {b"RFC822": FakeImap.mails[i]} for i in ids}

    def logout(self):
        FakeImap.calls.append(("logout",))


def make_box(secret=None, provider="smtp"):
    box = GmailAccount.objects.create(name="Ops", email="ops@t.local", provider=provider)
    if secret is not None:
        box.set_secret(json.dumps(secret))
        box.save()
    return box


IMAP_SECRET = {"imap_host": "imap.test.local", "imap_username": "ops", "imap_password": "pw-not-real"}


class ParseTests(TestCase):
    def test_parse_basic_and_thread_root(self):
        m = inbox_fetch.parse_raw(raw(refs="<root@x> <mid@x>"))
        self.assertEqual((m.external_id, m.thread_key, m.sender), ("<a1@x>", "<root@x>", "ann@t.local"))
        self.assertEqual(m.body.strip(), "Hello team")

    def test_no_message_id_or_sender_is_skipped(self):
        self.assertIsNone(inbox_fetch.parse_raw(raw(mid="")))
        self.assertIsNone(inbox_fetch.parse_raw(raw(sender="")))

    def test_bad_date_falls_back_to_now(self):
        self.assertIsNotNone(inbox_fetch.parse_raw(raw(date="not a date")).received_at)


@mock.patch.object(inbox_fetch, "strip_quotes", side_effect=lambda t: t.strip())
class FetchTests(TestCase):
    def setUp(self):
        FakeImap.mails = {1: raw("<a1@x>"), 2: raw("<a2@x>", body="Second")}

    def test_fetch_reads_read_only_and_closes(self, _):
        box = make_box(IMAP_SECRET)
        mails = inbox_fetch.fetch_imap(box, 10, client_factory=FakeImap)
        self.assertEqual(len(mails), 2)
        self.assertIn(("select", "INBOX", True), FakeImap.calls)
        self.assertEqual(FakeImap.calls[-1], ("logout",))
        self.assertEqual(FakeImap.calls[0][1:], ("imap.test.local", 993, True))

    def test_limit_takes_newest(self, _):
        mails = inbox_fetch.fetch_imap(make_box(IMAP_SECRET), 1, client_factory=FakeImap)
        self.assertEqual([m.external_id for m in mails], ["<a2@x>"])

    def test_env_names_fill_missing_keys(self, _):
        box = make_box({"imap_password": "pw-not-real"})
        with mock.patch.dict("os.environ", {"IMAP_HOST": "env.test.local", "IMAP_PORT": "143"}):
            inbox_fetch.fetch_imap(box, 5, client_factory=FakeImap)
        self.assertEqual(FakeImap.calls[0][1:3], ("env.test.local", 143))

    def test_missing_host_or_password(self, _):
        no_host = make_box({"imap_password": "x"})
        no_pw = GmailAccount.objects.create(name="B", email="b@t.local", provider="smtp")
        no_pw.set_secret(json.dumps({"imap_host": "h"}))
        no_pw.save()
        with mock.patch.dict("os.environ", {"IMAP_HOST": "", "IMAP_PASSWORD": ""}):
            with self.assertRaises(inbox_fetch.InboxReadError):
                inbox_fetch.fetch_imap(no_host, 5, client_factory=FakeImap)
            with self.assertRaises(inbox_fetch.InboxReadError):
                inbox_fetch.fetch_imap(no_pw, 5, client_factory=FakeImap)

    def test_error_label_has_no_detail(self, _):
        class Boom(FakeImap):
            def login(self, user, pw):
                raise OSError("login failed for ann@t.local")

        with self.assertRaises(inbox_fetch.InboxReadError) as ctx:
            inbox_fetch.fetch_imap(make_box(IMAP_SECRET), 5, client_factory=Boom)
        self.assertEqual(str(ctx.exception), "OSError")

    def test_sync_stores_once_and_is_idempotent(self, _):
        box = make_box(IMAP_SECRET)
        User.objects.create_user(email="ann@t.local", password="pw12345!")
        first = inbox_fetch.sync_mailbox(box, 10, client_factory=FakeImap)
        second = inbox_fetch.sync_mailbox(box, 10, client_factory=FakeImap)
        self.assertEqual(first, {"new": 2, "linked": 2, "skipped": 0})
        self.assertEqual(second, {"new": 0, "linked": 0, "skipped": 2})
        self.assertEqual(InboxMessage.objects.count(), 2)
        self.assertEqual(InboxThread.objects.count(), 2)

    def test_gmail_path_is_off_by_default(self, _):
        box = make_box(provider="gmail_oauth")
        with self.assertRaises(inbox_fetch.InboxReadError):
            inbox_fetch.read_mailbox(box, 5)

    @override_settings(INBOX_GMAIL_READ_ENABLED=True)
    def test_gmail_path_with_fake_service(self, _):
        import base64

        class Exec:
            def __init__(self, v):
                self.v = v

            def execute(self):
                return self.v

        class Msgs:
            def list(self, **kw):
                return Exec({"messages": [{"id": "g1"}]})

            def get(self, **kw):
                return Exec({"raw": base64.urlsafe_b64encode(raw("<g1@x>")).decode().rstrip("=")})

        class Svc:
            def users(self):
                return self

            def messages(self):
                return Msgs()

        mails = inbox_fetch.fetch_gmail(make_box(provider="gmail_oauth"), 5, service=Svc())
        self.assertEqual([m.external_id for m in mails], ["<g1@x>"])


class LinkTests(TestCase):
    def test_match_ignores_case(self):
        u = User.objects.create_user(email="Ann@T.local", password="pw12345!")
        self.assertEqual(link_user(" ann@t.LOCAL "), (u, "address"))

    def test_no_match(self):
        self.assertEqual(link_user("nobody@t.local"), (None, "none"))
        self.assertEqual(link_user(""), (None, "none"))
        self.assertEqual(link_user("not-an-address"), (None, "none"))

    def test_staff_and_inactive_are_not_linked(self):
        User.objects.create_user(email="s@t.local", password="pw12345!", is_staff=True)
        User.objects.create_user(email="i@t.local", password="pw12345!", is_active=False)
        self.assertEqual(link_user("s@t.local")[1], "none")
        self.assertEqual(link_user("i@t.local")[1], "none")

    def test_multiple_matches_are_ambiguous(self):
        # The user table may forbid two rows that differ only by case, so the two matches are faked.
        qs_users = [User(email="d@t.local"), User(email="D@t.local")]
        with mock.patch("api.notifications.inbox_link.get_user_model") as gum:
            gum.return_value.objects.annotate.return_value.filter.return_value.__getitem__.return_value = qs_users
            self.assertEqual(link_user("d@t.local"), (None, "ambiguous"))


class StripTests(TestCase):
    def setUp(self):
        if not HAS_PARSER:
            self.skipTest("email-reply-parser is not installed")

    def test_removes_quoted_history(self):
        text = "Thanks, that fixed it.\n\nOn Mon, Dec 14, 2026 at 10:00 AM Ops <ops@t.local> wrote:\n> Try again\n> please"
        self.assertEqual(inbox_fetch.strip_quotes(text), "Thanks, that fixed it.")

    def test_removes_signature(self):
        self.assertEqual(inbox_fetch.strip_quotes("Yes please.\n\n--\nAnn\nUSAM learner"), "Yes please.")

    def test_plain_text_unchanged_and_empty(self):
        self.assertEqual(inbox_fetch.strip_quotes("Just a question"), "Just a question")
        self.assertEqual(inbox_fetch.strip_quotes(""), "")

    def test_length_capped(self):
        self.assertEqual(len(inbox_fetch.strip_quotes("a" * 50000)), inbox_fetch.MAX_BODY)


@override_settings(INBOX_FETCH_ENABLED=True)
class ViewTests(TestCase):
    LIST = "/api/v1/notifications/admin/inbox/messages/"
    SYNC = "/api/v1/notifications/admin/inbox/sync/"

    @classmethod
    def setUpTestData(cls):
        cls.staff = User.objects.create_user(email="staff@t.local", password="pw12345!", is_staff=True)
        cls.learner = User.objects.create_user(email="ann@t.local", password="pw12345!")
        cls.box = make_box(IMAP_SECRET)

    def as_user(self, user=None):
        c = APIClient()
        if user:
            c.force_authenticate(user)
        return c

    def test_anonymous_and_learner_denied(self):
        for user, codes in ((None, (401, 403)), (self.learner, (403,))):
            self.assertIn(self.as_user(user).get(self.LIST).status_code, codes)
            self.assertIn(self.as_user(user).post(self.SYNC, {"mailbox_id": self.box.pk}, format="json").status_code, codes)

    @override_settings(INBOX_FETCH_ENABLED=False)
    def test_flag_off_is_404_for_staff_but_denied_first_for_learner(self):
        self.assertEqual(self.as_user(self.staff).get(self.LIST).status_code, 404)
        self.assertEqual(self.as_user(self.learner).get(self.LIST).status_code, 403)

    def test_staff_lists_messages(self):
        inbox_fetch.store(self.box, [inbox_fetch.parse_raw(raw())])
        resp = self.as_user(self.staff).get(self.LIST)
        self.assertEqual(resp.status_code, 200)
        row = resp.json()["results"][0]
        self.assertEqual((row["sender_email"], row["user_id"], row["link_state"]), ("ann@t.local", self.learner.pk, "address"))

    def test_sync_runs_and_audits(self):
        with mock.patch("api.notifications.views_inbox.sync_mailbox", return_value={"new": 1, "linked": 1, "skipped": 0}) as sm:
            resp = self.as_user(self.staff).post(self.SYNC, {"mailbox_id": self.box.pk, "limit": 999}, format="json")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(sm.call_args[0][1], 50)  # capped
        from api.core.models import AdminAuditLog

        self.assertTrue(AdminAuditLog.objects.filter(object_id=str(self.box.pk), reason="inbox sync").exists())

    def test_sync_bad_input_and_read_error(self):
        c = self.as_user(self.staff)
        self.assertEqual(c.post(self.SYNC, {"mailbox_id": 99999}, format="json").status_code, 400)
        self.assertEqual(c.post(self.SYNC, {"mailbox_id": self.box.pk, "limit": "x"}, format="json").status_code, 400)
        with mock.patch("api.notifications.views_inbox.sync_mailbox", side_effect=inbox_fetch.InboxReadError("OSError")):
            self.assertEqual(c.post(self.SYNC, {"mailbox_id": self.box.pk}, format="json").status_code, 502)
