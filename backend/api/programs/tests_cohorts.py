"""P19-A1-T1/T4: cohorts, the three constraint swaps, cohort isolation, flag off by default."""
from django.db import IntegrityError, transaction
from django.test import override_settings
from rest_framework.test import APIClient

from api.programs import certificates
from api.programs.cohort_scope import scope_to_user_cohorts
from api.programs.flags import cohorts_enabled
from api.programs.models import (
    Cohort,
    CohortMember,
    Program,
    ProgramCertificate,
    ProgramEnrollment,
    ProgramSession,
)
from api.programs.tests import Base, User

BASE = "/api/v1/programs/"
ON = dict(PROGRAMS_ENABLED=True, PROGRAMS_COHORTS_ENABLED=True)


class CohortBase(Base):
    def setUp(self):
        super().setUp()
        self.program.status = "published"
        self.program.access_mode = "free"
        self.program.save()
        self.ca = Cohort.objects.create(program=self.program, name="A", status="open", capacity=2)
        self.cb = Cohort.objects.create(program=self.program, name="B", status="open")
        self.third = User.objects.create_user(email="t@t.com", password="Str0ng-Test-Pass!42")
        self.client = APIClient()

    def enroll(self, user, cohort=None):
        return ProgramEnrollment.objects.create(user=user, program=self.program, cohort=cohort)

    def session(self, order, cohort=None, url="https://meet.example.com/x"):
        return ProgramSession.objects.create(
            program=self.program, order=order, title_en=f"S{order}", is_published=True, cohort=cohort, join_url=url
        )


class FlagTests(CohortBase):
    def test_default_off(self):
        self.assertFalse(cohorts_enabled())

    @override_settings(PROGRAMS_ENABLED=False, PROGRAMS_COHORTS_ENABLED=True)
    def test_needs_programs_on(self):
        self.assertFalse(cohorts_enabled())

    @override_settings(**ON)
    def test_on(self):
        self.assertTrue(cohorts_enabled())


class ConstraintSwapTests(CohortBase):
    def boom(self, fn):
        with self.assertRaises(IntegrityError), transaction.atomic():
            fn()

    def test_enrollment_legacy_still_unique(self):
        self.enroll(self.user)
        self.boom(lambda: self.enroll(self.user))

    def test_enrollment_one_per_cohort_but_many_cohorts(self):
        self.enroll(self.user)
        self.enroll(self.user, self.ca)
        self.enroll(self.user, self.cb)
        self.boom(lambda: self.enroll(self.user, self.ca))

    def test_session_order_legacy_still_unique(self):
        self.session(1)
        self.boom(lambda: self.session(1))

    def test_session_order_per_cohort(self):
        self.session(1)
        self.session(1, self.ca)
        self.session(1, self.cb)
        self.boom(lambda: self.session(1, self.ca))

    def test_certificate_per_cohort(self):
        mk = lambda c: ProgramCertificate.objects.create(user=self.user, program=self.program, cohort=c)
        mk(None)
        mk(self.ca)
        mk(self.cb)
        self.boom(lambda: mk(None))
        self.boom(lambda: mk(self.ca))

    def test_member_unique_per_role(self):
        CohortMember.objects.create(cohort=self.ca, user=self.user, role="learner")
        CohortMember.objects.create(cohort=self.ca, user=self.user, role="instructor")
        self.boom(lambda: CohortMember.objects.create(cohort=self.ca, user=self.user, role="learner"))

    def test_cohort_dates_and_name(self):
        self.boom(lambda: Cohort.objects.create(program=self.program, name="A"))
        import datetime

        self.boom(
            lambda: Cohort.objects.create(
                program=self.program, name="C", starts_on=datetime.date(2027, 2, 1), ends_on=datetime.date(2027, 1, 1)
            )
        )

    def test_certificate_issued_in_enrollment_cohort(self):
        e1 = self.enroll(self.user)
        e2 = self.enroll(self.user, self.ca)
        for e in (e1, e2):
            e.status = "completed"
            e.save()
        c1 = certificates.issue_if_earned(e1)
        c2 = certificates.issue_if_earned(e2)
        self.assertNotEqual(c1.pk, c2.pk)
        self.assertIsNone(c1.cohort_id)
        self.assertEqual(c2.cohort_id, self.ca.pk)
        self.assertEqual(certificates.issue_if_earned(e2).pk, c2.pk)


class SessionsIsolationTests(CohortBase):
    """GET /programs/<slug>/sessions/"""

    def setUp(self):
        super().setUp()
        self.enroll(self.user, self.ca)
        self.enroll(self.other, self.cb)
        self.enroll(self.third)
        self.session(1)
        self.session(2, self.ca, "https://a.example.com/j")
        self.session(3, self.cb, "https://b.example.com/j")

    def titles(self, user):
        self.client.force_authenticate(user)
        return {r["title"] for r in self.client.get(BASE + "p1/sessions/").json()["results"]}

    @override_settings(**ON)
    def test_learner_of_a_never_sees_b(self):
        self.assertEqual(self.titles(self.user), {"S1", "S2"})
        body = str(self.client.get(BASE + "p1/sessions/").json())
        self.assertNotIn("b.example.com", body)

    @override_settings(**ON)
    def test_learner_of_b_never_sees_a(self):
        self.assertEqual(self.titles(self.other), {"S1", "S3"})
        self.assertNotIn("a.example.com", str(self.client.get(BASE + "p1/sessions/").json()))

    @override_settings(**ON)
    def test_legacy_learner_and_anonymous_see_shared_only(self):
        self.assertEqual(self.titles(self.third), {"S1"})
        self.client.force_authenticate(None)
        self.assertEqual({r["title"] for r in self.client.get(BASE + "p1/sessions/").json()["results"]}, {"S1"})

    @override_settings(**ON)
    def test_instructor_member_sees_own_cohort(self):
        CohortMember.objects.create(cohort=self.cb, user=self.third, role="instructor")
        self.assertEqual(self.titles(self.third), {"S1", "S3"})

    @override_settings(PROGRAMS_ENABLED=True, PROGRAMS_COHORTS_ENABLED=False)
    def test_flag_off_hides_cohort_sessions(self):
        self.assertEqual(self.titles(self.user), {"S1"})

    @override_settings(**ON)
    def test_dropped_enrollment_loses_cohort_sessions(self):
        ProgramEnrollment.objects.filter(user=self.user).update(status="dropped")
        self.assertEqual(self.titles(self.user), {"S1"})

    @override_settings(**ON)
    def test_helper_scopes_any_queryset(self):
        qs = scope_to_user_cohorts(ProgramSession.objects.all(), self.user, program=self.program)
        self.assertEqual(set(qs.values_list("order", flat=True)), {1, 2})


class EnrollTests(CohortBase):
    """POST /programs/<slug>/enroll/"""

    def post(self, user, **body):
        self.client.force_authenticate(user)
        return self.client.post(BASE + "p1/enroll/", {"confirm_18": True, **body}, format="json")

    @override_settings(**ON)
    def test_join_cohort_creates_member(self):
        r = self.post(self.user, cohort=self.ca.pk)
        self.assertEqual(r.status_code, 201)
        e = ProgramEnrollment.objects.get(user=self.user)
        self.assertEqual(e.cohort_id, self.ca.pk)
        self.assertTrue(CohortMember.objects.filter(cohort=self.ca, user=self.user, role="learner").exists())
        self.assertEqual(self.post(self.user, cohort=self.ca.pk).status_code, 200)
        self.assertEqual(ProgramEnrollment.objects.filter(user=self.user).count(), 1)

    @override_settings(PROGRAMS_ENABLED=True, PROGRAMS_COHORTS_ENABLED=False)
    def test_flag_off_ignores_cohort(self):
        self.assertEqual(self.post(self.user, cohort=self.ca.pk).status_code, 201)
        self.assertIsNone(ProgramEnrollment.objects.get(user=self.user).cohort_id)
        self.assertFalse(CohortMember.objects.exists())

    @override_settings(**ON)
    def test_no_cohort_is_legacy(self):
        self.assertEqual(self.post(self.user).status_code, 201)
        self.assertIsNone(ProgramEnrollment.objects.get(user=self.user).cohort_id)

    @override_settings(**ON)
    def test_unavailable_cohorts_refused(self):
        other_program = Program.objects.create(slug="p2", title_en="Other", status="published", access_mode="free")
        foreign = Cohort.objects.create(program=other_program, name="X", status="open")
        draft = Cohort.objects.create(program=self.program, name="D", status="draft")
        for pk in (foreign.pk, draft.pk, 99999, "abc"):
            with self.subTest(pk=pk):
                self.assertEqual(self.post(self.user, cohort=pk).status_code, 400)
        self.assertFalse(ProgramEnrollment.objects.exists())

    @override_settings(**ON)
    def test_full_cohort(self):
        self.assertEqual(self.post(self.user, cohort=self.ca.pk).status_code, 201)
        self.assertEqual(self.post(self.other, cohort=self.ca.pk).status_code, 201)
        self.assertEqual(self.post(self.third, cohort=self.ca.pk).status_code, 409)
        self.assertEqual(self.ca.enrollments.count(), 2)

    @override_settings(**ON)
    def test_same_learner_in_two_cohorts(self):
        self.assertEqual(self.post(self.user, cohort=self.ca.pk).status_code, 201)
        self.assertEqual(self.post(self.user, cohort=self.cb.pk).status_code, 201)


class MyProgramsAndDetailIsolationTests(CohortBase):
    """GET /programs/me/ and GET /programs/<slug>/"""

    def setUp(self):
        super().setUp()
        self.ea = self.enroll(self.user, self.ca)
        self.eb = self.enroll(self.other, self.cb)

    @override_settings(**ON)
    def test_my_programs_only_own_cohort_enrollment(self):
        self.client.force_authenticate(self.user)
        rows = self.client.get(BASE + "me/").json()["results"]
        self.assertEqual(len(rows), 1)
        self.client.force_authenticate(self.third)
        self.assertEqual(self.client.get(BASE + "me/").json()["results"], [])

    @override_settings(**ON)
    def test_certificate_of_other_cohort_not_shown(self):
        ProgramCertificate.objects.create(user=self.user, program=self.program, cohort=self.cb)
        self.client.force_authenticate(self.user)
        row = self.client.get(BASE + "me/").json()["results"][0]
        self.assertIsNone(row["certificate"])

    @override_settings(**ON)
    def test_detail_shows_only_own_enrollment(self):
        self.client.force_authenticate(self.third)
        self.assertIsNone(self.client.get(BASE + "p1/").json()["enrollment"])
        self.client.force_authenticate(self.user)
        self.assertIsNotNone(self.client.get(BASE + "p1/").json()["enrollment"])
