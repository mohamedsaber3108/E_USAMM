"""Mailbox pools: assignment by rule, flag off unchanged, staff API (404 off, 403 learner, audit)."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog
from api.notifications import inbox_fetch
from api.notifications.models_inbox import InboxMessage, MailboxPool
from api.notifications.tests_inbox import make_box, raw

User = get_user_model()
URL = "/api/v1/notifications/admin/mailbox-pools/"


def store(box, *ids):
    return inbox_fetch.store(box, [inbox_fetch.parse_raw(raw(f"<{i}@x>")) for i in ids])


def make_pool(routing="round_robin", boxes=3, **kw):
    pool = MailboxPool.objects.create(name=f"P{MailboxPool.objects.count()}", routing=routing, **kw)
    members = [make_box() for _ in range(boxes)]
    pool.members.set(members)
    return pool, members


@override_settings(MAILBOX_POOLS_ENABLED=True)
class AssignTests(TestCase):
    def test_round_robin_cycles_members(self):
        pool, (a, b, c) = make_pool()
        store(a, "m1", "m2", "m3", "m4")
        got = list(InboxMessage.objects.order_by("id").values_list("handler_mailbox", flat=True))
        self.assertEqual(got, [a.pk, b.pk, c.pk, a.pk])
        self.assertEqual(set(InboxMessage.objects.values_list("pool", flat=True)), {pool.pk})

    def test_least_open_picks_fewest_and_skips_handled(self):
        pool, (a, b, c) = make_pool("least_open")
        store(a, "m1")  # a is lowest id, all empty
        store(a, "m2")  # a has 1 open, so b
        store(a, "m3")  # then c
        got = list(InboxMessage.objects.order_by("id").values_list("handler_mailbox", flat=True))
        self.assertEqual(got, [a.pk, b.pk, c.pk])
        InboxMessage.objects.filter(handler_mailbox=a).update(status="handled")
        store(a, "m4")
        self.assertEqual(InboxMessage.objects.order_by("id").last().handler_mailbox_id, a.pk)

    def test_inactive_and_paused_members_are_skipped(self):
        pool, (a, b, c) = make_pool()
        b.is_active = False
        b.save()
        c.paused_until = timezone.now() + timedelta(hours=1)
        c.save()
        store(a, "m1", "m2")
        self.assertEqual(set(InboxMessage.objects.values_list("handler_mailbox", flat=True)), {a.pk})

    def test_inactive_pool_and_non_member_leave_mail_unassigned(self):
        pool, (a, _b, _c) = make_pool(is_active=False)
        outsider = make_box()
        store(a, "m1")
        store(outsider, "m2")
        self.assertEqual(set(InboxMessage.objects.values_list("pool", "handler_mailbox")), {(None, None)})


class OffTests(TestCase):
    @override_settings(MAILBOX_POOLS_ENABLED=False)
    def test_off_changes_nothing(self):
        pool, (a, _b, _c) = make_pool()
        counts = store(a, "m1", "m2")
        self.assertEqual(counts["new"], 2)
        self.assertEqual(set(InboxMessage.objects.values_list("pool", "handler_mailbox")), {(None, None)})
        pool.refresh_from_db()
        self.assertEqual(pool.rr_cursor, 0)


class ApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff = User.objects.create_user(email="staff@t.local", password="pw12345!", is_staff=True)
        cls.learner = User.objects.create_user(email="ann@t.local", password="pw12345!")

    def setUp(self):
        cache.clear()  # the anon request below must not leave throttle counts for later test modules

    def tearDown(self):
        cache.clear()

    def as_user(self, user=None):
        c = APIClient()
        if user:
            c.force_authenticate(user)
        return c

    @override_settings(MAILBOX_POOLS_ENABLED=False)
    def test_flag_off_is_404_for_staff_and_denied_first_for_learner(self):
        self.assertEqual(self.as_user(self.staff).get(URL).status_code, 404)
        self.assertEqual(self.as_user(self.staff).post(URL, {"name": "x"}, format="json").status_code, 404)
        self.assertEqual(self.as_user(self.learner).get(URL).status_code, 403)

    @override_settings(MAILBOX_POOLS_ENABLED=True)
    def test_anonymous_and_learner_denied(self):
        self.assertIn(self.as_user().get(URL).status_code, (401, 403))
        self.assertEqual(self.as_user(self.learner).get(URL).status_code, 403)
        self.assertEqual(self.as_user(self.learner).post(URL, {"name": "x"}, format="json").status_code, 403)

    @override_settings(MAILBOX_POOLS_ENABLED=True)
    def test_create_edit_deactivate_are_audited_and_no_delete(self):
        a, b = make_box(), make_box()
        c = self.as_user(self.staff)
        resp = c.post(URL, {"name": "Support", "routing": "least_open", "member_ids": [a.pk, b.pk]}, format="json")
        self.assertEqual(resp.status_code, 201)
        pid = resp.json()["id"]
        self.assertEqual([m["id"] for m in resp.json()["members"]], [a.pk, b.pk])
        self.assertTrue(AdminAuditLog.objects.filter(model_name="MailboxPool", object_id=str(pid), action="create").exists())
        resp = c.patch(f"{URL}{pid}/", {"member_ids": [b.pk], "is_active": False}, format="json")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual((resp.json()["is_active"], len(resp.json()["members"])), (False, 1))
        self.assertTrue(AdminAuditLog.objects.filter(model_name="MailboxPool", object_id=str(pid), action="update").exists())
        self.assertEqual(c.delete(f"{URL}{pid}/").status_code, 405)
        self.assertEqual(len(c.get(URL).json()["results"]), 1)

    @override_settings(MAILBOX_POOLS_ENABLED=True)
    def test_bad_input_is_refused(self):
        c = self.as_user(self.staff)
        for body in ({}, {"name": " "}, {"name": "x", "routing": "random"}, {"name": "x", "member_ids": [9999]},
                     {"name": "x", "member_ids": "1"}, {"name": "x", "is_active": "yes"}):
            self.assertEqual(c.post(URL, body, format="json").status_code, 400, body)
        self.assertEqual(MailboxPool.objects.count(), 0)
        c.post(URL, {"name": "dup"}, format="json")
        self.assertEqual(c.post(URL, {"name": "dup"}, format="json").status_code, 409)
        self.assertEqual(c.patch(f"{URL}99999/", {"name": "z"}, format="json").status_code, 404)
