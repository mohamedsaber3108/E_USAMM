"""P24-A2 T1 to T3: tags, bulk actions, approval, export (backend, flag USERS_BULK_ENABLED)."""
import csv
import io
import zipfile
from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.access.models import Role, RolePermission, UserRole
from api.admin_ai.models import FeatureGrant
from api.core.models import AdminAuditLog
from api.courses.models import Course, CourseCategory, CourseEnrollment
from api.ops import services as approvals
from api.ops.models import ApprovalRequest
from api.users.models import BulkRun, UserTag, UserTagLink

BASE = "/api/v1/admin/users/"
PW = "pw-12345-x"
FRONT = "https://app.example.test"
User = get_user_model()


@override_settings(USERS_BULK_ENABLED=True, FRONTEND_URL=FRONT, USERS_BULK_APPROVAL_ROWS=50)
class Base(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(email="s@t.com", password=PW, is_staff=True)
        self.boss = User.objects.create_user(email="boss@t.com", password=PW, is_staff=True, is_superuser=True)
        self.boss2 = User.objects.create_user(email="boss2@t.com", password=PW, is_staff=True, is_superuser=True)
        self.learner = User.objects.create_user(email="l@t.com", password=PW)
        self.client = APIClient()
        self.client.force_authenticate(self.staff)
        self.queue = mock.Mock()
        p = mock.patch("django_rq.get_queue", return_value=self.queue)
        p.start()
        self.addCleanup(p.stop)

    def people(self, n, start=0):
        """Invited-style accounts: no usable password, never signed in."""
        return [User.objects.create_user(email=f"u{i}@example.test", password=None,
                                         first_name=f"F{i}", last_name="L").pk for i in range(start, start + n)]

    def act(self, action, ids, client=None, **extra):
        body = {"action": action, "user_ids": ids, "reason": "test reason", **extra}
        with self.captureOnCommitCallbacks(execute=True):
            return (client or self.client).post(BASE + "bulk/", body, format="json")

    def as_boss(self):
        c = APIClient()
        c.force_authenticate(self.boss)
        return c

    def approve(self, approval_id, who=None):
        approvals.decide(ApprovalRequest.objects.get(pk=approval_id), who or self.boss, True)

    def mails(self):
        return [c for c in self.queue.enqueue.call_args_list if c.kwargs.get("category")]


class AccessTests(Base):
    def test_anonymous_learner_and_flag_off(self):
        for who, code in ((None, 401), (self.learner, 403)):
            c = APIClient()
            if who:
                c.force_authenticate(who)
            for method, url in (("get", "tags/"), ("post", "tags/"), ("post", "bulk/"), ("post", "bulk/export/"),
                                ("get", "bulk/export/1/")):
                self.assertEqual(getattr(c, method)(BASE + url, {}, format="json").status_code, code, url)
        with override_settings(USERS_BULK_ENABLED=False):
            for method, url in (("get", "tags/"), ("post", "bulk/"), ("post", "bulk/export/")):
                self.assertEqual(getattr(self.client, method)(BASE + url, {}, format="json").status_code, 404)

    def test_flag_is_registered_and_off_by_default(self):
        from api.admin_ai.flags import DEFAULTS
        self.assertIs(DEFAULTS["users_bulk_enabled"], False)
        from django.conf import settings
        with override_settings():
            del settings.USERS_BULK_ENABLED
            from api.users import bulk
            self.assertFalse(bulk.enabled())

    def test_list_has_no_tags_while_flag_off(self):
        with override_settings(USERS_BULK_ENABLED=False):
            r = self.client.get(BASE).json()
        self.assertNotIn("tags", r["results"][0])


class TagTests(Base):
    def test_create_rename_delete_and_unique_ignoring_case(self):
        r = self.client.post(BASE + "tags/", {"name": " VIP ", "color": "#aabbcc"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        tid = r.json()["id"]
        self.assertEqual(r.json()["name"], "VIP")
        self.assertEqual(self.client.post(BASE + "tags/", {"name": "vip"}, format="json").status_code, 409)
        self.assertEqual(self.client.post(BASE + "tags/", {"name": ""}, format="json").status_code, 400)
        self.assertEqual(self.client.post(BASE + "tags/", {"name": "x", "color": "red"}, format="json").status_code, 400)
        r = self.client.patch(f"{BASE}tags/{tid}/", {"name": "Gold"}, format="json")
        self.assertEqual(r.json()["name"], "Gold")
        self.assertEqual(self.client.patch(f"{BASE}tags/{tid}/", {}, format="json").status_code, 400)
        self.assertEqual(self.client.delete(f"{BASE}tags/{tid}/").status_code, 204)
        self.assertEqual(self.client.delete(f"{BASE}tags/{tid}/").status_code, 404)
        actions = set(AdminAuditLog.objects.filter(model_name="UserTag").values_list("action", flat=True))
        self.assertEqual(actions, {"tag_created", "tag_updated", "tag_deleted"})

    def test_bulk_add_remove_and_list_filter(self):
        ids = self.people(4)
        tag = UserTag.objects.create(name="Cohort A")
        r = self.act("tag_add", ids[:3], params={"tag_id": tag.pk})
        self.assertEqual((r.status_code, r.json()["affected"]), (200, 3), r.content)
        again = self.act("tag_add", ids[:3], params={"tag_id": tag.pk}).json()
        self.assertEqual((again["affected"], again["skipped"]["already_tagged"]), (0, 3))
        listing = self.client.get(BASE + f"?tag={tag.pk}").json()
        self.assertEqual(listing["count"], 3)
        self.assertEqual(listing["results"][0]["tags"], ["Cohort A"])
        self.assertEqual(self.client.get(BASE + "?tag=abc").status_code, 400)
        names = {t["name"]: t["users"] for t in self.client.get(BASE + "tags/").json()["results"]}
        self.assertEqual(names, {"Cohort A": 3})
        r = self.act("tag_remove", ids, params={"tag_id": tag.pk}).json()
        self.assertEqual((r["affected"], r["skipped"]["not_tagged"]), (3, 1))
        self.assertFalse(UserTagLink.objects.exists())

    @override_settings(USERS_BULK_APPROVAL_ROWS=5)
    def test_tag_actions_need_no_approval_and_no_reason(self):
        ids = self.people(8)  # above the threshold of 5
        tag = UserTag.objects.create(name="T")
        r = self.client.post(BASE + "bulk/", {"action": "tag_add", "user_ids": ids, "params": {"tag_id": tag.pk}},
                             format="json")
        self.assertEqual((r.status_code, r.json()["affected"]), (200, 8))

    def test_bad_input(self):
        tag = UserTag.objects.create(name="T")
        ok = {"tag_id": tag.pk}
        for body in (
            {"action": "nope", "user_ids": [1], "params": ok},
            {"action": "tag_add", "user_ids": [], "params": ok},
            {"action": "tag_add", "user_ids": "1", "params": ok},
            {"action": "tag_add", "user_ids": [True], "params": ok},
            {"action": "tag_add", "user_ids": [1], "params": {}},
            {"action": "tag_add", "user_ids": list(range(1, 1002)), "params": ok},
        ):
            self.assertEqual(self.client.post(BASE + "bulk/", body, format="json").status_code, 400, body)
        self.assertEqual(self.client.post(BASE + "bulk/", [1], format="json").status_code, 400)
        r = self.client.post(BASE + "bulk/", {"action": "tag_add", "user_ids": [1], "params": {"tag_id": 9999}},
                             format="json")
        self.assertEqual(r.status_code, 404)


class AuditTests(Base):
    def test_each_user_is_audited_without_personal_data(self):
        ids = self.people(3)
        tag = UserTag.objects.create(name="T")
        self.act("tag_add", ids, params={"tag_id": tag.pk})
        rows = AdminAuditLog.objects.filter(action="bulk_tag_add")
        self.assertEqual(rows.count(), 4)  # one per user and one summary
        self.assertEqual(set(rows.filter(object_id__in=[str(i) for i in ids]).values_list("user", flat=True)),
                         {self.staff.pk})
        blob = " ".join(f"{r.object_repr} {r.changes} {r.reason}" for r in rows)
        self.assertNotIn("example.test", blob)
        self.assertEqual(BulkRun.objects.get().affected, 3)

    def test_a_failed_audit_rolls_the_change_back(self):
        ids = self.people(2)
        tag = UserTag.objects.create(name="T")
        with mock.patch("api.users.bulk.record", side_effect=RuntimeError("audit down")):
            c = APIClient(raise_request_exception=False)
            c.force_authenticate(self.staff)
            r = c.post(BASE + "bulk/", {"action": "tag_add", "user_ids": ids, "params": {"tag_id": tag.pk}},
                       format="json")
        self.assertEqual(r.status_code, 500)
        self.assertFalse(UserTagLink.objects.exists())
        self.assertFalse(BulkRun.objects.exists())


class InviteTests(Base):
    def test_invite_only_pending_accounts_and_queues_allowlisted_mail(self):
        pending = self.people(2)
        done = User.objects.create_user(email="done@example.test", password=PW)  # has a password
        ids = pending + [done.pk, self.boss.pk]
        r = self.act("invite", ids)
        self.assertEqual(r.status_code, 200, r.content)
        d = r.json()
        self.assertEqual((d["affected"], d["skipped"]["not_eligible"]), (2, 2))
        mails = self.mails()
        self.assertEqual(len(mails), 2)
        self.assertTrue(all(c.kwargs["category"] == "transactional" for c in mails))
        self.assertTrue(all("/reset-password/" in c.kwargs["plain_body"] for c in mails))

    def test_no_mail_when_the_run_rolls_back(self):
        ids = self.people(2)
        with mock.patch("api.users.bulk.record", side_effect=RuntimeError("down")):
            c = APIClient(raise_request_exception=False)
            c.force_authenticate(self.staff)
            with self.captureOnCommitCallbacks(execute=True):
                c.post(BASE + "bulk/", {"action": "invite", "user_ids": ids, "reason": "why now"}, format="json")
        self.assertEqual(self.mails(), [])

    @override_settings(PEOPLE_INVITES_PER_HOUR=3)
    def test_invite_cap_is_shared_across_runs(self):
        ids = self.people(4)
        self.assertEqual(self.act("invite", ids[:2]).status_code, 200)
        r = self.act("invite", ids[2:])
        self.assertEqual(r.status_code, 429)
        self.assertEqual(len(self.mails()), 2)

    @override_settings(FRONTEND_URL="", SITE_URL="")
    def test_needs_a_link_address(self):
        self.assertEqual(self.act("invite", self.people(1)).status_code, 400)


class DeactivateGrantTests(Base):
    def test_staff_cannot_deactivate_grant_or_revoke(self):
        ids = self.people(1)
        for action, params in (("deactivate", {}), ("grant", {"key": "courses", "days": 3}),
                               ("revoke", {"key": "courses"})):
            self.assertEqual(self.act(action, ids, params=params).status_code, 403, action)

    def test_deactivate_skips_staff_self_and_ends_sessions(self):
        ids = self.people(2)
        r = self.act("deactivate", ids + [self.staff.pk, self.boss.pk], client=self.as_boss())
        self.assertEqual(r.status_code, 200, r.content)
        d = r.json()
        self.assertEqual((d["affected"], d["skipped"]["protected"]), (2, 2))
        u = User.objects.get(pk=ids[0])
        self.assertFalse(u.is_active)
        self.assertIsNotNone(u.sessions_valid_after)
        self.assertTrue(User.objects.get(pk=self.staff.pk).is_active)
        self.assertEqual(self.act("deactivate", ids, client=self.as_boss()).json()["skipped"]["already_inactive"], 2)

    def test_grant_then_revoke(self):
        ids = self.people(2)
        c = self.as_boss()
        r = self.act("grant", ids, client=c, params={"key": "courses", "days": 7})
        self.assertEqual(r.json()["affected"], 2, r.content)
        self.assertEqual(FeatureGrant.objects.filter(key="courses", granted_by=self.boss).count(), 2)
        self.assertEqual(FeatureGrant.objects.first().reason, "test reason")
        again = self.act("grant", ids, client=c, params={"key": "courses", "days": 7}).json()
        self.assertEqual((again["affected"], again["skipped"]["grant_exists"]), (0, 2))
        self.assertEqual(self.act("grant", ids, client=c, params={"key": "nope", "days": 7}).status_code, 400)
        self.assertEqual(self.act("grant", ids, client=c, params={"key": "courses", "days": 999}).status_code, 400)
        r = self.act("revoke", ids, client=c, params={"key": "courses"}).json()
        self.assertEqual(r["affected"], 2)
        self.assertFalse(FeatureGrant.objects.filter(revoked_at__isnull=True).exists())


class EnrolTests(Base):
    def setUp(self):
        super().setUp()
        cat = CourseCategory.objects.create(name="Cat", slug="cat")
        mk = lambda slug, status: Course.objects.create(  # noqa: E731
            title=slug, slug=slug, description="d", category=cat, instructor=self.boss, status=status,
            duration_hours=1, pricing_type="free", price=0, currency="EGP")
        self.course, self.draft = mk("c1", "published"), mk("c2", "draft")

    def test_enrol_then_unenrol_keeps_the_row(self):
        ids = self.people(3)
        gone = User.objects.get(pk=ids[2])
        gone.is_active = False
        gone.save()
        r = self.act("enrol", ids, params={"course_id": self.course.pk}).json()
        self.assertEqual((r["affected"], r["skipped"]["inactive"]), (2, 1))
        r = self.act("enrol", ids, params={"course_id": self.course.pk}).json()
        self.assertEqual((r["affected"], r["skipped"]["already_enrolled"]), (0, 2))
        r = self.act("unenrol", ids, params={"course_id": self.course.pk}).json()
        self.assertEqual((r["affected"], r["skipped"]["not_enrolled"]), (2, 1))
        self.assertEqual(CourseEnrollment.objects.filter(status="dropped").count(), 2)
        r = self.act("enrol", ids[:1], params={"course_id": self.course.pk}).json()
        self.assertEqual(r["affected"], 1)  # a dropped learner comes back as active
        self.assertEqual(CourseEnrollment.objects.get(user_id=ids[0]).status, "active")

    def test_draft_course_is_refused(self):
        self.assertEqual(self.act("enrol", self.people(1), params={"course_id": self.draft.pk}).status_code, 404)


@override_settings(USERS_BULK_APPROVAL_ROWS=5)
class ApprovalTests(Base):
    def test_over_threshold_waits_and_runs_once_after_a_different_approver(self):
        ids = self.people(6)
        r = self.act("invite", ids)
        self.assertEqual(r.status_code, 202, r.content)
        aid = r.json()["approval_id"]
        self.assertEqual(self.mails(), [])
        self.assertFalse(BulkRun.objects.exists())
        # not decided yet
        self.assertEqual(self.act("invite", [], approval_id=aid).status_code, 409)
        # nobody approves their own request
        with self.assertRaises(PermissionDenied):
            approvals.decide(ApprovalRequest.objects.get(pk=aid), self.staff, True)
        self.approve(aid)
        # Another staff member cannot use it, and a different action cannot either.
        other = APIClient()
        other.force_authenticate(User.objects.create_user(email="o@t.com", password=PW, is_staff=True))
        self.assertEqual(self.act("invite", [], client=other, approval_id=aid).status_code, 404)
        self.assertEqual(self.act("tag_add", [], approval_id=aid).status_code, 404)
        # The stored ids are used, not the ones sent now.
        r = self.act("invite", [self.learner.pk], approval_id=aid)
        self.assertEqual((r.status_code, r.json()["affected"]), (200, 6), r.content)
        self.assertEqual(len(self.mails()), 6)
        self.assertEqual(ApprovalRequest.objects.get(pk=aid).status, "executed")
        self.assertEqual(self.act("invite", [], approval_id=aid).status_code, 409)
        self.assertEqual(len(self.mails()), 6)
        self.assertTrue(AdminAuditLog.objects.filter(action="bulk_invite", approval_id=str(aid)).exists())

    def test_approved_request_expires_after_the_ttl(self):
        aid = self.act("invite", self.people(6)).json()["approval_id"]
        self.approve(aid)
        ApprovalRequest.objects.filter(pk=aid).update(decided_at=timezone.now() - timedelta(hours=25))
        self.assertEqual(self.act("invite", [], approval_id=aid).status_code, 410)
        self.assertEqual(self.mails(), [])
        self.assertFalse(BulkRun.objects.exists())
        ApprovalRequest.objects.filter(pk=aid).update(decided_at=timezone.now() - timedelta(hours=23))
        self.assertEqual(self.act("invite", [], approval_id=aid).status_code, 200)

    @override_settings(USERS_BULK_APPROVAL_TTL_HOURS=1)
    def test_ttl_is_a_setting(self):
        aid = self.act("invite", self.people(6)).json()["approval_id"]
        self.approve(aid)
        ApprovalRequest.objects.filter(pk=aid).update(decided_at=timezone.now() - timedelta(hours=2))
        self.assertEqual(self.act("invite", [], approval_id=aid).status_code, 410)

    def test_rejected_request_does_not_run(self):
        r = self.act("invite", self.people(6))
        aid = r.json()["approval_id"]
        approvals.decide(ApprovalRequest.objects.get(pk=aid), self.boss, False)
        self.assertEqual(self.act("invite", [], approval_id=aid).status_code, 409)
        self.assertEqual(self.mails(), [])

    def test_splitting_a_list_does_not_skip_approval(self):
        ids = self.people(6)
        self.assertEqual(self.act("invite", ids[:3]).status_code, 200)
        self.assertEqual(self.act("invite", ids[3:]).status_code, 202)  # 3 + 3 > 5 in 24 hours

    def test_reason_is_required_above_the_threshold(self):
        r = self.client.post(BASE + "bulk/", {"action": "invite", "user_ids": self.people(6)}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_approval_payload_stays_under_the_size_limit_at_the_max(self):
        ids = list(range(10_000_000, 10_000_000 + 1000))
        r = self.client.post(BASE + "bulk/", {"action": "enrol", "user_ids": ids, "reason": "big list",
                                              "params": {"course_id": 1}}, format="json")
        self.assertEqual(r.status_code, 202, r.content)


class ExportTests(Base):
    def setUp(self):
        super().setUp()
        self.ids = self.people(3)
        evil = User.objects.get(pk=self.ids[0])
        evil.first_name = "=HYPERLINK(1)"
        evil.last_name = "@x"
        evil.save()
        tag = UserTag.objects.create(name="VIP")
        UserTagLink.objects.create(user=evil, tag=tag)
        # P06-S2-T05: an export needs users.user.export and a fresh second factor.
        role = Role.objects.create(code="exporter", name="Exporter")
        RolePermission.objects.create(role=role, code="users.user.export")
        UserRole.objects.create(user=self.staff, role=role)
        p = mock.patch("api.users.staff_mfa._last_verified", return_value=timezone.now())
        p.start()
        self.addCleanup(p.stop)

    def fetch(self, aid, client=None):
        """Ask for the signed link, then use it. A refused link is returned as is (same codes as before)."""
        c = client or self.client
        link = c.get(f"{BASE}bulk/export/{aid}/link/")
        return link if link.status_code != 200 else c.get(link.json()["url"])

    def request_file(self, fmt="csv", **extra):
        body = {"user_ids": self.ids, "format": fmt, "reason": "monthly report", **extra}
        return self.client.post(BASE + "bulk/export/", body, format="json")

    def test_needs_approval_and_a_different_approver_then_runs_once(self):
        r = self.request_file()
        self.assertEqual(r.status_code, 202, r.content)
        aid = r.json()["approval_id"]
        req = ApprovalRequest.objects.get(pk=aid)
        self.assertEqual(req.kind, "export")
        self.assertTrue(req.payload["contains_pii"])
        url = f"{BASE}bulk/export/{aid}/"
        self.assertEqual(self.fetch(aid).status_code, 409)  # nothing before approval
        with self.assertRaises(PermissionDenied):
            approvals.decide(req, self.staff, True)
        with self.assertRaises(PermissionDenied):
            approvals.decide(req, User.objects.create_user(email="x@t.com", password=PW, is_staff=True), True)
        self.approve(aid)
        other = APIClient()
        other.force_authenticate(self.boss2)
        self.assertEqual(self.fetch(aid, other).status_code, 404)  # only the requester downloads
        resp = self.fetch(aid)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp["Cache-Control"], "no-store")
        self.assertTrue(resp.streaming)  # E2: a CSV is sent in chunks
        rows = list(csv.reader(io.StringIO(b"".join(resp.streaming_content).decode("utf-8-sig"))))
        self.assertEqual(rows[0], ["id", "email", "first_name", "last_name", "is_active", "date_joined",
                                   "last_login", "tags"])
        self.assertEqual(len(rows), 5)  # header, 3 users, and the watermark row
        self.assertRegex(rows[-1][0], rf"^exported by user {self.staff.pk} under approval {aid} at ")
        evil = next(r for r in rows if r[0] == str(self.ids[0]))
        self.assertEqual((evil[2], evil[3], evil[7]), ("'=HYPERLINK(1)", "'@x", "VIP"))
        self.assertEqual(self.fetch(aid).status_code, 409)  # executed: no second file
        log = AdminAuditLog.objects.get(action="bulk_export")
        self.assertEqual((log.changes["rows"], log.approval_id), (3, str(aid)))
        self.assertNotIn("example.test", str(log.changes))

    def test_xlsx_has_no_formula_cells(self):
        aid = self.request_file("xlsx").json()["approval_id"]
        self.approve(aid)
        resp = self.fetch(aid)
        self.assertEqual(resp.status_code, 200)
        sheet = zipfile.ZipFile(io.BytesIO(resp.content)).read("xl/worksheets/sheet1.xml").decode()
        self.assertNotIn("<f>", sheet)
        self.assertIn("&apos;=HYPERLINK(1)", sheet.replace("'", "&apos;"))
        self.assertNotIn(">=HYPERLINK", sheet)

    def test_filter_export_and_limits(self):
        tag = UserTag.objects.get(name="VIP")
        r = self.client.post(BASE + "bulk/export/", {"filter": {"tag_id": tag.pk}, "format": "csv",
                                                     "reason": "vip list"}, format="json")
        self.assertEqual((r.status_code, ApprovalRequest.objects.get(pk=r.json()["approval_id"]).payload["count"]),
                         (202, 1))
        bad = ({"format": "pdf"}, {"format": "csv", "reason": "x"}, {"format": "csv"},
               {"format": "csv", "filter": {}}, {"format": "csv", "filter": {"tag_id": 0}},
               {"format": "csv", "filter": {"search": "nobody-matches-this"}})
        for extra in bad:
            body = {"reason": "monthly report", "user_ids": None, **extra}
            body.setdefault("filter", {})
            body = {k: v for k, v in body.items() if v is not None}
            self.assertEqual(self.client.post(BASE + "bulk/export/", body, format="json").status_code, 400, extra)

    def test_a_list_that_grew_after_approval_is_refused(self):
        r = self.client.post(BASE + "bulk/export/", {"filter": {"search": "example.test"}, "format": "csv",
                                                     "reason": "all example"}, format="json")
        aid = r.json()["approval_id"]
        self.approve(aid)
        self.people(1, start=50)
        self.assertEqual(self.fetch(aid).status_code, 409)

    def test_same_size_but_different_users_after_approval_is_refused(self):
        r = self.client.post(BASE + "bulk/export/", {"filter": {"search": "example.test"}, "format": "csv",
                                                     "reason": "all example"}, format="json")
        aid = r.json()["approval_id"]
        self.assertEqual(len(ApprovalRequest.objects.get(pk=aid).payload["ids_sha256"]), 64)
        self.approve(aid)
        User.objects.filter(pk=self.ids[0]).delete()
        self.people(1, start=60)
        self.assertEqual(self.fetch(aid).status_code, 409)

    @override_settings(USERS_EXPORT_MAX_ROWS=2)
    def test_row_cap_refuses_above_the_limit(self):
        r = self.request_file()  # 3 users
        self.assertEqual(r.status_code, 400)
        self.assertIn("at most 2 rows", r.json()["detail"])
        self.assertFalse(ApprovalRequest.objects.filter(kind="export").exists())
        r = self.client.post(BASE + "bulk/export/", {"user_ids": self.ids[:2], "format": "csv",
                                                     "reason": "two rows"}, format="json")
        self.assertEqual(r.status_code, 202)

    def test_approved_export_expires_and_runs_once(self):
        aid = self.request_file().json()["approval_id"]
        self.approve(aid)
        ApprovalRequest.objects.filter(pk=aid).update(decided_at=timezone.now() - timedelta(hours=25))
        self.assertEqual(self.fetch(aid).status_code, 410)
        self.assertFalse(AdminAuditLog.objects.filter(action="bulk_export").exists())
        # inside the TTL it still works, then only once
        ApprovalRequest.objects.filter(pk=aid).update(decided_at=timezone.now() - timedelta(hours=23))
        self.assertEqual(self.fetch(aid).status_code, 200)
        self.assertEqual(self.fetch(aid).status_code, 409)

    def test_the_file_needs_a_valid_signed_link(self):
        aid = self.request_file().json()["approval_id"]
        self.approve(aid)
        url = f"{BASE}bulk/export/{aid}/"
        self.assertEqual(self.client.get(url).status_code, 403)  # no link
        self.assertEqual(self.client.get(url + "?t=garbage").status_code, 403)
        link = self.client.get(url + "link/").json()["url"]
        self.assertEqual(self.client.get(url + "?t=" + link.split("t=")[1][:-2]).status_code, 403)  # cut token
        other = self.as_boss()  # a link is bound to the requester
        self.assertEqual(other.get(link).status_code, 403)
        self.assertFalse(AdminAuditLog.objects.filter(action="bulk_export").exists())
        with mock.patch("api.users.bulk.link_ttl_seconds", return_value=-1):
            self.assertEqual(self.client.get(link).status_code, 403)  # expired
        self.assertEqual(self.client.get(link).status_code, 200)
        self.assertEqual(self.client.get(link).status_code, 409)  # the approval is used up

    def test_safe_cell(self):
        from api.users.bulk import safe_cell
        for bad in ("=1+1", "+1", "-1", "@a", "\tx", "\rx", "\n=1", "  =1"):
            self.assertTrue(safe_cell(bad).startswith("'"), repr(bad))
        self.assertEqual(safe_cell("Ali"), "Ali")
        self.assertEqual(safe_cell(None), "")
