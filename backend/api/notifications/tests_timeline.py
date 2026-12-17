"""C3: communication timeline. Entries on send and inbox store, none for unverified mail, staff-only read."""
from datetime import timedelta
from io import StringIO
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.notifications import inbox_fetch, mail_pause, outbox, timeline
from api.notifications.inbox_fetch import RawMail
from api.notifications.models import OutboxEmail
from api.notifications.models_timeline import TimelineEntry
from api.notifications.tests_inbox import make_box, setUpModule, tearDownModule  # noqa: F401  (secret key)
from services import learner_data_registry

User = get_user_model()
SEND_PATH = "services.notification_service.NotificationService.send_email_with_retry"
URL = "/api/v1/notifications/admin/users/{}/timeline/"


def mk(n, **kw):
    return User.objects.create_user(email=f"c3{n}@example.test", password="pw-not-secret-1", **kw)


def queued(user, key, subject="Hello subject"):
    return OutboxEmail.objects.create(
        user=user, category="program", subject=subject, mode="auto", status="queued", idempotency_key=key,
        html_content="<p>SECRET BODY</p>", text_content="SECRET BODY")


def rawmail(mid, sender, verified, when=None):
    return RawMail(external_id=mid, thread_key=mid, sender=sender, subject="Need help", body="SECRET REPLY",
                   received_at=when or timezone.now(), verified=verified)


class WriteTests(TestCase):
    def setUp(self):
        self.staff = mk(1, is_staff=True)
        self.ann = mk(2)
        for target, kw in ((SEND_PATH, {"return_value": True}),
                           ("services.notification_service.marketing_blocked", {"return_value": False})):
            p = mock.patch(target, **kw)
            p.start()
            self.addCleanup(p.stop)

    def test_sent_mail_writes_one_entry_without_body(self):
        row = queued(self.ann, "k1")
        self.assertEqual(outbox.release(row.pk), "sent")
        outbox.release(row.pk)  # second call: sent rows are skipped
        entry = TimelineEntry.objects.get()
        self.assertEqual((entry.user, entry.kind, entry.source_type, entry.source_id, entry.summary),
                         (self.ann, "mail_sent", "outbox", row.pk, "Hello subject"))
        self.assertNotIn("SECRET", " ".join(str(v) for v in timeline.present(entry).values()))

    def test_failed_send_and_staff_recipient_write_nothing(self):
        row = queued(self.ann, "k1")
        with mock.patch(SEND_PATH, return_value=False):
            self.assertEqual(outbox.release(row.pk), "failed")
        outbox.release(queued(self.staff, "k2").pk)  # digest-style mail to staff
        self.assertEqual(TimelineEntry.objects.count(), 0)

    def test_pause_writes_one_held_entry_per_row(self):
        row = queued(self.ann, "k1")
        mail_pause.pause("global", self.staff, "check")
        outbox.release(row.pk)
        outbox.release(row.pk)
        self.assertEqual(list(TimelineEntry.objects.values_list("kind", flat=True)), ["mail_held"])
        mail_pause.resume("global", self.staff)
        outbox.release(row.pk)
        self.assertEqual(sorted(TimelineEntry.objects.values_list("kind", flat=True)), ["mail_held", "mail_sent"])

    def test_a_failing_timeline_write_never_breaks_the_send(self):
        row = queued(self.ann, "k1")
        with mock.patch.object(TimelineEntry.objects, "get_or_create", side_effect=RuntimeError("db")):
            self.assertEqual(outbox.release(row.pk), "sent")
        row.refresh_from_db()
        self.assertEqual(row.status, "sent")

    @override_settings(INBOX_AUTHSERV_ID="mx.t.local")
    def test_inbox_store_writes_only_for_linked_and_verified_mail(self):
        box = make_box()
        inbox_fetch.store(box, [
            rawmail("<v@x>", self.ann.email, True),
            rawmail("<u@x>", self.ann.email, False),       # unverified: stays off
            rawmail("<n@x>", "nobody@example.test", True),  # no learner
        ])
        entry = TimelineEntry.objects.get()
        self.assertEqual((entry.user, entry.kind, entry.source_type), (self.ann, "inbox_message", "inbox"))
        from api.notifications.models_inbox import InboxMessage
        self.assertEqual(entry.source_id, InboxMessage.objects.get(external_id="<v@x>").pk)
        self.assertNotIn("SECRET", entry.summary)
        self.assertEqual(InboxMessage.objects.count(), 3)  # storing is unchanged

    def test_labels_exist_in_both_languages(self):
        for kind, _ in TimelineEntry.KINDS:
            en, ar = timeline.LABELS[kind]
            self.assertTrue(en and ar)


class ReadAndPrivacyTests(TestCase):
    def setUp(self):
        self.staff = mk(1, is_staff=True)
        self.ann = mk(2)
        self.bob = mk(3)

    def add(self, user, n, kind="mail_sent", src="outbox", ago=0):
        return TimelineEntry.objects.create(
            user=user, kind=kind, source_type=src, source_id=n, summary=f"s{n}",
            occurred_at=timezone.now() - timedelta(days=ago))

    def get(self, who, target, **q):
        c = APIClient()
        if who:
            c.force_authenticate(who)
        return c.get(URL.format(target.pk if hasattr(target, "pk") else target), q)

    def test_permissions_and_object_checks(self):
        self.add(self.ann, 1)
        self.assertIn(self.get(None, self.ann).status_code, (401, 403))
        self.assertEqual(self.get(self.bob, self.ann).status_code, 403)
        self.assertEqual(self.get(self.staff, 99999).status_code, 404)
        self.assertEqual(self.get(self.staff, self.staff).status_code, 404)  # staff are not learners
        self.assertEqual(self.get(self.staff, self.ann).status_code, 200)

    def test_newest_first_and_only_this_learner(self):
        self.add(self.ann, 1, ago=5)
        self.add(self.ann, 2, ago=1)
        self.add(self.ann, 3, ago=3)
        self.add(self.bob, 4, ago=0)
        body = self.get(self.staff, self.ann).json()
        self.assertEqual([r["summary"] for r in body["results"]], ["s2", "s3", "s1"])
        self.assertEqual(body["count"], 3)
        self.assertTrue(body["results"][0]["label_en"] and body["results"][0]["label_ar"])

    def test_kind_filter_and_bad_offset(self):
        self.add(self.ann, 1)
        self.add(self.ann, 2, kind="inbox_message", src="inbox")
        self.assertEqual(self.get(self.staff, self.ann, kind="inbox_message").json()["count"], 1)
        self.assertEqual(self.get(self.staff, self.ann, offset="x").status_code, 400)

    def test_registry_export_and_erase(self):
        self.add(self.ann, 1)
        self.add(self.bob, 2)
        self.assertIn(("notifications.TimelineEntry", "user"), learner_data_registry.LEARNER_DATA)
        rows = learner_data_registry.collect_learner_rows(self.ann)
        self.assertEqual([e.source_id for e in rows["notifications.TimelineEntry"]], [1])
        self.ann.delete()
        self.assertEqual(list(TimelineEntry.objects.values_list("source_id", flat=True)), [2])

    @override_settings(INBOX_RETENTION_DAYS=30)
    def test_inbox_entries_follow_retention_but_mail_entries_stay(self):
        self.add(self.ann, 1, kind="inbox_message", src="inbox", ago=40)
        self.add(self.ann, 2, kind="inbox_message", src="inbox", ago=5)
        self.add(self.ann, 3, kind="mail_sent", src="outbox", ago=400)
        out = StringIO()
        call_command("purge_inbox", "--dry-run", stdout=out)
        self.assertIn("would delete 1 timeline entries", out.getvalue())
        self.assertEqual(TimelineEntry.objects.count(), 3)
        call_command("purge_inbox", stdout=StringIO())
        self.assertEqual(sorted(TimelineEntry.objects.values_list("source_id", flat=True)), [2, 3])
