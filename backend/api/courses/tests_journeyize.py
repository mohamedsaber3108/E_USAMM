"""P01 task 10: journeyize_courses command."""

from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError

from api.courses.models import Card, Course, CourseModule, JourneyMigrationLog, Lesson
from api.courses.tests_journey_models import JourneyModelsBase

TYPES = ["knowledge", "knowledge", "quiz", "action", "discussion", "power"]


class JourneyizeTests(JourneyModelsBase):
    def setUp(self):
        super().setUp()
        self.other = Course.objects.create(
            title="Other", slug="other", description="d", category=self.course.category,
            difficulty="beginner", duration_hours=1, instructor=self.teacher, status="published",
        )
        for course in (self.course, self.other):
            for i in range(20):
                Card.objects.create(
                    course=course, card_id=f"c{i}", card_type=TYPES[i % 6], title=f"T{i}",
                    content=f"body {i}", order=i,
                )

    def run_cmd(self, *args):
        out = StringIO()
        call_command("journeyize_courses", *args, stdout=out)
        return out.getvalue()

    def snapshot(self, course):
        return list(Card.objects.filter(course=course).order_by("id").values_list(
            "id", "title", "content", "details", "lesson_id", "phase"))

    def counts(self):
        return (Lesson.objects.count(), CourseModule.objects.count(), JourneyMigrationLog.objects.count())

    def test_dry_run_writes_nothing(self):
        before = (self.snapshot(self.course), self.counts())
        out = self.run_cmd()
        self.assertIn("legacy: 20 cards -> 3 lessons", out)
        self.assertEqual((self.snapshot(self.course), self.counts()), before)
        self.course.refresh_from_db()
        self.assertEqual(self.course.structure_version, 1)

    def test_apply_requires_course(self):
        with self.assertRaises(CommandError):
            self.run_cmd("--apply")
        with self.assertRaises(CommandError):
            self.run_cmd("--revert")
        self.assertEqual(self.counts(), (0, 0, 0))

    def test_apply_sets_fields_and_log(self):
        content_before = [(c[0], c[1], c[2], c[3]) for c in self.snapshot(self.course)]
        self.run_cmd("--apply", "--course", "legacy", "--by", "tester")
        self.course.refresh_from_db()
        self.assertEqual(self.course.structure_version, 2)
        cards = Card.objects.filter(course=self.course)
        self.assertFalse(cards.filter(lesson__isnull=True).exists())
        self.assertFalse(cards.filter(phase__isnull=True).exists())
        self.assertEqual(Lesson.objects.count(), 3)
        self.assertEqual(CourseModule.objects.filter(course=self.course).count(), 1)
        first = cards.order_by("order").first()
        self.assertEqual(first.phase, "hook")
        self.assertEqual(cards.get(card_id="c1").phase, "explain")
        log = JourneyMigrationLog.objects.get()
        self.assertEqual((log.course, log.applied_by, log.reverted), (self.course, "tester", False))
        self.assertEqual(len(log.summary["card_ids"]), 20)
        after = [(c[0], c[1], c[2], c[3]) for c in self.snapshot(self.course)]
        self.assertEqual(after, content_before)

    def test_second_apply_is_noop(self):
        self.run_cmd("--apply", "--course", "legacy")
        state = (self.snapshot(self.course), self.counts())
        self.run_cmd("--apply", "--course", "legacy")
        self.assertEqual((self.snapshot(self.course), self.counts()), state)

    def test_revert_and_other_course_untouched(self):
        other_before = self.snapshot(self.other)
        self.run_cmd("--apply", "--course", "legacy")
        self.run_cmd("--revert", "--course", "legacy")
        self.course.refresh_from_db()
        self.assertEqual(self.course.structure_version, 1)
        self.assertFalse(Card.objects.filter(course=self.course, lesson__isnull=False).exists())
        self.assertEqual(Lesson.objects.count(), 3)  # created rows are kept
        self.assertTrue(JourneyMigrationLog.objects.get().reverted)
        self.assertEqual(self.snapshot(self.other), other_before)
        self.other.refresh_from_db()
        self.assertEqual(self.other.structure_version, 1)
        # apply again reuses the kept empty lessons
        self.run_cmd("--apply", "--course", "legacy")
        self.assertEqual(Lesson.objects.count(), 3)
        self.assertEqual(JourneyMigrationLog.objects.count(), 2)

    def test_existing_lessons_are_used(self):
        module = CourseModule.objects.create(course=self.course, title="M", position=1)
        lesson = Lesson.objects.create(module=module, title="L", position=1)
        self.run_cmd("--apply", "--course", "legacy")
        self.assertEqual(Card.objects.filter(lesson=lesson).count(), 8)
        self.assertEqual(CourseModule.objects.filter(course=self.course).count(), 1)
