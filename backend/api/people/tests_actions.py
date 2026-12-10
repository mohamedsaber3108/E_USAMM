"""P24-A1-T6: import actions on existing accounts (enrol, tag, grant), dry run, approval, undo, no mail."""
from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.access.models import Grant
from api.admin_ai.models import FeatureGrant
from api.analytics.models import Segment
from api.billing.models import Package, UserPackage
from api.core.models import AdminAuditLog
from api.ops.models import ApprovalRequest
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
        self.assertEqual((r.status_code, r.json()["code"]), (409, "approval_other_settings"), r.content)
        batch = ImportBatch.objects.get(pk=bid)
        self.assertEqual((batch.status, batch.approval_id), ("preview", req.pk))  # the approval was not replaced
        self.assertEqual(ApprovalRequest.objects.count(), 1)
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

    def test_errors_carry_a_stable_code(self):
        self.people(1)
        bid = self.make(self.sheet(1))
        r = self.commit(bid, action="enrol", params={"course_id": self.draft.pk})
        self.assertEqual((r.status_code, r.json()["code"]), (404, "option_not_found"))
        r = self.commit(bid, action="enrol", params={})
        self.assertEqual((r.status_code, r.json()["code"]), (400, "bad_settings"))
        r = self.commit(bid, action="create", adults_attested=False)
        self.assertEqual((r.status_code, r.json()["code"]), (400, "adults_required"))
        r = self.client.post(BASE + "batches/", {"text": ""}, format="json")
        self.assertEqual((r.status_code, r.json()["code"]), (400, "bad_input"))

    def test_options_lists_pickers_and_hides_packages_without_the_right(self):
        Package.objects.create(code="pro", version=1, name="Pro", status="draft")
        Package.objects.filter(code="pro").update(status="active")
        Segment.objects.create(name="Wave list", definition={"kind": "tag", "tag_id": self.tag.pk})
        Segment.objects.create(name="Rule", definition={"kind": "inactive", "days": 7})
        url = BASE + "options/"
        self.assertEqual(APIClient().get(url).status_code, 401)
        d = self.client.get(url).json()
        self.assertEqual([c["id"] for c in d["courses"]], [self.course.pk])  # published only
        self.assertEqual([t["id"] for t in d["tags"]], [self.tag.pk])
        self.assertEqual([s["name"] for s in d["segments"]], ["Wave list"])  # tag lists only
        self.assertEqual(d["packages"], [])
        self.client.force_authenticate(self.boss)
        self.assertEqual([p["code"] for p in self.client.get(url).json()["packages"]], ["pro"])
        with override_settings(PEOPLE_IMPORT_ENABLED=False):
            self.assertEqual(self.client.get(url).status_code, 404)


class PackageTests(ActionBase):
    PARAMS = {"package_code": "pro", "days": 30}

    def setUp(self):
        super().setUp()
        self.pkg = Package.objects.create(code="pro", version=1, name="Pro", status="draft")
        Package.objects.filter(pk=self.pkg.pk).update(status="active")

    def allow(self, user):
        Grant.objects.create(user=user, code="pricing.override.grant")

    def test_staff_without_the_permission_is_refused_everywhere(self):
        self.people(1)
        bid = self.make(self.sheet(1))
        for path in ("commit", "dry-run"):
            r = self.client.post(f"{BASE}batches/{bid}/{path}/", {"action": "package", "params": self.PARAMS,
                                                                  "reason": "Pilot"}, format="json")
            self.assertEqual((r.status_code, r.json()["code"]), (403, "forbidden"), (path, r.content))
        self.assertEqual(UserPackage.objects.count(), 0)

    def test_grant_through_the_billing_function_then_undo_by_stored_id(self):
        a, b = self.people(2)
        self.allow(self.staff)
        bid = self.make(self.sheet(2))
        d = self.client.post(f"{BASE}batches/{bid}/dry-run/", {"action": "package", "params": self.PARAMS,
                                                               "reason": "Pilot"}, format="json").json()
        self.assertEqual((d["would_apply"], d["approval_needed"]), (2, False))
        self.assertEqual(UserPackage.objects.count(), 0)
        self.assertEqual(self.commit(bid, action="package", params=self.PARAMS).status_code, 400)  # reason needed
        r = self.commit(bid, action="package", params=self.PARAMS, reason="Pilot")
        self.assertEqual(r.status_code, 202, r.content)
        self.run_job(bid)
        grants = UserPackage.objects.all()
        self.assertEqual(grants.count(), 2)
        g = grants.get(user=a)
        self.assertEqual((g.source, g.status, g.package_id), ("manual", "active", self.pkg.pk))
        self.assertEqual(g.source_id, f"import:{bid}:{a.pk}")
        self.assertTrue(AdminAuditLog.objects.filter(model_name="UserPackage", object_id=str(g.pk), action="create").exists())
        self.assertEqual(mail.outbox, [])
        # a second run skips people who already hold it
        bid2 = self.make(self.sheet(2))
        self.commit(bid2, action="package", params=self.PARAMS, reason="Pilot")
        self.run_job(bid2)
        self.assertEqual(self.client.get(f"{BASE}batches/{bid2}/").json()["counts"]["outcomes"], {"skipped_existing": 2})
        # undo ends exactly the grants of the first batch; a grant made by hand later is not touched
        manual = UserPackage.objects.create(user=b, package=self.pkg, package_version=1, source="manual",
                                            source_id="admin:by-hand")
        self.assertEqual(self.client.post(f"{BASE}batches/{bid}/undo/").status_code, 200)
        self.assertEqual(set(UserPackage.objects.filter(source_id__startswith="import:").values_list("status", flat=True)),
                         {"cancelled"})
        manual.refresh_from_db()
        self.assertEqual(manual.status, "active")
        self.assertEqual(self.client.get(f"{BASE}batches/{bid}/").json()["counts"]["undo"], {"undone": 2})

    def test_unknown_package_and_bad_days(self):
        self.people(1)
        self.allow(self.staff)
        bid = self.make(self.sheet(1))
        for params, code in (({"package_code": "nope", "days": 5}, 404), ({"package_code": "pro", "days": 0}, 400),
                             ({"package_code": "pro", "days": 366}, 400), ({"days": 5}, 400)):
            r = self.client.post(f"{BASE}batches/{bid}/dry-run/", {"action": "package", "params": params,
                                                                   "reason": "Pilot"}, format="json")
            self.assertEqual(r.status_code, code, (params, r.content))

    def test_undo_needs_the_same_right(self):
        self.people(1)
        self.allow(self.staff)
        bid = self.make(self.sheet(1))
        self.commit(bid, action="package", params=self.PARAMS, reason="Pilot")
        self.run_job(bid)
        Grant.objects.all().delete()
        self.assertEqual(self.client.post(f"{BASE}batches/{bid}/undo/").status_code, 403)
        self.assertEqual(UserPackage.objects.get().status, "active")


class SegmentTests(ActionBase):
    def test_segment_adds_the_tag_of_a_tag_list_and_refuses_rule_segments(self):
        self.people(3)
        seg = Segment.objects.create(name="Wave list", definition={"kind": "tag", "tag_id": self.tag.pk})
        rule = Segment.objects.create(name="Rule", definition={"kind": "inactive", "days": 7})
        bid = self.make(self.sheet(3))
        r = self.commit(bid, action="segment", params={"segment_id": rule.pk})
        self.assertEqual((r.status_code, r.json()["code"]), (400, "segment_not_a_list"))
        self.assertEqual(self.commit(bid, action="segment", params={"segment_id": 99999}).status_code, 404)
        r = self.commit(bid, action="segment", params={"segment_id": seg.pk})
        self.assertEqual(r.status_code, 202, r.content)
        self.run_job(bid)
        self.assertEqual(UserTagLink.objects.filter(tag=self.tag).count(), 3)
        from services import segments

        self.assertEqual(segments.count(seg.definition), 3)  # the segment now holds them
        self.assertIn("bulk_tag_add", self.audit_actions())
        self.client.post(f"{BASE}batches/{bid}/undo/")
        self.assertEqual(UserTagLink.objects.filter(tag=self.tag).count(), 0)

    def test_tag_kind_definition_is_validated(self):
        from services import segments

        self.assertEqual(segments.validate_definition({"kind": "tag", "tag_id": 4, "x": 1}), {"kind": "tag", "tag_id": 4})
        for bad in ({"kind": "tag"}, {"kind": "tag", "tag_id": "4"}, {"kind": "tag", "tag_id": True}):
            with self.assertRaises(ValueError):
                segments.validate_definition(bad)


class ApprovalRuleTests(ActionBase):
    def test_dry_run_and_commit_count_the_same_rows(self):
        # 6 listed people: 4 have an account, 2 do not. Limit is 5. Rows that count are the 4 existing ones.
        self.people(4)
        bid = self.make(self.sheet(4, "\nNew1,n1@example.test\nNew2,n2@example.test"))
        d = self.client.post(f"{BASE}batches/{bid}/dry-run/",
                             {"action": "enrol", "params": {"course_id": self.course.pk}}, format="json").json()
        self.assertEqual((d["approval_rows"], d["approval_needed"]), (4, False))
        r = self.commit(bid, action="enrol", params={"course_id": self.course.pk})
        self.assertEqual((r.status_code, r.json()["status"]), (202, "committing"))  # no approval was asked for

    def test_inactive_people_count_toward_approval_in_both_places(self):
        people = self.people(6)
        User.objects.filter(pk__in=[p.pk for p in people[:3]]).update(is_active=False)
        bid = self.make(self.sheet(6))
        d = self.client.post(f"{BASE}batches/{bid}/dry-run/",
                             {"action": "enrol", "params": {"course_id": self.course.pk}}, format="json").json()
        self.assertEqual((d["would_apply"], d["approval_rows"], d["approval_needed"]), (3, 6, True))
        r = self.commit(bid, action="enrol", params={"course_id": self.course.pk}, reason="Wave")
        self.assertTrue(r.json()["approval_required"])

    def test_a_retyped_grant_reason_does_not_void_the_approval_and_the_approved_reason_is_used(self):
        from api.ops import services as approvals

        self.people(6)
        self.client.force_authenticate(self.boss)
        other_boss = User.objects.create_user(email="boss2@t.com", password=PW, is_staff=True, is_superuser=True)
        params = {"key": "courses", "days": 7}
        bid = self.make(self.sheet(6))
        r = self.commit(bid, action="grant", params=params, reason="Pilot access")
        self.assertTrue(r.json()["approval_required"])
        self.assertEqual(r.json()["approval_reason"], "Pilot access")
        approvals.decide(ApprovalRequest.objects.get(pk=r.json()["approval_id"]), other_boss, True, "ok")
        r = self.commit(bid, action="grant", params=params, reason="A different reason typed later")
        self.assertEqual((r.status_code, r.json()["status"]), (202, "committing"), r.content)
        self.assertEqual(r.json()["reason"], "Pilot access")
        self.run_job(bid)
        self.assertEqual(set(FeatureGrant.objects.values_list("reason", flat=True)), {"Pilot access"})
        self.assertEqual(ApprovalRequest.objects.count(), 1)


class UndoByStoredIdTests(ActionBase):
    def test_undo_revokes_the_stored_grant_id_not_a_lookalike(self):
        a, = self.people(1)
        self.client.force_authenticate(self.boss)
        bid = self.make(self.sheet(1))
        self.commit(bid, action="grant", params={"key": "courses", "days": 7}, reason="Pilot access")
        self.run_job(bid)
        row = ImportBatch.objects.get(pk=bid).rows.get()
        mine = FeatureGrant.objects.get(user=a)
        self.assertEqual(row.result, {"grant_id": mine.pk})
        # Another grant of the same module by the same person after the import (made by hand once the
        # import grant was revoked elsewhere) is not touched by the undo.
        mine.revoked_at = timezone.now()
        mine.save()
        lookalike = FeatureGrant.objects.create(
            user=a, key="courses", reason="by hand", granted_by=self.boss,
            expires_at=timezone.now() + timedelta(days=5))
        self.assertEqual(self.client.post(f"{BASE}batches/{bid}/undo/").status_code, 200)
        lookalike.refresh_from_db()
        self.assertIsNone(lookalike.revoked_at)

    def test_a_row_without_a_stored_id_is_reported_not_guessed(self):
        a, = self.people(1)
        self.client.force_authenticate(self.boss)
        bid = self.make(self.sheet(1))
        self.commit(bid, action="grant", params={"key": "courses", "days": 7}, reason="Pilot access")
        self.run_job(bid)
        ImportBatch.objects.get(pk=bid).rows.update(result={})
        self.client.post(f"{BASE}batches/{bid}/undo/")
        batch = ImportBatch.objects.get(pk=bid)
        self.assertEqual((batch.status, batch.counts["undo"]), ("committed", {"undo_failed": 1}))
        self.assertIsNone(FeatureGrant.objects.get(user=a).revoked_at)


class BatchedLookupTests(ActionBase):
    def test_accounts_are_loaded_once_per_job_not_once_per_row(self):
        self.people(12)
        bid = self.make(self.sheet(12))
        self.commit(bid, action="tag", params={"tag_id": self.tag.pk})
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        with CaptureQueriesContext(connection) as ctx:
            self.run_job(bid)
        user_lookups = [q for q in ctx.captured_queries
                        if 'FROM "users_user"' in q["sql"] and 'WHERE "users_user"."id" =' in q["sql"]]
        # Before: one per row (12). Now: at most the staff member and the actor, not one per person.
        self.assertLessEqual(len(user_lookups), 2, [q["sql"][-60:] for q in user_lookups])
        self.assertEqual(UserTagLink.objects.filter(tag=self.tag).count(), 12)
