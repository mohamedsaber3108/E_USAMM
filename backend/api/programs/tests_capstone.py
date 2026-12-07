"""P10-S2-T01: capstone item gate. Flag ON and OFF."""
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import override_settings
from rest_framework.test import APIClient

from api.courses.models import CourseEnrollment
from api.programs import services
from api.programs.models import ProgramEnrollment, ProgramItem
from api.programs.tests import Base
from api.simulations.models import SimulationSession

BASE = "/api/v1/programs/"


class CapstoneRuleTests(Base):
    def setUp(self):
        super().setUp()
        for i, c in enumerate(self.courses):
            ProgramItem.objects.create(program=self.program, order=i, item_type="course", course=c)
        self.cap = ProgramItem.objects.create(
            program=self.program, order=3, item_type="simulation",
            simulation_template=self.sim, is_capstone=True,
        )
        self.enr = ProgramEnrollment.objects.create(user=self.user, program=self.program)

    def finish_courses(self):
        for c in self.courses:
            CourseEnrollment.objects.update_or_create(user=self.user, course=c, defaults={"status": "completed"})

    def test_courses_done_but_capstone_open_is_not_complete(self):
        self.finish_courses()
        services.recompute(self.enr)
        self.enr.refresh_from_db()
        self.assertEqual(self.enr.status, "active")
        self.assertEqual(self.enr.progress_percentage, 75)
        self.assertIsNone(self.enr.completed_at)

    def test_capstone_done_completes(self):
        self.finish_courses()
        SimulationSession.objects.create(user=self.user, template=self.sim, status="completed")
        services.recompute(self.enr)
        self.enr.refresh_from_db()
        self.assertEqual((self.enr.status, self.enr.progress_percentage), ("completed", 100))

    def test_capstone_beats_min_required_items(self):
        self.program.completion_rules = {"min_required_items": 2}
        self.program.save()
        for c in self.courses[:2]:
            CourseEnrollment.objects.create(user=self.user, course=c, status="completed")
        services.recompute(self.enr)
        self.enr.refresh_from_db()
        self.assertEqual(self.enr.status, "active")
        self.assertLess(self.enr.progress_percentage, 100)

    def test_capstone_only_does_not_complete_without_other_items(self):
        SimulationSession.objects.create(user=self.user, template=self.sim, status="completed")
        services.recompute(self.enr)
        self.enr.refresh_from_db()
        self.assertEqual(self.enr.status, "active")

    def test_no_certificate_before_capstone(self):
        self.finish_courses()
        services.recompute(self.enr)
        self.assertEqual(self.user.program_certificates.count(), 0)
        SimulationSession.objects.create(user=self.user, template=self.sim, status="completed")
        services.recompute(self.enr)
        self.assertEqual(self.user.program_certificates.count(), 1)

    def test_program_without_capstone_unchanged(self):
        self.cap.is_capstone = False
        self.cap.required = False
        self.cap.save()
        self.finish_courses()
        services.recompute(self.enr)
        self.enr.refresh_from_db()
        self.assertEqual(self.enr.status, "completed")


class CapstoneConstraintTests(Base):
    def test_only_one_capstone_per_program(self):
        ProgramItem.objects.create(program=self.program, order=1, item_type="simulation",
                                   simulation_template=self.sim, is_capstone=True)
        with self.assertRaises(IntegrityError), transaction.atomic():
            ProgramItem.objects.create(program=self.program, order=2, item_type="simulation",
                                       simulation_template=self.sim, is_capstone=True)

    def test_course_cannot_be_capstone(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            ProgramItem.objects.create(program=self.program, order=1, item_type="course",
                                       course=self.courses[0], is_capstone=True)

    def test_optional_item_cannot_be_capstone(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            ProgramItem.objects.create(program=self.program, order=1, item_type="simulation",
                                       simulation_template=self.sim, is_capstone=True, required=False)

    def test_clean_rejects_bad_capstone(self):
        bad = ProgramItem(program=self.program, order=1, item_type="course",
                          course=self.courses[0], is_capstone=True)
        with self.assertRaises(ValidationError):
            bad.clean()


class CapstoneApiTests(Base):
    def setUp(self):
        super().setUp()
        self.program.status = "published"
        self.program.access_mode = "free"
        self.program.save()
        ProgramItem.objects.create(program=self.program, order=0, item_type="course", course=self.courses[0])
        ProgramItem.objects.create(program=self.program, order=1, item_type="simulation",
                                   simulation_template=self.sim, is_capstone=True)
        self.client = APIClient()

    @override_settings(PROGRAMS_ENABLED=True)
    def test_flag_on_detail_flags_the_capstone(self):
        items = self.client.get(BASE + "p1/").json()["items"]
        self.assertEqual([i["capstone"] for i in items], [False, True])

    @override_settings(PROGRAMS_ENABLED=True)
    def test_flag_on_enrolled_learner_not_complete_until_capstone(self):
        self.client.force_authenticate(self.user)
        self.client.post(BASE + "p1/enroll/")
        CourseEnrollment.objects.create(user=self.user, course=self.courses[0], status="completed")
        body = self.client.get(BASE + "p1/").json()
        self.assertEqual(body["enrollment"]["status"], "active")
        SimulationSession.objects.create(user=self.user, template=self.sim, status="completed")
        body = self.client.get(BASE + "p1/").json()
        self.assertEqual(body["enrollment"]["status"], "completed")

    @override_settings(PROGRAMS_ENABLED=False)
    def test_flag_off_is_404(self):
        self.assertEqual(self.client.get(BASE + "p1/").status_code, 404)
