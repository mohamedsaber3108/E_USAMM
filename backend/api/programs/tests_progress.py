"""P10 T2: completion_rules validator, ProgramItemProgress, recompute()."""
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from api.courses.models import CourseEnrollment
from api.programs import services
from api.programs.models import Program, ProgramEnrollment, ProgramItem, ProgramItemProgress
from api.programs.rules import required_target, validate_completion_rules
from api.programs.tests import Base
from api.simulations.models import SimulationSession


class RulesTests(Base):
    def test_good_rules_pass(self):
        validate_completion_rules({})
        validate_completion_rules({"min_required_items": 2, "ordered": True, "requires_sim_verified": False})
        validate_completion_rules(None)

    def test_bad_rules_rejected(self):
        bad = [
            [],
            "x",
            {"min_attendance_pct": 0},  # P10-S2-T14: the key is allowed now, but only 1 to 100
            {"min_assignment_score": 60},
            {"final_assessment_item": 1},
            {"min_required_items": 0},
            {"min_required_items": -1},
            {"min_required_items": "2"},
            {"min_required_items": True},
            {"ordered": "yes"},
            {"requires_sim_verified": 1},
        ]
        for rules in bad:
            with self.subTest(rules=rules), self.assertRaises(ValidationError):
                validate_completion_rules(rules)

    def test_model_clean_uses_validator(self):
        self.program.completion_rules = {"nope": 1}
        with self.assertRaises(ValidationError):
            self.program.full_clean()

    def test_required_target(self):
        self.assertEqual(required_target({}, 4), 4)
        self.assertEqual(required_target({"min_required_items": 2}, 4), 2)
        self.assertEqual(required_target({"min_required_items": 9}, 4), 4)

    def test_no_item_cap(self):
        for i in range(60):
            c = self.courses[0]
            ProgramItem.objects.create(program=self.program, order=i, item_type="course", course=c)
        self.assertEqual(self.program.items.count(), 60)


class RecomputeTests(Base):
    def setUp(self):
        super().setUp()
        for i, c in enumerate(self.courses):
            ProgramItem.objects.create(program=self.program, order=i, item_type="course", course=c)
        self.enr = ProgramEnrollment.objects.create(user=self.user, program=self.program)

    def finish(self, course, status="completed"):
        CourseEnrollment.objects.update_or_create(user=self.user, course=course, defaults={"status": status})

    def rows(self):
        return list(ProgramItemProgress.objects.filter(enrollment=self.enr).values_list("item__order", "status"))

    def test_item_progress_unique(self):
        services.recompute(self.enr)
        row = ProgramItemProgress.objects.first()
        with self.assertRaises(IntegrityError), transaction.atomic():
            ProgramItemProgress.objects.create(enrollment=self.enr, item=row.item)

    def test_nothing_started(self):
        services.recompute(self.enr)
        self.assertEqual(self.rows(), [(0, "not_started"), (1, "not_started"), (2, "not_started")])
        self.enr.refresh_from_db()
        self.assertEqual((self.enr.status, self.enr.progress_percentage), ("active", 0))

    def test_all_required_complete(self):
        for c in self.courses:
            self.finish(c)
        services.recompute(self.enr)
        self.enr.refresh_from_db()
        self.assertEqual((self.enr.status, self.enr.progress_percentage), ("completed", 100))
        self.assertIsNotNone(self.enr.completed_at)

    def test_partial_is_active_with_percent(self):
        self.finish(self.courses[0])
        self.finish(self.courses[1], "active")
        services.recompute(self.enr)
        self.enr.refresh_from_db()
        self.assertEqual(self.enr.status, "active")
        self.assertEqual(self.enr.progress_percentage, 33)
        self.assertEqual(self.rows(), [(0, "completed"), (1, "in_progress"), (2, "not_started")])

    def test_recompute_twice_same_rows(self):
        self.finish(self.courses[0])
        services.recompute(self.enr)
        first = self.rows()
        stamp = ProgramItemProgress.objects.get(item__order=0).completed_at
        services.recompute(self.enr)
        self.assertEqual(self.rows(), first)
        self.assertEqual(ProgramItemProgress.objects.count(), 3)
        self.assertEqual(ProgramItemProgress.objects.get(item__order=0).completed_at, stamp)

    def test_dropped_enrollment_is_not_complete(self):
        for c in self.courses:
            self.finish(c)
        self.enr.status = "dropped"
        self.enr.save()
        services.recompute(self.enr)
        self.enr.refresh_from_db()
        self.assertEqual(self.enr.status, "dropped")
        self.assertEqual(ProgramItemProgress.objects.count(), 0)

    def test_dropped_course_enrollment_does_not_count(self):
        self.finish(self.courses[0], "dropped")
        services.recompute(self.enr)
        self.assertEqual(self.rows()[0], (0, "not_started"))

    def test_optional_item_does_not_block(self):
        ProgramItem.objects.filter(program=self.program, order=2).update(required=False)
        self.finish(self.courses[0])
        self.finish(self.courses[1])
        services.recompute(self.enr)
        self.enr.refresh_from_db()
        self.assertEqual(self.enr.status, "completed")

    def test_min_required_items(self):
        self.program.completion_rules = {"min_required_items": 2}
        self.program.save()
        self.finish(self.courses[0])
        self.finish(self.courses[2])
        services.recompute(self.enr)
        self.enr.refresh_from_db()
        self.assertEqual(self.enr.status, "completed")

    def test_ordered_counts_only_unbroken_run(self):
        self.program.completion_rules = {"ordered": True}
        self.program.save()
        self.finish(self.courses[1])
        self.finish(self.courses[2])
        services.recompute(self.enr)
        self.enr.refresh_from_db()
        self.assertEqual((self.enr.status, self.enr.progress_percentage), ("active", 0))

    def test_regression_reopens_enrollment(self):
        for c in self.courses:
            self.finish(c)
        services.recompute(self.enr)
        self.finish(self.courses[2], "active")
        services.recompute(self.enr)
        self.enr.refresh_from_db()
        self.assertEqual(self.enr.status, "active")
        self.assertIsNone(self.enr.completed_at)

    def test_never_writes_to_courses(self):
        self.finish(self.courses[0], "active")
        before = CourseEnrollment.objects.get(user=self.user, course=self.courses[0]).status
        services.recompute(self.enr)
        after = CourseEnrollment.objects.get(user=self.user, course=self.courses[0]).status
        self.assertEqual((before, after), ("active", "active"))

    def test_simulation_item(self):
        ProgramItem.objects.create(program=self.program, order=3, item_type="simulation", simulation_template=self.sim)
        services.recompute(self.enr)
        self.assertEqual(self.rows()[3], (3, "not_started"))
        s = SimulationSession.objects.create(user=self.user, template=self.sim, status="in_progress")
        services.recompute(self.enr)
        self.assertEqual(self.rows()[3], (3, "in_progress"))
        s.status = "completed"
        s.save()
        services.recompute(self.enr)
        self.assertEqual(self.rows()[3], (3, "completed"))

    def test_other_users_progress_ignored(self):
        CourseEnrollment.objects.create(user=self.other, course=self.courses[0], status="completed")
        services.recompute(self.enr)
        self.assertEqual(self.rows()[0], (0, "not_started"))
