"""P19-A9-T3/T5 and A6-T5: certificate issue rules, batch approval, revoke, public verify, overview."""
from datetime import timedelta
from unittest import mock

from django.core.cache import cache
from django.db import connection
from django.test import override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog
from api.programs import cert_rules, certificates
from api.programs.models import (
    Assignment, Cohort, Grade, Submission, ProgramCertificate, ProgramEnrollment, ProgramSession, SeatAssignment, SeatPool, SessionAttendance, Sponsor,
)
from api.programs.models_certrules import CertificateRule
from api.programs.tests import Base, User

PW = "Str0ng-Test-Pass!42"
ON = dict(PROGRAMS_ENABLED=True, PROGRAMS_COHORTS_ENABLED=True, PROGRAMS_CERT_RULES_ENABLED=True)
API = "/api/v1/programs/admin/"
VERIFY = "/api/v1/programs/certificates/verify/"


class CertBase(Base):
    def setUp(self):
        super().setUp()
        cache.clear()
        self.staff = User.objects.create_user(email="staff@t.com", password=PW, is_staff=True)
        self.other_staff = User.objects.create_user(email="staff2@t.com", password=PW, is_staff=True)
        self.program.status = "published"
        self.program.save(update_fields=["status"])
        self.cohort = Cohort.objects.create(program=self.program, name="A", status="running")
        self.learners = [User.objects.create_user(email=f"l{i}@t.com", password=PW) for i in range(2)]
        self.enrols = [
            ProgramEnrollment.objects.create(
                user=u, program=self.program, cohort=self.cohort, status=ProgramEnrollment.STATUS_COMPLETED
            )
            for u in self.learners
        ]
        self.client = APIClient()
        self.client.force_authenticate(self.staff)

    def rule(self, **kw):
        kw.setdefault("require_approval", True)
        return CertificateRule.objects.create(cohort=self.cohort, **kw)

    def issue(self, enrol):
        return certificates.issue_if_earned(ProgramEnrollment.objects.select_related("user", "program").get(pk=enrol.pk))


@override_settings(**ON)
class IssueRuleTests(CertBase):
    def test_no_rule_keeps_old_behaviour(self):
        self.assertIsNotNone(self.issue(self.enrols[0]))

    def test_rule_with_approval_issues_nothing_automatically(self):
        self.rule()
        self.assertIsNone(self.issue(self.enrols[0]))
        self.assertEqual(ProgramCertificate.objects.count(), 0)

    @override_settings(PROGRAMS_CERT_RULES_ENABLED=False)
    def test_flag_off_ignores_rule(self):
        self.rule()
        self.assertIsNotNone(self.issue(self.enrols[0]))

    def test_attendance_rule_without_approval(self):
        self.rule(require_approval=False, min_attendance_percent=50)
        s1 = ProgramSession.objects.create(program=self.program, cohort=self.cohort, order=1, title_en="s1", is_published=True)
        ProgramSession.objects.create(program=self.program, cohort=self.cohort, order=2, title_en="s2", is_published=True)
        self.assertIsNone(self.issue(self.enrols[0]))
        SessionAttendance.objects.create(session=s1, user=self.learners[0], status="present")
        self.assertIsNotNone(self.issue(self.enrols[0]))

    def test_exam_rule_needs_an_exam(self):
        self.rule(require_approval=False, require_exam=True)
        self.assertIsNone(self.issue(self.enrols[0]))


@override_settings(**ON)
class StaffApiTests(CertBase):
    def test_order_of_answers(self):
        url = f"{API}cohorts/{self.cohort.pk}/certificates/preview/"
        self.rule()
        anon = APIClient()
        self.assertEqual(anon.get(url).status_code, 401)
        learner = APIClient()
        learner.force_authenticate(self.learners[0])
        self.assertEqual(learner.get(url).status_code, 403)
        self.assertEqual(self.client.get(url).status_code, 200)
        with override_settings(PROGRAMS_CERT_RULES_ENABLED=False):
            self.assertEqual(self.client.get(url).status_code, 404)
            self.assertEqual(learner.get(url).status_code, 403)

    def test_set_rule_is_audited_and_validated(self):
        url = f"{API}cohorts/{self.cohort.pk}/certificate-rule/"
        bad = self.client.put(url, {"min_attendance_percent": 101}, format="json")
        self.assertEqual(bad.status_code, 400)
        ok = self.client.put(url, {"min_attendance_percent": 80, "require_exam": False}, format="json")
        self.assertEqual(ok.status_code, 200)
        self.assertTrue(ok.json()["rule"]["require_approval"])
        self.assertTrue(AdminAuditLog.objects.filter(action="certificate_rule_set").exists())

    def test_preview_writes_nothing(self):
        self.rule()
        r = self.client.get(f"{API}cohorts/{self.cohort.pk}/certificates/preview/")
        self.assertEqual(r.json()["eligible"], 2)
        self.assertEqual(ProgramCertificate.objects.count(), 0)

    def test_batch_approve_issues_and_audits(self):
        self.rule()
        url = f"{API}cohorts/{self.cohort.pk}/certificates/approve/"
        r = self.client.post(url, {"user_ids": [u.pk for u in self.learners]}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.json()["issued"]), 2)
        cert = ProgramCertificate.objects.get(user=self.learners[0])
        self.assertEqual(cert.approved_by, self.staff)
        self.assertIsNotNone(cert.approved_at)
        self.assertTrue(AdminAuditLog.objects.filter(action="certificate_batch_approved").exists())
        again = self.client.post(url, {"user_ids": [self.learners[0].pk]}, format="json")
        self.assertEqual(again.json()["skipped"][0]["reason"], "already_issued")
        self.assertEqual(ProgramCertificate.objects.count(), 2)

    def test_ineligible_learner_is_skipped(self):
        self.rule(min_attendance_percent=100)
        ProgramSession.objects.create(program=self.program, cohort=self.cohort, title_en="s", is_published=True)
        r = self.client.post(
            f"{API}cohorts/{self.cohort.pk}/certificates/approve/", {"user_ids": [self.learners[0].pk]}, format="json"
        )
        self.assertEqual(r.json()["issued"], [])
        self.assertEqual(r.json()["skipped"][0]["reason"], "attendance")

    def test_never_self_approval(self):
        self.rule()
        ProgramEnrollment.objects.create(
            user=self.staff, program=self.program, cohort=self.cohort, status=ProgramEnrollment.STATUS_COMPLETED
        )
        r = self.client.post(
            f"{API}cohorts/{self.cohort.pk}/certificates/approve/",
            {"user_ids": [self.staff.pk, self.learners[0].pk]}, format="json",
        )
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()["code"], "self_approval")
        self.assertEqual(ProgramCertificate.objects.count(), 0)

    def test_approve_needs_step_up_when_required(self):
        self.rule()
        with override_settings(ADMIN_MFA_REQUIRED=True):
            r = self.client.post(
                f"{API}cohorts/{self.cohort.pk}/certificates/approve/", {"user_ids": [self.learners[0].pk]}, format="json"
            )
        self.assertEqual(r.status_code, 403)
        self.assertEqual(ProgramCertificate.objects.count(), 0)

    def test_approve_input_checks(self):
        self.rule()
        url = f"{API}cohorts/{self.cohort.pk}/certificates/approve/"
        for body in ({}, {"user_ids": []}, {"user_ids": ["1"]}, {"user_ids": [True]}, {"user_ids": list(range(201))}):
            self.assertEqual(self.client.post(url, body, format="json").status_code, 400)

    def test_revoke_needs_reason_and_is_audited(self):
        cert = self.issue(self.enrols[0])
        url = f"{API}certificates/{cert.pk}/revoke/"
        self.assertEqual(self.client.post(url, {}, format="json").status_code, 400)
        self.assertEqual(self.client.post(url, {"reason": "fraud"}, format="json").status_code, 200)
        cert.refresh_from_db()
        self.assertTrue(cert.is_revoked)
        self.assertTrue(AdminAuditLog.objects.filter(action="certificate_revoked").exists())
        self.assertIsNotNone(self.issue(self.enrols[0]))  # returned, never re-issued
        self.assertEqual(ProgramCertificate.objects.count(), 1)

    def test_overview_staff_only_and_sponsor_group_size(self):
        self.issue(self.enrols[0])
        sponsor = Sponsor.objects.create(name="Acme")
        pool = SeatPool.objects.create(sponsor=sponsor, cohort=self.cohort, seats=10)
        for u in self.learners:
            SeatAssignment.objects.create(pool=pool, user=u)
        learner = APIClient()
        learner.force_authenticate(self.learners[0])
        self.assertEqual(learner.get(f"{API}certificates/overview/").status_code, 403)
        data = self.client.get(f"{API}certificates/overview/").json()
        self.assertEqual(data["programs"][0]["issued"], 1)
        self.assertTrue(data["sponsors"][0]["suppressed"])
        self.assertNotIn("learners", data["sponsors"][0])


@override_settings(**ON, PROGRAMS_ASSIGNMENTS_ENABLED=True, PROGRAMS_ASSESSMENT_GATE_ENABLED=True)
class ExamGateTests(CertBase):
    def setUp(self):
        super().setUp()
        self.exam = Assignment.objects.create(
            program=self.program, cohort=self.cohort, title_en="Exam", kind="exam", pass_percent=60,
            submission_types=["text"], visibility="published", max_points=100,
            due_at=timezone.now() + timedelta(days=1),
        )
        self.rule(require_exam=True)

    def _grade(self, user, points):
        sub = Submission.objects.create(assignment=self.exam, user=user, attempt=1, text="x")
        Grade.objects.create(submission=sub, points=points, final_points=points, status="released", released_at=timezone.now())

    def test_passing_the_exam_gets_issued_and_failing_does_not(self):
        self._grade(self.learners[0], 80)
        self._grade(self.learners[1], 30)
        url = f"{API}cohorts/{self.cohort.pk}/certificates/approve/"
        preview = self.client.get(f"{API}cohorts/{self.cohort.pk}/certificates/preview/").json()
        by_user = {r["user"]: r for r in preview["rows"]}
        self.assertTrue(by_user[self.learners[0].pk]["eligible"])
        self.assertEqual(by_user[self.learners[1].pk]["reasons"], ["exam"])
        r = self.client.post(url, {"user_ids": [u.pk for u in self.learners]}, format="json").json()
        self.assertEqual(r["issued"], [self.learners[0].pk])
        self.assertEqual(r["skipped"][0]["reason"], "exam")
        self.assertTrue(ProgramCertificate.objects.filter(user=self.learners[0]).exists())
        self.assertFalse(ProgramCertificate.objects.filter(user=self.learners[1]).exists())

    def test_auto_path_issues_after_pass_when_no_approval_needed(self):
        CertificateRule.objects.filter(cohort=self.cohort).update(require_approval=False)
        self.assertIsNone(self.issue(self.enrols[0]))
        self._grade(self.learners[0], 80)
        self.assertIsNotNone(self.issue(self.enrols[0]))


@override_settings(**ON)
class SimVerifiedTests(CertBase):
    """requires_sim_verified is refused by approval exactly as the automatic path refuses it."""

    def setUp(self):
        super().setUp()
        self.program.completion_rules = {"requires_sim_verified": True}
        self.program.save(update_fields=["completion_rules"])

    def test_automatic_path_refuses(self):
        self.assertIsNone(self.issue(self.enrols[0]))
        self.rule(require_approval=False)
        self.assertIsNone(self.issue(self.enrols[0]))

    def test_approval_refuses_with_reason_in_both_languages(self):
        self.rule()
        preview = self.client.get(f"{API}cohorts/{self.cohort.pk}/certificates/preview/").json()
        self.assertEqual(preview["eligible"], 0)
        r = self.client.post(
            f"{API}cohorts/{self.cohort.pk}/certificates/approve/", {"user_ids": [self.learners[0].pk]}, format="json"
        ).json()
        self.assertEqual(r["issued"], [])
        self.assertEqual(r["skipped"][0]["reason"], "sim_verified")
        label = r["skipped"][0]["reason_labels"][0]
        self.assertTrue(label["en"] and label["ar"])
        self.assertEqual(ProgramCertificate.objects.count(), 0)

    def test_shared_helper_directly(self):
        enrol = ProgramEnrollment.objects.select_related("user", "program").get(pk=self.enrols[0].pk)
        self.assertTrue(certificates.sim_verified_blocks(enrol))
        with mock.patch("api.programs.certificates.sim_verified_ok", return_value=True):
            self.assertFalse(certificates.sim_verified_blocks(enrol))
        self.program.completion_rules = {}
        self.program.save(update_fields=["completion_rules"])
        enrol = ProgramEnrollment.objects.select_related("user", "program").get(pk=self.enrols[0].pk)
        self.assertFalse(certificates.sim_verified_blocks(enrol))

    def test_approval_issues_once_the_check_passes(self):
        self.rule()
        with mock.patch("api.programs.certificates.sim_verified_ok", return_value=True):
            r = self.client.post(
                f"{API}cohorts/{self.cohort.pk}/certificates/approve/", {"user_ids": [self.learners[0].pk]}, format="json"
            ).json()
        self.assertEqual(r["issued"], [self.learners[0].pk])


@override_settings(**ON)
class OverviewQueryTests(CertBase):
    def _sponsors(self, n):
        for i in range(n):
            sponsor = Sponsor.objects.create(name=f"S{self.id()}-{i}-{Sponsor.objects.count()}")
            cohort = Cohort.objects.create(program=self.program, name=f"C{i}-{Cohort.objects.count()}", status="running")
            pool = SeatPool.objects.create(sponsor=sponsor, cohort=cohort, seats=10)
            for u in self.learners:
                SeatAssignment.objects.create(pool=pool, user=u)

    def _count(self):
        with CaptureQueriesContext(connection) as ctx:
            cert_rules.sponsor_aggregate()
        return len(ctx)

    def test_query_count_does_not_grow_with_sponsors(self):
        self._sponsors(2)
        few = self._count()
        self._sponsors(8)
        self.assertEqual(self._count(), few)

    def test_numbers_shown_from_five_learners(self):
        extra = [User.objects.create_user(email=f"x{i}@t.com", password=PW) for i in range(3)]
        sponsor = Sponsor.objects.create(name="Big")
        pool = SeatPool.objects.create(sponsor=sponsor, cohort=self.cohort, seats=10)
        for u in self.learners + extra:
            SeatAssignment.objects.create(pool=pool, user=u)
        self.issue(self.enrols[0])
        row = [s for s in cert_rules.sponsor_aggregate() if s["name"] == "Big"][0]
        self.assertEqual((row["suppressed"], row["learners"], row["completed"], row["certificates"]), (False, 5, 2, 1))


@override_settings(**ON)
class LearnerHoldTests(CertBase):
    def test_hold_shows_plain_reason_only_while_held(self):
        self.rule(require_assignments=True)
        Assignment.objects.create(
            program=self.program, cohort=self.cohort, title_en="a", kind=Assignment.KIND_ASSIGNMENT,
            submission_types=["text"], visibility="published", max_points=10,
            due_at=timezone.now() + timedelta(days=1),
        )
        e = ProgramEnrollment.objects.get(pk=self.enrols[0].pk)
        hold = cert_rules.hold_for(e)
        self.assertEqual([r["code"] for r in hold["reasons"]], ["assignments"])
        self.assertNotEqual(hold["reasons"][0]["en"], hold["reasons"][0]["ar"])
        CertificateRule.objects.update(require_assignments=False)
        self.assertEqual([r["code"] for r in cert_rules.hold_for(e)["reasons"]], ["awaiting_approval"])
        with override_settings(PROGRAMS_CERT_RULES_ENABLED=False):
            self.assertIsNone(cert_rules.hold_for(e))
        CertificateRule.objects.update(require_approval=False)
        self.assertIsNone(cert_rules.hold_for(e))


@override_settings(**ON)
class HoldQueryTests(CertBase):
    def _count(self, enrol):
        e = ProgramEnrollment.objects.get(pk=enrol.pk)
        with CaptureQueriesContext(connection) as ctx:
            cert_rules.hold_for(e)
        return len(ctx)

    def test_query_count_is_small_and_does_not_grow_with_cohort_size(self):
        self.rule(require_assignments=True, min_attendance_percent=50, require_approval=True)
        for i in range(3):
            ProgramSession.objects.create(
                program=self.program, cohort=self.cohort, order=i + 1, title_en=f"s{i}", is_published=True
            )
        small = self._count(self.enrols[0])
        for i in range(10):
            u = User.objects.create_user(email=f"x{i}@t.com", password=PW)
            ProgramEnrollment.objects.create(
                user=u, program=self.program, cohort=self.cohort, status=ProgramEnrollment.STATUS_COMPLETED
            )
        big = self._count(self.enrols[0])
        self.assertEqual(small, big)
        self.assertLessEqual(big, 12)

    def test_no_queries_beyond_the_status_check_when_flag_off_or_not_completed(self):
        with override_settings(PROGRAMS_CERT_RULES_ENABLED=False):
            self.assertEqual(self._count(self.enrols[0]), 0)
        ProgramEnrollment.objects.filter(pk=self.enrols[1].pk).update(status=ProgramEnrollment.STATUS_ACTIVE)
        self.assertEqual(self._count(self.enrols[1]), 0)


@override_settings(**ON)
class PublicVerifyTests(CertBase):
    def test_valid_and_revoked_show_only_allowed_fields(self):
        cert = self.issue(self.enrols[0])
        anon = APIClient()
        body = anon.get(f"{VERIFY}{cert.verification_code}/").json()
        self.assertEqual(body["status"], "valid")
        self.assertEqual(
            set(body["certificate"]), {"kind", "program_title", "program_kind", "recipient_name", "issued_at", "verification_code"}
        )
        cert.revoke("test")
        body = anon.get(f"{VERIFY}{cert.verification_code}/").json()
        self.assertEqual(body["status"], "revoked")
        self.assertFalse(body["valid"])
        self.assertTrue(body["message_en"] and body["message_ar"])
        self.assertNotEqual(body["message_en"], body["message_ar"])
        unknown = anon.get(f"{VERIFY}{'c' * 64}/").json()
        self.assertTrue(unknown["message_en"] and unknown["message_ar"])

    def test_bad_shape_and_unknown_codes_are_404(self):
        anon = APIClient()
        self.assertEqual(anon.get(f"{VERIFY}abc/").status_code, 404)
        self.assertEqual(anon.get(f"{VERIFY}{'a' * 64}/").status_code, 404)

    def test_rate_limited(self):
        anon = APIClient()
        codes = [anon.get(f"{VERIFY}{'b' * 64}/").status_code for _ in range(35)]
        self.assertEqual(codes[0], 404)
        self.assertIn(429, codes)
