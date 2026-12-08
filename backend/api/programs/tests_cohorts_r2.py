"""PR 332 review fixes: active-membership access, per-cohort links, instructor access, reverse guard."""
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase, override_settings

from api.programs.models import Cohort, CohortMember, Program, ProgramEnrollment
from api.programs.tests_cohorts import BASE, ON, CohortBase


class ActiveAccessTests(CohortBase):
    def setUp(self):
        super().setUp()
        self.session(1)
        self.session(2, self.ca, "https://a.example.com/j")
        self.session(3, self.cb, "https://b.example.com/j")

    def rows(self, user):
        self.client.force_authenticate(user)
        return {r["title"]: r for r in self.client.get(BASE + "p1/sessions/").json()["results"]}

    @override_settings(**ON)
    def test_dropped_learner_with_member_row_loses_cohort(self):
        self.enroll(self.user, self.ca)
        CohortMember.objects.create(cohort=self.ca, user=self.user, role="learner")
        self.assertIn("S2", self.rows(self.user))
        ProgramEnrollment.objects.filter(user=self.user).update(status="dropped")
        body = str(self.rows(self.user))
        self.assertNotIn("S2", body)
        self.assertNotIn("a.example.com", body)

    @override_settings(**ON)
    def test_member_row_without_enrolment_grants_nothing(self):
        CohortMember.objects.create(cohort=self.ca, user=self.third, role="learner")
        self.assertEqual(set(self.rows(self.third)), {"S1"})

    @override_settings(**ON)
    def test_two_cohorts_links_only_for_own_cohort(self):
        self.enroll(self.user, self.ca)
        self.enroll(self.other, self.cb)
        rows = self.rows(self.user)
        self.assertEqual(set(rows), {"S1", "S2"})
        self.assertIn("join_url", rows["S2"])
        # A learner enrolled only in cohort A gets no link for cohort B.
        self.assertNotIn("b.example.com", str(rows))
        rows_b = self.rows(self.other)
        self.assertEqual(set(rows_b), {"S1", "S3"})
        self.assertNotIn("a.example.com", str(rows_b))

    @override_settings(**ON)
    def test_legacy_enrolment_gets_no_cohort_links(self):
        self.enroll(self.third)
        rows = self.rows(self.third)
        self.assertEqual(set(rows), {"S1"})
        self.assertIn("join_url", rows["S1"])

    @override_settings(**ON)
    def test_instructor_without_enrolment_gets_own_cohort_links_only(self):
        CohortMember.objects.create(cohort=self.cb, user=self.third, role="instructor")
        rows = self.rows(self.third)
        self.assertEqual(set(rows), {"S1", "S3"})
        self.assertEqual(rows["S3"]["join_url"], "https://b.example.com/j")
        self.assertFalse(rows["S1"]["links_visible"])
        self.assertNotIn("a.example.com", str(rows))

    @override_settings(**ON)
    def test_assistant_without_enrolment_gets_links(self):
        CohortMember.objects.create(cohort=self.ca, user=self.third, role="assistant")
        self.assertIn("join_url", self.rows(self.third)["S2"])


class ReverseGuardTests(TransactionTestCase):
    def migrate(self, target):
        ex = MigrationExecutor(connection)
        ex.migrate([("programs", target)])
        return MigrationExecutor(connection).loader.project_state([("programs", target)]).apps

    def tearDown(self):
        MigrationExecutor(connection).migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())

    def test_reverse_with_zero_rows_works(self):
        self.migrate("0005_programsession")
        self.migrate("0006_cohorts_constraint_swaps")

    def test_reverse_with_a_cohort_refuses(self):
        program = Program.objects.create(slug="g", title_en="G")
        Cohort.objects.create(program=program, name="A")
        with self.assertRaisesMessage(RuntimeError, "Cannot reverse programs 0006"):
            self.migrate("0005_programsession")
        self.assertTrue(Cohort.objects.exists())
