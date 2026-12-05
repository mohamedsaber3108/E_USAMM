"""EDU-ADM-22 part 1: timeline, notes, time-limited grants, why access."""

import threading
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.cache import cache
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from rest_framework.test import APIClient

from api.admin_ai.models import FeatureGrant, UserNote
from api.core.models import AdminAuditLog

User = get_user_model()
BASE = "/api/v1/admin/users/%d/"


class _Fixture(TestCase):
    def setUp(self):
        cache.clear()
        self.root = User.objects.create_user(email="root@t.com", password="pw12345!", is_staff=True, is_superuser=True)
        self.staff = User.objects.create_user(email="staff@t.com", password="pw12345!", is_staff=True)
        self.learner = User.objects.create_user(email="learner@t.com", password="pw12345!")

    def client_for(self, user):
        c = APIClient()
        c.force_authenticate(user)
        return c

    def url(self, tail=""):
        return BASE % self.learner.pk + tail

    def grant(self, client=None, **data):
        body = {"key": "ai_coach", "reason": "pilot class", "days": 7}
        body.update(data)
        return (client or self.client_for(self.root)).post(self.url("grants/"), body, format="json")


class AdminUsersPart1(_Fixture):
    # -- access rules
    def test_a_learner_reaches_none_of_it(self):
        c = self.client_for(self.learner)
        for tail in ("timeline/", "notes/", "grants/", "access/"):
            self.assertEqual(c.get(self.url(tail)).status_code, 403, tail)
        self.assertEqual(c.post(self.url("notes/"), {"text": "x"}, format="json").status_code, 403)

    def test_staff_can_read_and_add_notes_but_not_grant(self):
        c = self.client_for(self.staff)
        for tail in ("timeline/", "notes/", "grants/", "access/"):
            self.assertEqual(c.get(self.url(tail)).status_code, 200, tail)
        self.assertEqual(c.post(self.url("notes/"), {"text": "called about invoice"}, format="json").status_code, 201)
        self.assertEqual(self.grant(c).status_code, 403)
        self.assertFalse(FeatureGrant.objects.exists())

    def test_unknown_user_is_404(self):
        self.assertEqual(self.client_for(self.staff).get(BASE % 999999 + "timeline/").status_code, 404)

    # -- notes
    def test_a_note_is_stored_with_its_author_and_audited(self):
        r = self.client_for(self.staff).post(self.url("notes/"), {"text": "  asked for a refund  "}, format="json")
        self.assertEqual(r.status_code, 201)
        note = UserNote.objects.get()
        self.assertEqual((note.text, note.author), ("asked for a refund", self.staff))
        row = AdminAuditLog.objects.get(action="note_added")
        self.assertEqual((row.user, row.object_id, row.changes), (self.staff, str(self.learner.pk), {"note_id": note.id}))

    def test_bad_note_text_is_400(self):
        c = self.client_for(self.staff)
        for text in ("", "   ", "x" * 2001, 5, None):
            self.assertEqual(c.post(self.url("notes/"), {"text": text}, format="json").status_code, 400, repr(text))
        self.assertFalse(UserNote.objects.exists())

    # -- grants
    def test_a_superuser_grant_has_a_reason_an_end_and_an_audit_row(self):
        r = self.grant()
        self.assertEqual(r.status_code, 201)
        g = FeatureGrant.objects.get()
        self.assertEqual((g.key, g.reason, g.granted_by), ("ai_coach", "pilot class", self.root))
        self.assertAlmostEqual((g.expires_at - timezone.now()).total_seconds(), 7 * 86400, delta=60)
        row = AdminAuditLog.objects.get(action="grant_added")
        self.assertEqual(row.changes["key"], "ai_coach")
        self.assertEqual(row.object_id, str(self.learner.pk))

    def test_bad_grants_are_refused(self):
        for data in ({"key": "admin"}, {"key": ""}, {"reason": "x"}, {"reason": "y" * 301}, {"days": 0},
                     {"days": 91}, {"days": True}, {"days": "7"}):
            self.assertEqual(self.grant(**data).status_code, 400, data)
        self.assertFalse(FeatureGrant.objects.exists())

    def test_no_grant_to_yourself(self):
        r = self.client_for(self.root).post(BASE % self.root.pk + "grants/",
                                            {"key": "ai_coach", "reason": "me", "days": 1}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_a_grant_expires(self):
        self.grant()
        access = self.client_for(self.staff).get(self.url("access/")).data
        self.assertEqual([r["code"] for r in access["reasons"]], ["grant"])
        FeatureGrant.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        access = self.client_for(self.staff).get(self.url("access/")).data
        self.assertEqual(access["reasons"], [])
        self.assertIsNone({m["key"]: m for m in access["modules"]}["ai_coach"]["granted_until"])
        self.assertFalse(FeatureGrant.objects.get().is_active())

    def test_revoke_ends_a_grant_once_and_is_audited(self):
        gid = self.grant().data["id"]
        c = self.client_for(self.root)
        self.assertEqual(self.client_for(self.staff).post(self.url(f"grants/{gid}/revoke/")).status_code, 403)
        r = c.post(self.url(f"grants/{gid}/revoke/"))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.data["active"])
        c.post(self.url(f"grants/{gid}/revoke/"))
        self.assertEqual(AdminAuditLog.objects.filter(action="grant_revoked").count(), 1)
        self.assertEqual(self.client_for(self.staff).get(self.url("access/")).data["reasons"], [])

    def test_a_grant_of_another_users_id_is_404(self):
        gid = self.grant().data["id"]
        url = BASE % self.staff.pk + f"grants/{gid}/revoke/"
        self.assertEqual(self.client_for(self.root).post(url).status_code, 404)

    # -- no role change by grant or payment
    def test_grants_and_payments_never_change_a_role(self):
        from api.payments.models import Order

        self.grant()
        Order.objects.create(user=self.learner, item_type="course", amount=Decimal("100.00"), currency="EGP",
                             provider="manual", status="paid")
        self.learner.refresh_from_db()
        self.assertEqual((self.learner.is_staff, self.learner.is_superuser, self.learner.groups.count()),
                         (False, False, 0))
        codes = [r["code"] for r in self.client_for(self.staff).get(self.url("access/")).data["reasons"]]
        self.assertNotIn("staff", codes)

    # -- why access
    def test_why_access_names_roles_groups_and_suspension(self):
        self.learner.is_active = False
        self.learner.save()
        self.learner.groups.add(Group.objects.create(name="Mentors"))
        data = self.client_for(self.staff).get(self.url("access/")).data
        self.assertEqual(data["reasons"], [{"code": "suspended"}, {"code": "group", "name": "Mentors"}])
        self.assertFalse(data["grants_enforced"])
        root = self.client_for(self.staff).get(BASE % self.root.pk + "access/").data
        self.assertEqual([r["code"] for r in root["reasons"]], ["superuser", "staff"])

    # -- timeline
    def test_timeline_merges_account_and_admin_events_newest_first(self):
        self.client_for(self.staff).post(self.url("notes/"), {"text": "hello"}, format="json")
        self.grant()
        events = self.client_for(self.staff).get(self.url("timeline/")).data["events"]
        kinds = [e["kind"] for e in events]
        self.assertIn("joined", kinds)
        self.assertIn("admin_note_added", kinds)
        self.assertIn("admin_grant_added", kinds)
        self.assertEqual([e["at"] for e in events], sorted((e["at"] for e in events), reverse=True))
        self.assertEqual(next(e for e in events if e["kind"] == "admin_grant_added")["by"], "root@t.com")


class AdminUsersPart1ReviewFindings(_Fixture):
    """Security review of #72: timeline detail allowlist, rollback, anonymous, cap, inactive superuser."""

    def test_timeline_drops_audit_detail_keys_not_on_the_allowlist(self):
        AdminAuditLog.objects.create(user=self.root, action="update", model_name="User", object_id=str(self.learner.pk),
                                     changes={"is_active": {"from": True, "to": False}, "token": "secret-value",
                                              "ip": "203.0.113.9", "email": "x@y.z"})
        events = self.client_for(self.staff).get(self.url("timeline/")).data["events"]
        row = next(e for e in events if e["kind"] == "admin_update")
        self.assertEqual(row["changes"], {"is_active": {"from": True, "to": False}})
        self.assertNotIn("secret-value", str(events))
        self.assertNotIn("amount", str(events))

    def test_django_admin_rows_named_user_in_lower_case_are_on_the_timeline_without_free_text(self):
        AdminAuditLog.objects.create(user=self.root, action="update", model_name="user", object_id=str(self.learner.pk),
                                     changes={"message": "Changed phone to 0100 000 0000."})
        events = self.client_for(self.staff).get(self.url("timeline/")).data["events"]
        row = next(e for e in events if e["kind"] == "admin_update")
        self.assertEqual((row["by"], row["changes"]), ("root@t.com", {}))
        self.assertNotIn("0100", str(events))

    def test_timeline_is_capped_at_100(self):
        AdminAuditLog.objects.bulk_create([
            AdminAuditLog(user=self.root, action="update", model_name="User", object_id=str(self.learner.pk))
            for _ in range(130)
        ])
        data = self.client_for(self.staff).get(self.url("timeline/")).data
        self.assertEqual((len(data["events"]), data["limit"]), (100, 100))

    def test_anonymous_is_401(self):
        c = APIClient()
        for tail in ("timeline/", "notes/", "grants/", "access/"):
            self.assertEqual(c.get(self.url(tail)).status_code, 401, tail)
        self.assertEqual(c.post(self.url("grants/"), {}, format="json").status_code, 401)

    def test_an_inactive_superuser_cannot_grant(self):
        self.root.is_active = False
        self.root.save()
        self.assertEqual(self.grant().status_code, 403)

    def test_a_failed_audit_write_rolls_back_the_note_and_the_grant(self):
        from unittest import mock

        with mock.patch("api.admin_ai.views_users.record", side_effect=RuntimeError("audit down")):
            c = self.client_for(self.root)
            c.raise_request_exception = False
            self.assertEqual(c.post(self.url("notes/"), {"text": "hi"}, format="json").status_code, 500)
            self.assertEqual(self.grant(c).status_code, 500)
        self.assertFalse(UserNote.objects.exists())
        self.assertFalse(FeatureGrant.objects.exists())

    def test_a_failed_audit_write_rolls_back_a_revoke(self):
        from unittest import mock

        gid = self.grant().data["id"]
        with mock.patch("api.admin_ai.views_users.record", side_effect=RuntimeError("audit down")):
            c = self.client_for(self.root)
            c.raise_request_exception = False
            self.assertEqual(c.post(self.url(f"grants/{gid}/revoke/")).status_code, 500)
        self.assertIsNone(FeatureGrant.objects.get().revoked_at)


class AdminUsersLowsFollowUp(_Fixture):
    """Judges' lows on #72: one active grant per module, expiry re-checked at call time."""

    def test_a_second_active_grant_of_the_same_module_is_409(self):
        self.assertEqual(self.grant().status_code, 201)
        r = self.grant(days=30)
        self.assertEqual((r.status_code, r.data["code"]), (409, "grant_exists"))
        self.assertEqual(FeatureGrant.objects.count(), 1)
        self.assertEqual(AdminAuditLog.objects.filter(action="grant_added").count(), 1)
        self.assertEqual(self.grant(key="practice").status_code, 201)

    def test_after_revoke_or_expiry_a_new_grant_is_allowed(self):
        gid = self.grant().data["id"]
        self.client_for(self.root).post(self.url(f"grants/{gid}/revoke/"))
        self.assertEqual(self.grant().status_code, 201)
        FeatureGrant.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.grant().status_code, 201)

    def test_user_has_grant_rechecks_expiry_and_revoke_on_every_call(self):
        from api.admin_ai.models import user_has_grant

        self.assertFalse(user_has_grant(self.learner, "ai_coach"))
        gid = self.grant().data["id"]
        self.assertTrue(user_has_grant(self.learner, "ai_coach"))
        self.assertFalse(user_has_grant(self.learner, "practice"))
        later = timezone.now() + timedelta(days=8)
        self.assertFalse(user_has_grant(self.learner, "ai_coach", now=later))
        self.client_for(self.root).post(self.url(f"grants/{gid}/revoke/"))
        self.assertFalse(user_has_grant(self.learner, "ai_coach"))

    def test_anonymous_never_has_a_grant(self):
        from django.contrib.auth.models import AnonymousUser

        from api.admin_ai.models import user_has_grant

        self.assertFalse(user_has_grant(AnonymousUser(), "ai_coach"))

    def test_a_suspended_user_has_no_grant(self):
        from api.admin_ai.models import user_has_grant

        self.grant()
        self.learner.is_active = False
        self.learner.save()
        self.assertFalse(user_has_grant(self.learner, "ai_coach"))

    def test_grant_reason_free_text_is_not_on_the_timeline(self):
        self.grant(reason="secret pilot reason")
        events = self.client_for(self.staff).get(self.url("timeline/")).data["events"]
        row = next(e for e in events if e["kind"] == "admin_grant_added")
        self.assertNotIn("reason", row["changes"])
        self.assertNotIn("secret pilot reason", str(events))


class AdminUsersConcurrentGrants(TransactionTestCase):
    """Two grants of one module sent at once: the user-row lock lets only one through."""

    def test_only_one_active_grant_is_created_under_parallel_requests(self):
        from django.db import connection, connections

        if connection.vendor != "postgresql":
            self.skipTest("needs PostgreSQL: SQLite has no row locks, so select_for_update does nothing")
        root = User.objects.create_user(email="root@t.com", password="pw12345!", is_staff=True, is_superuser=True)
        learner = User.objects.create_user(email="learner@t.com", password="pw12345!")
        url = BASE % learner.pk + "grants/"
        n = 6
        barrier = threading.Barrier(n)
        codes = []

        def worker():
            try:
                c = APIClient()
                c.force_authenticate(root)
                barrier.wait(timeout=10)
                codes.append(c.post(url, {"key": "ai_coach", "reason": "pilot class", "days": 7}, format="json").status_code)
            finally:
                connections.close_all()

        threads = [threading.Thread(target=worker) for _ in range(n)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=30)
        self.assertEqual(sorted(codes), [201] + [409] * (n - 1))
        self.assertEqual(FeatureGrant.objects.filter(user=learner, key="ai_coach").count(), 1)
