"""C5a: inbox fetch (fake IMAP), link, strip quotes, views. No network."""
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


def raw(mid="<a1@x>", sender="Ann <ann@t.local>", subject="Help", body="Hello team", refs="",
        date="Mon, 14 Dec 2026 10:00:00 +0000", auth="mx.t.local; dkim=pass header.d=t.local", headers=""):
    extra = f"References: {refs}\r\n" if refs else ""
    extra += f"Authentication-Results: {auth}\r\n" if auth else ""
    extra += headers
    return (f"Message-ID: {mid}\r\nFrom: {sender}\r\nTo: ops@t.local\r\nSubject: {subject}\r\n"
            f"Date: {date}\r\n{extra}Content-Type: text/plain; charset=utf-8\r\n\r\n{body}\r\n").encode()


class FakeImap:
    """Stands in for imapclient.IMAPClient."""
    mails = {}
    calls = []

    def __init__(self, host, port=None, ssl=True, ssl_context=None, timeout=None):
        FakeImap.calls = [("init", host, port, ssl)]
        FakeImap.context = ssl_context
        FakeImap.fetched = []

    def starttls(self, ssl_context=None):
        FakeImap.calls.append(("starttls", ssl_context is not None))

    def login(self, user, pw):
        FakeImap.calls.append(("login", user))

    def select_folder(self, name, readonly=False):
        FakeImap.calls.append(("select", name, readonly))

    def search(self, crit):
        return list(FakeImap.mails)

    def fetch(self, ids, parts):
        FakeImap.fetched.append((list(ids), list(parts)))
        if parts == ["RFC822.SIZE"]:
            return {i: {b"RFC822.SIZE": len(FakeImap.mails[i])} for i in ids}
        return {i: {b"BODY[]": FakeImap.mails[i]} for i in ids}

    def logout(self):
        FakeImap.calls.append(("logout",))


_BOX_COUNTER = [0]


def make_box(secret=None, provider="smtp"):
    _BOX_COUNTER[0] += 1
    box = GmailAccount.objects.create(name="Ops", email=f"ops{_BOX_COUNTER[0]}@t.local", provider=provider)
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


@override_settings(INBOX_AUTHSERV_ID="mx.t.local")
@mock.patch.object(inbox_fetch, "strip_quotes", side_effect=lambda t: t.strip())
class FetchTests(TestCase):
    def setUp(self):
        FakeImap.mails = {1: raw("<a1@x>"), 2: raw("<a2@x>", body="Second")}

    def test_fetch_reads_read_only_and_closes(self, _):
        box = make_box(IMAP_SECRET)
        res = inbox_fetch.fetch_imap(box, 10, client_factory=FakeImap)
        self.assertEqual(len(res.mails), 2)
        self.assertIn(("select", "INBOX", True), FakeImap.calls)
        self.assertEqual(FakeImap.calls[-1], ("logout",))
        self.assertEqual(FakeImap.calls[0][1:], ("imap.test.local", 993, True))
        self.assertIsNotNone(FakeImap.context)

    def test_starttls_uses_a_default_context(self, _):
        box = make_box(dict(IMAP_SECRET, imap_security="starttls", imap_port=143))
        inbox_fetch.fetch_imap(box, 10, client_factory=FakeImap)
        self.assertEqual(FakeImap.calls[0][1:], ("imap.test.local", 143, False))
        self.assertIn(("starttls", True), FakeImap.calls)
        self.assertTrue(FakeImap.context.check_hostname)

    def test_plain_imap_is_refused_before_connecting(self, _):
        FakeImap.calls = []
        for mode in ("none", "plain", "SSL ", 5):
            box = make_box(dict(IMAP_SECRET, imap_security=mode))
            with self.assertRaises(inbox_fetch.InboxReadError):
                inbox_fetch.fetch_imap(box, 5, client_factory=FakeImap)
            box.delete()
        self.assertEqual(FakeImap.calls, [])  # never connected

    def test_size_is_read_first_and_big_mail_never_downloaded(self, _):
        FakeImap.mails = {1: raw("<a1@x>"), 2: raw("<big@x>", body="x" * 50)}
        with mock.patch.object(inbox_fetch, "MAX_RAW", len(FakeImap.mails[1]) + 1):
            res = inbox_fetch.fetch_imap(make_box(IMAP_SECRET), 10, client_factory=FakeImap)
        self.assertEqual([m.external_id for m in res.mails], ["<a1@x>"])
        self.assertEqual(res.skipped, 1)
        self.assertEqual(FakeImap.fetched[0][1], ["RFC822.SIZE"])
        self.assertEqual(FakeImap.fetched[1], ([1], ["BODY.PEEK[]"]))

    def test_one_bad_mail_does_not_stop_the_run(self, _):
        FakeImap.mails = {1: raw("<a1@x>"), 2: raw("<a2@x>")}
        real = inbox_fetch.parse_raw
        calls = []

        def flaky(data):
            calls.append(1)
            if len(calls) == 1:
                raise ValueError("bad ann@t.local")
            return real(data)

        with mock.patch.object(inbox_fetch, "parse_raw", flaky):
            res = inbox_fetch.fetch_imap(make_box(IMAP_SECRET), 10, client_factory=FakeImap)
        self.assertEqual((len(res.mails), res.skipped), (1, 1))

    def test_one_bad_store_does_not_stop_the_run(self, _):
        box = make_box(IMAP_SECRET)
        mails = [inbox_fetch.parse_raw(raw("<s1@x>")), inbox_fetch.parse_raw(raw("<s2@x>"))]
        real = inbox_fetch.link_user
        n = []

        def flaky(*a, **k):
            n.append(1)
            if len(n) == 1:
                raise RuntimeError("boom")
            return real(*a, **k)

        with mock.patch.object(inbox_fetch, "link_user", flaky):
            counts = inbox_fetch.store(box, mails)
        self.assertEqual((counts["new"], counts["skipped"]), (1, 1))

    def test_connect_decrypt_and_port_errors_become_read_errors(self, _):
        box = make_box(IMAP_SECRET)

        def refuse(*a, **k):
            raise ConnectionRefusedError("x")

        with self.assertRaises(inbox_fetch.InboxReadError) as ctx:
            inbox_fetch.fetch_imap(box, 5, client_factory=refuse)
        self.assertEqual(str(ctx.exception), "ConnectionRefusedError")
        with mock.patch.object(GmailAccount, "get_secret", side_effect=ValueError("decrypt")):
            with self.assertRaises(inbox_fetch.InboxReadError):
                inbox_fetch.fetch_imap(box, 5, client_factory=FakeImap)
        for bad in ("abc", 0, 70000):
            bad_box = make_box(dict(IMAP_SECRET, imap_port=bad))
            with self.assertRaises(inbox_fetch.InboxReadError):
                inbox_fetch.fetch_imap(bad_box, 5, client_factory=FakeImap)
            bad_box.delete()

    def test_automated_and_bounce_mail_are_skipped(self, _):
        FakeImap.mails = {
            1: raw("<r1@x>", headers="Auto-Submitted: auto-replied\r\n"),
            2: raw("<r2@x>", sender="MAILER-DAEMON@t.local"),
            3: raw("<r3@x>", headers="Return-Path: <>\r\n"),
            4: raw("<r4@x>", headers="Auto-Submitted: no\r\n"),
        }
        res = inbox_fetch.fetch_imap(make_box(IMAP_SECRET), 10, client_factory=FakeImap)
        self.assertEqual([m.external_id for m in res.mails], ["<r4@x>"])
        self.assertEqual(res.skipped, 3)

    def test_limit_takes_newest(self, _):
        res = inbox_fetch.fetch_imap(make_box(IMAP_SECRET), 1, client_factory=FakeImap)
        self.assertEqual([m.external_id for m in res.mails], ["<a2@x>"])

    def test_imapclient_is_installed(self, _):
        from imapclient import IMAPClient

        self.assertTrue(callable(IMAPClient))

    def test_env_names_fill_missing_keys(self, _):
        box = make_box({"imap_password": "pw-not-real"})
        with mock.patch.dict("os.environ", {"IMAP_HOST": "env.test.local", "IMAP_PORT": "143"}):
            inbox_fetch.fetch_imap(box, 5, client_factory=FakeImap)
        self.assertEqual(FakeImap.calls[0][1:3], ("env.test.local", 143))

    def test_missing_host_or_password(self, _):
        no_host = make_box({"imap_password": "x"})
        no_pw = make_box({"imap_host": "h"})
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

        res = inbox_fetch.fetch_gmail(make_box(provider="gmail_oauth"), 5, service=Svc())
        self.assertEqual([m.external_id for m in res.mails], ["<g1@x>"])

    @override_settings(INBOX_GMAIL_READ_ENABLED=True)
    def test_gmail_bad_secret_is_a_read_error_and_bad_mail_is_skipped(self, _):
        with self.assertRaises(inbox_fetch.InboxReadError):
            inbox_fetch.fetch_gmail(make_box(provider="gmail_oauth"), 5)  # no secret

        class Svc:
            def users(self):
                return self

            def messages(self):
                return self

            def list(self, **kw):
                return self

            def get(self, **kw):
                return self

            def execute(self):
                return {"messages": [{"id": "g1"}], "raw": "!!!"}

        res = inbox_fetch.fetch_gmail(make_box(provider="gmail_oauth"), 5, service=Svc())
        self.assertEqual((res.mails, res.skipped), ([], 1))


class LinkTests(TestCase):
    def test_match_ignores_case(self):
        u = User.objects.create_user(email="Ann@T.local", password="pw12345!")
        self.assertEqual(link_user(" ann@t.LOCAL ", verified=True), (u, "address"))

    def test_unverified_sender_is_not_linked(self):
        User.objects.create_user(email="ann@t.local", password="pw12345!")
        self.assertEqual(link_user("ann@t.local"), (None, "unverified"))
        self.assertEqual(link_user("ann@t.local", verified=False), (None, "unverified"))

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


@override_settings(INBOX_AUTHSERV_ID="mx.t.local")
class SenderVerifyTests(TestCase):
    def parsed(self, **kw):
        return inbox_fetch.parse_raw(raw(**kw))

    def test_dkim_pass_for_from_domain(self):
        self.assertTrue(self.parsed(auth="mx.t.local; dkim=pass header.d=t.local").verified)

    def test_dkim_pass_for_parent_domain_of_a_subdomain_sender(self):
        self.assertTrue(self.parsed(sender="a@mail.t.local", auth="mx.t.local; dkim=pass header.d=t.local").verified)
        self.assertFalse(self.parsed(sender="a@t.local", auth="mx.t.local; dkim=pass header.d=mail.t.local").verified)

    def test_spf_pass_for_from_domain(self):
        self.assertTrue(self.parsed(auth="mx.t.local; spf=pass smtp.mailfrom=ann@t.local").verified)
        self.assertTrue(self.parsed(auth="mx.t.local; spf=pass smtp.mailfrom=t.local").verified)

    def test_pass_for_another_domain_does_not_count(self):
        self.assertFalse(self.parsed(auth="mx.t.local; dkim=pass header.d=evil.example").verified)
        self.assertFalse(self.parsed(auth="mx.t.local; spf=pass smtp.mailfrom=x@evil.example").verified)

    def test_pass_for_other_domain_next_to_a_fail_for_the_from_domain(self):
        # Two results in one header: the pass belongs to evil.example, the From domain failed.
        self.assertFalse(self.parsed(auth="mx.t.local; dkim=pass header.d=evil.example; dkim=fail header.d=t.local").verified)
        # A pass word in one result and a header.d in another must not be mixed.
        self.assertFalse(self.parsed(auth="mx.t.local; dkim=pass header.d=evil.example; spf=fail smtp.mailfrom=t.local header.d=t.local").verified)

    def test_wrong_authserv_id_is_unverified(self):
        self.assertFalse(self.parsed(auth="evil.example; dkim=pass header.d=t.local").verified)

    def test_unset_setting_means_nothing_is_verified(self):
        with override_settings(INBOX_AUTHSERV_ID=""):
            self.assertFalse(self.parsed(auth="mx.t.local; dkim=pass header.d=t.local").verified)

    def test_only_the_topmost_trusted_header_counts(self):
        top_fail = "Authentication-Results: mx.t.local; dkim=fail header.d=t.local\r\n"
        good = "Authentication-Results: mx.t.local; dkim=pass header.d=t.local\r\n"
        forged = "Authentication-Results: evil.example; dkim=pass header.d=t.local\r\n"
        self.assertFalse(self.parsed(auth="", headers=top_fail + good).verified)  # topmost trusted one failed
        self.assertTrue(self.parsed(auth="", headers=forged + good).verified)  # other server's header skipped
        self.assertFalse(self.parsed(auth="", headers=forged).verified)

    def test_comments_are_ignored(self):
        self.assertTrue(self.parsed(auth="mx.t.local (comment; dkim=fail); dkim=pass (good) header.d=t.local").verified)

    def test_fail_none_and_missing_header(self):
        self.assertFalse(self.parsed(auth="mx.t.local; dkim=fail header.d=t.local; spf=fail smtp.mailfrom=t.local").verified)
        self.assertFalse(self.parsed(auth="mx.t.local; dkim=none").verified)
        self.assertFalse(self.parsed(auth="").verified)

    def test_html_strip_is_fast_on_hostile_input(self):
        import time
        from email.message import EmailMessage

        msg = EmailMessage()
        msg["Message-ID"], msg["From"] = "<h@x>", "a@t.local"
        msg.set_content("<" * 200000, subtype="html")
        started = time.monotonic()
        text = inbox_fetch._text_of(msg)
        self.assertLess(time.monotonic() - started, 2)
        self.assertLessEqual(len(text), inbox_fetch.MAX_STRIP_INPUT + 10)

    def test_html_tags_are_removed(self):
        from email.message import EmailMessage

        msg = EmailMessage()
        msg.set_content("<p>Hello <b>team</b></p>", subtype="html")
        self.assertEqual(" ".join(inbox_fetch._text_of(msg).split()), "Hello team")

    def test_resync_does_not_bring_back_purged_mail(self):
        box = make_box(IMAP_SECRET)
        old = self.parsed(mid="<old@x>", date="Mon, 01 Jan 2024 10:00:00 +0000")
        counts = inbox_fetch.store(box, [old])
        self.assertEqual((counts["new"], counts["skipped"]), (0, 1))
        self.assertEqual(InboxMessage.objects.count(), 0)

    def test_bad_retention_value_does_not_crash_settings(self):
        from config.settings.base import _inbox_retention_days

        self.assertEqual(_inbox_retention_days("90"), 90)
        for bad in ("abc", "0", "-5", "1.5"):
            self.assertEqual(_inbox_retention_days(bad), 180)
        self.assertEqual(_inbox_retention_days(None), 180)

    def test_stored_link_follows_verification(self):
        box = make_box(IMAP_SECRET)
        ann = User.objects.create_user(email="ann@t.local", password="pw12345!")
        good = self.parsed(mid="<v1@x>")
        forged = self.parsed(mid="<v2@x>", auth="")
        inbox_fetch.store(box, [good, forged])
        self.assertEqual(InboxMessage.objects.get(external_id="<v1@x>").user, ann)
        bad = InboxMessage.objects.get(external_id="<v2@x>")
        self.assertEqual((bad.user, bad.link_state), (None, "unverified"))


class RetentionAndRegistryTests(TestCase):
    def setUp(self):
        self.box = make_box(IMAP_SECRET)

    def add(self, ext, days_old, user=None, sender="ann@t.local"):
        from datetime import timedelta
        from django.utils import timezone

        when = timezone.now() - timedelta(days=days_old)
        thread, _ = InboxThread.objects.get_or_create(mailbox=self.box, thread_key=ext)
        return InboxMessage.objects.create(thread=thread, mailbox=self.box, external_id=ext,
                                           sender_email=sender, received_at=when, user=user)

    def test_purge_deletes_old_mail_and_empty_threads(self):
        from django.core.management import call_command
        from io import StringIO

        self.add("<old@x>", 200)
        self.add("<new@x>", 5)
        out = StringIO()
        call_command("purge_inbox", "--dry-run", stdout=out)
        self.assertEqual(InboxMessage.objects.count(), 2)
        self.assertIn("would delete 1 messages", out.getvalue())
        call_command("purge_inbox", stdout=out)  # default 180 days
        self.assertEqual(list(InboxMessage.objects.values_list("external_id", flat=True)), ["<new@x>"])
        self.assertEqual(InboxThread.objects.count(), 1)

    @override_settings(INBOX_RETENTION_DAYS=3)
    def test_setting_and_days_option(self):
        from django.core.management import call_command, CommandError
        from io import StringIO

        self.add("<a@x>", 5)
        call_command("purge_inbox", stdout=StringIO())
        self.assertEqual(InboxMessage.objects.count(), 0)
        with self.assertRaises(CommandError):
            call_command("purge_inbox", "--days", "0", stdout=StringIO())

    def test_registry_finds_unlinked_mail_by_sender_address(self):
        from services import learner_data_registry as reg

        ann = User.objects.create_user(email="Ann@T.local", password="pw12345!")
        linked = self.add("<l@x>", 1, user=ann)
        unlinked = self.add("<u@x>", 1, sender="ann@t.local")
        self.add("<o@x>", 1, sender="other@t.local")
        rows = reg.collect_learner_rows(ann)
        self.assertEqual(list(rows["notifications.InboxMessage"]), [linked])
        self.assertEqual(set(rows["notifications.InboxMessage#sender_email"]), {linked, unlinked})


    def test_export_then_erase_removes_linked_and_unlinked_mail(self):
        from services import learner_data_registry as reg

        ann = User.objects.create_user(email="ann@t.local", password="pw12345!")
        bob = User.objects.create_user(email="bob@t.local", password="pw12345!")
        self.add("<l@x>", 1, user=ann)
        self.add("<u1@x>", 1, sender="ANN@t.local")  # unlinked, other letter case
        self.add("<u2@x>", 1, sender="ann@t.local")
        self.add("<b@x>", 1, user=bob, sender="bob@t.local")
        rows = reg.collect_learner_rows(ann)
        exported = set()
        for key, qs in rows.items():  # a manual export reads every key, labels or `Model#field`
            exported |= {m.external_id for m in qs} if key.startswith("notifications.InboxMessage") else set()
        self.assertEqual(exported, {"<l@x>", "<u1@x>", "<u2@x>"})
        deleted = reg.erase_sender_rows(ann)
        self.assertEqual(deleted, {"notifications.InboxMessage#sender_email": 3})
        ann.delete()
        left = set(InboxMessage.objects.values_list("external_id", flat=True))
        self.assertEqual(left, {"<b@x>"})

    def test_erase_with_no_email_does_nothing(self):
        from services import learner_data_registry as reg

        self.add("<u@x>", 1, sender="ann@t.local")
        self.assertEqual(reg.erase_sender_rows(User(email="")), {})
        self.assertEqual(InboxMessage.objects.count(), 1)


class StripTests(TestCase):
    def test_input_is_capped_before_parsing(self):
        with mock.patch("email_reply_parser.EmailReplyParser.parse_reply", return_value="ok") as pr:
            inbox_fetch.strip_quotes("a" * 300000)
        self.assertEqual(len(pr.call_args[0][0]), inbox_fetch.MAX_STRIP_INPUT)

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


@override_settings(INBOX_FETCH_ENABLED=True, INBOX_AUTHSERV_ID="mx.t.local")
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
        self.assertEqual((row["sender_email"], row["user_id"], row["link_state"]), ("a***@t.local", self.learner.pk, "address"))  # C6 fix1: staff see the masked sender

    def test_sync_runs_and_audits(self):
        with mock.patch("api.notifications.views_inbox.sync_mailbox", return_value={"new": 1, "linked": 1, "skipped": 0}) as sm:
            resp = self.as_user(self.staff).post(self.SYNC, {"mailbox_id": self.box.pk, "limit": 999}, format="json")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(sm.call_args[0][1], 50)  # capped
        from api.core.models import AdminAuditLog

        self.assertTrue(AdminAuditLog.objects.filter(object_id=str(self.box.pk), reason="inbox sync").exists())

    def test_list_filters_offset_and_created_at(self):
        other = make_box(IMAP_SECRET)
        inbox_fetch.store(self.box, [inbox_fetch.parse_raw(raw("<f1@x>")), inbox_fetch.parse_raw(raw("<f2@x>"))])
        inbox_fetch.store(other, [inbox_fetch.parse_raw(raw("<f3@x>"))])
        c = self.as_user(self.staff)
        body = c.get(self.LIST, {"mailbox": other.pk}).json()
        self.assertEqual((body["count"], len(body["results"])), (1, 1))
        self.assertIn("created_at", body["results"][0])
        body = c.get(self.LIST, {"offset": 2}).json()
        self.assertEqual((body["count"], len(body["results"])), (3, 1))
        self.assertEqual(c.get(self.LIST, {"user": self.learner.pk}).json()["count"], 3)
        thread = InboxMessage.objects.get(external_id="<f1@x>").thread_id
        self.assertEqual(c.get(self.LIST, {"thread": thread}).json()["count"], 1)
        bad = c.get(self.LIST, {"offset": "x"})
        self.assertEqual((bad.status_code, bad.json()["code"]), (400, "bad_offset"))
        self.assertEqual(c.get(self.LIST, {"user": "x"}).status_code, 400)

    def test_read_error_is_502_with_english_and_arabic_text(self):
        with mock.patch("api.notifications.views_inbox.sync_mailbox", side_effect=inbox_fetch.InboxReadError("OSError")):
            resp = self.as_user(self.staff).post(self.SYNC, {"mailbox_id": self.box.pk}, format="json")
        body = resp.json()
        self.assertEqual((resp.status_code, body["code"]), (502, "mailbox_read_failed"))
        self.assertTrue(body["detail"] and body["detail_ar"])

    def test_real_sync_with_bad_secret_is_502_not_500(self):
        with mock.patch.object(GmailAccount, "get_secret", side_effect=ValueError("decrypt")):
            resp = self.as_user(self.staff).post(self.SYNC, {"mailbox_id": self.box.pk}, format="json")
        self.assertEqual(resp.status_code, 502)

    def test_sync_bad_input_and_read_error(self):
        c = self.as_user(self.staff)
        self.assertEqual(c.post(self.SYNC, {"mailbox_id": 99999}, format="json").status_code, 400)
        self.assertEqual(c.post(self.SYNC, {"mailbox_id": self.box.pk, "limit": "x"}, format="json").status_code, 400)
        with mock.patch("api.notifications.views_inbox.sync_mailbox", side_effect=inbox_fetch.InboxReadError("OSError")):
            self.assertEqual(c.post(self.SYNC, {"mailbox_id": self.box.pk}, format="json").status_code, 502)
