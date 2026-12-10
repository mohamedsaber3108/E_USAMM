"""P24-A1-T6: import actions on existing accounts (enrol, tag, grant), dry run, approval, undo, no mail."""
from unittest import mock

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.admin_ai.models import FeatureGrant
from api.core.models import AdminAuditLog
from api.courses.models import Course, CourseCategory, CourseEnrollment
from api.people import service
from api.people.models import ImportBatch
from api.users.models import UserTag, UserTagLink

BASE = "/api/v1/admin/import/"
PW = "pw-12345-x"
User = get_user_model()


@override_settings(PEOPLE_IMPORT_ENABLED=True, USERS_BULK_APPROVAL_ROWS=5)
class ActionBase(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(email="s@t.com", password=PW, is_staff=True)
        self.boss = User.objects.create_user(email="boss@t.com", password=PW, is_staff=True, is_superuser=True)
        self.client = APIClient()
        self.client.force_authenticate(self.staff)
        self.queue = mock.Mock()
        p = mock.patch("django_rq.get_queue", return_value=self.queue)
        p.start()
        self.addCleanup(p.stop)
        cat = CourseCategory.objects.create(name="Cat", slug="cat")
        self.course = Course.objects.create(
            title="c1", slug="c1", description="d", category=cat, instructor=self.boss, status="published",
            duration_hours=1, pricing_type="free", price=0, currency="EGP")
        self.draft = Course.objects.create(
            title="c2", slug="c2", description="d", category=cat, instructor=self.boss, status="draft",
            duration_hours=1, pricing_type="free", price=0, currency="EGP")
        self.tag = UserTag.objects.create(name="Wave 1")

    def people(self, n, start=0):
        return [User.objects.create_user(email=f"a{i}@example.test", password=PW) for i in range(start, start + n)]

    def sheet(self, n, extra=""):
        return "name,email\n" + "\n".join(f"A{i},a{i}@example.test" for i in range(n)) + extra

    def make(self, text):
        r = self.client.post(BASE + "batches/", {"text": text}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        return r.json()["id"]

    def commit(self, bid, **body):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(f"{BASE}batches/{bid}/commit/", body, format="json")

    def run_job(self, bid):
        return service.run_commit_batch(bid)

    def audit_actions(self):
        return set(AdminAuditLog.objects.values_list("action", flat=True))


class EnrolTests(ActionBase):
    def test_dry_run_writes_nothing_then_commit_enrols_and_sends_no_mail(self):
        self.people(3)
        # a person with no account and a bad row do not get enrolled
        bid = self.make(self.sheet(3, "\nNew,new@example.test\nBad,nope"))
        users, audits = User.objects.count(), AdminAuditLog.objects.count()
        r = self.client.post(f"{BASE}batches/{bid}/dry-run/",
                             {"action": "enrol", "params": {"course_id": self.course.pk}}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        d = r.json()
        self.assertEqual((d["would_apply"], d["would_skip_no_account"], d["invalid"]), (3, 1, 1))
        self.assertFalse(d["approval_needed"])
        self.assertEqual(CourseEnrollment.objects.count(), 0)
        self.assertEqual((User.objects.count(), AdminAuditLog.objects.count()), (users, audits))
        self.assertEqual(ImportBatch.objects.get(pk=bid).status, "preview")
        r = self.commit(bid, action="enrol", params={"course_id": self.course.pk})
        self.assertEqual(r.status_code, 202, r.content)
        self.assertEqual(self.run_job(bid).status, "committed")
        self.assertEqual(CourseEnrollment.objects.filter(course=self.course).count(), 3)
        self.assertEqual(User.objects.count(), users)  # no account was created
        self.assertEqual(self.client.get(f"{BASE}batches/{bid}/").json()["counts"]["outcomes"],
                         {"enrolled": 3, "skipped_no_account": 1, "error": 1})
        self.assertEqual(mail.outbox, [])
        self.assertEqual([c for c in self.queue.enqueue.call_args_list if c.kwargs.get("category")], [])
        self.assertIn("bulk_enrol", self.audit_actions())
        self.assertIn("import_commit_done", self.audit_actions())

    def test_second_run_skips_people_already_enrolled(self):
        self.people(2)
        bid = self.make(self.sheet(2))
        self.commit(bid, action="enrol", params={"course_id": self.course.pk})
        self.run_job(bid)
        bid2 = self.make(self.sheet(2))
        d = self.client.post(f"{BASE}batches/{bid2}/dry-run/",
                             {"action": "enrol", "params": {"course_id": self.course.pk}}, format="json").json()
        self.assertEqual((d["would_apply"], d["would_skip_existing"]), (0, 2))
        self.commit(bid2, action="enrol", params={"course_id": self.course.pk})
        self.run_job(bid2)
        self.assertEqual(self.client.get(f"{BASE}batches/{bid2}/").json()["counts"]["outcomes"],
                         {"skipped_existing": 2})
        self.assertEqual(CourseEnrollment.objects.count(), 2)

    def test_bad_settings_are_refused(self):
        self.people(1)
        bid = self.make(self.sheet(1))
        for params, code in (({}, 400), ({"course_id": True}, 400), ({"course_id": "1"}, 400),
                             ({"course_id": self.draft.pk}, 404), ({"course_id": 99999}, 404)):
            r = self.commit(bid, action="enrol", params=params)
            self.assertEqual(r.status_code, code, (params, r.content))
        self.assertEqual(ImportBatch.objects.get(pk=bid).status, "preview")

    def test_undo_removes_new_enrolments_and_keeps_started_ones(self):
        a, b, _c = self.people(3)
        bid = self.make(self.sheet(3))
        self.commit(bid, action="enrol", params={"course_id": self.course.pk})
        self.run_job(bid)
        CourseEnrollment.objects.filter(user=b).update(progress_percentage=10)
        r = self.client.post(f"{BASE}batches/{bid}/undo/")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["status"], "undone")
        self.assertFalse(CourseEnrollment.objects.filter(user=a).exists())
        self.assertTrue(CourseEnrollment.objects.filter(user=b).exists())
        undo = ImportBatch.objects.get(pk=bid).counts["undo"]
        self.assertEqual(undo, {"undone": 2, "kept_in_use": 1})

    def test_approval_is_needed_over_the_limit_and_is_tied_to_the_settings(self):
        self.people(6)
        bid = self.make(self.sheet(6))
        d = self.client.post(f"{BASE}batches/{bid}/dry-run/",
                             {"action": "enrol", "params": {"course_id": self.course.pk}}, format="json").json()
        self.assertTrue(d["approval_needed"])
        r = self.commit(bid, action="enrol", params={"course_id": self.course.pk}, reason="Wave 1 intake")
        self.assertEqual(r.status_code, 202)
        self.assertTrue(r.json()["approval_required"])
        self.assertEqual(CourseEnrollment.objects.count(), 0)
        from api.ops import services as approvals
        from api.ops.models import ApprovalRequest

        req = ApprovalRequest.objects.get(pk=r.json()["approval_id"])
        self.assertEqual(req.payload["params"], {"course_id": self.course.pk})
        approvals.decide(req, self.boss, True, "ok")
        # another course than the approved one: the approval does not cover it, nothing starts
        other = Course.objects.create(
            title="c3", slug="c3", description="d", category=self.course.category, instructor=self.boss,
            status="published", duration_hours=1, pricing_type="free", price=0, currency="EGP")
        r = self.commit(bid, action="enrol", params={"course_id": other.pk}, reason="x")
        self.assertEqual(r.status_code, 202, r.content)
        self.assertEqual(ImportBatch.objects.get(pk=bid).status, "preview")
        self.assertEqual(CourseEnrollment.objects.count(), 0)
        # a second batch: the approved settings run
        bid2 = self.make(self.sheet(6))
        r = self.commit(bid2, action="enrol", params={"course_id": self.course.pk}, reason="x")
        approvals.decide(ApprovalRequest.objects.get(pk=r.json()["approval_id"]), self.boss, True, "ok")
        r = self.commit(bid2, action="enrol", params={"course_id": self.course.pk}, reason="x")
        self.assertEqual((r.status_code, r.json()["status"]), (202, "committing"), r.content)
        self.run_job(bid2)
        self.assertEqual(CourseEnrollment.objects.filter(course=self.course).count(), 6)


class TagTests(ActionBase):
    def test_tag_needs_no_approval_and_undo_removes_the_links(self):
        self.people(8)
        bid = self.make(self.sheet(8))
        r = self.commit(bid, action="tag", params={"tag_id": self.tag.pk})
        self.assertEqual(r.status_code, 202, r.content)
        self.run_job(bid)
        self.assertEqual(UserTagLink.objects.filter(tag=self.tag).count(), 8)
        d = self.client.post(f"{BASE}batches/{self.make(self.sheet(8))}/dry-run/",
                             {"action": "tag", "params": {"tag_id": self.tag.pk}}, format="json").json()
        self.assertEqual((d["would_apply"], d["would_skip_existing"]), (0, 8))
        self.client.post(f"{BASE}batches/{bid}/undo/")
        self.assertEqual(UserTagLink.objects.filter(tag=self.tag).count(), 0)
        self.assertEqual(self.commit(bid, action="tag", params={"tag_id": 99999}).status_code, 409)  # already committed

    def test_unknown_tag_is_refused(self):
        self.people(1)
        self.assertEqual(self.commit(self.make(self.sheet(1)), action="tag", params={"tag_id": 99999}).status_code, 404)


class GrantTests(ActionBase):
    PARAMS = {"key": "courses", "days": 7}

    def test_staff_cannot_grant_and_nothing_is_written(self):
        self.people(1)
        bid = self.make(self.sheet(1))
        for path in ("commit", "dry-run"):
            r = self.client.post(f"{BASE}batches/{bid}/{path}/", {"action": "grant", "params": self.PARAMS,
                                                                  "reason": "Pilot access"}, format="json")
            self.assertEqual(r.status_code, 403, (path, r.content))
        self.assertEqual(FeatureGrant.objects.count(), 0)
        self.assertEqual(ImportBatch.objects.get(pk=bid).status, "preview")

    def test_superuser_grant_uses_the_feature_grant_path_and_undo_revokes(self):
        a, = self.people(1)
        self.client.force_authenticate(self.boss)
        bid = self.make(self.sheet(1))
        self.assertEqual(self.commit(bid, action="grant", params=self.PARAMS).status_code, 400)  # reason needed
        self.assertEqual(self.commit(bid, action="grant", params={"key": "nope", "days": 7},
                                     reason="Pilot access").status_code, 400)
        self.assertEqual(self.commit(bid, action="grant", params={"key": "courses", "days": 91},
                                     reason="Pilot access").status_code, 400)
        r = self.commit(bid, action="grant", params=self.PARAMS, reason="Pilot access")
        self.assertEqual(r.status_code, 202, r.content)
        self.run_job(bid)
        g = FeatureGrant.objects.get(user=a)
        self.assertEqual((g.key, g.reason, g.granted_by), ("courses", "Pilot access", self.boss))
        self.assertIn("bulk_grant", self.audit_actions())
        self.assertEqual(mail.outbox, [])
        # a plain staff member cannot undo a grant
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.post(f"{BASE}batches/{bid}/undo/").status_code, 403)
        self.client.force_authenticate(self.boss)
        self.assertEqual(self.client.post(f"{BASE}batches/{bid}/undo/").status_code, 200)
        g.refresh_from_db()
        self.assertIsNotNone(g.revoked_at)
        self.assertIn("import_grant_revoked", self.audit_actions())

    def test_existing_grant_and_own_account_are_skipped(self):
        a, = self.people(1)
        self.client.force_authenticate(self.boss)
        text = "name,email\nA,a0@example.test\nMe,boss@t.com"
        bid = self.make(text)
        d = self.client.post(f"{BASE}batches/{bid}/dry-run/", {"action": "grant", "params": self.PARAMS,
                                                               "reason": "Pilot access"}, format="json").json()
        self.assertEqual((d["would_apply"], d["would_skip_not_allowed"]), (1, 1))
        self.commit(bid, action="grant", params=self.PARAMS, reason="Pilot access")
        self.run_job(bid)
        self.assertEqual(FeatureGrant.objects.count(), 1)
        self.assertEqual(self.client.get(f"{BASE}batches/{bid}/").json()["counts"]["outcomes"],
                         {"granted": 1, "skipped_not_allowed": 1})

    def test_a_grant_is_not_run_if_the_actor_lost_super_admin(self):
        self.people(1)
        self.client.force_authenticate(self.boss)
        bid = self.make(self.sheet(1))
        self.commit(bid, action="grant", params=self.PARAMS, reason="Pilot access")
        User.objects.filter(pk=self.boss.pk).update(is_superuser=False)
        self.run_job(bid)
        self.assertEqual(FeatureGrant.objects.count(), 0)
        self.assertEqual(ImportBatch.objects.get(pk=bid).counts["outcomes"], {"error": 1})


class RouteTests(ActionBase):
    def test_dry_run_route_tiers_and_flag(self):
        self.people(1)
        bid = self.make(self.sheet(1))
        url = f"{BASE}batches/{bid}/dry-run/"
        body = {"action": "tag", "params": {"tag_id": self.tag.pk}}
        self.assertEqual(APIClient().post(url, body, format="json").status_code, 401)
        learner = APIClient()
        learner.force_authenticate(User.objects.create_user(email="l@t.com", password=PW))
        self.assertEqual(learner.post(url, body, format="json").status_code, 403)
        self.assertEqual(self.client.post(url, body, format="json").status_code, 200)
        with override_settings(PEOPLE_IMPORT_ENABLED=False):
            self.assertEqual(self.client.post(url, body, format="json").status_code, 404)
        self.assertEqual(self.client.post(f"{BASE}batches/9999/dry-run/", body, format="json").status_code, 404)
        self.assertEqual(self.client.post(url, {"action": "nope"}, format="json").status_code, 400)
        self.assertEqual(self.client.post(url, [1], format="json").status_code, 400)
