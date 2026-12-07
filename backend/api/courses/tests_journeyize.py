"""P01 task 10: journeyize_courses command."""

from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError

from api.courses.models import Card, CardProgress, CourseEnrollment, Course, CourseModule, JourneyMigrationLog, Lesson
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

    def test_partly_full_last_lesson(self):
        self.run_cmd("--apply", "--course", "legacy")
        sizes = [l.cards.count() for l in Lesson.objects.order_by("id")]
        self.assertEqual(sizes, [8, 8, 4])

    def test_progress_and_enrollment_survive_apply_and_revert(self):
        enr = CourseEnrollment.objects.create(user=self.teacher, course=self.course)
        card = Card.objects.get(course=self.course, card_id="c0")
        CardProgress.objects.create(enrollment=enr, card=card, is_revealed=True)
        key = lambda: (
            list(CourseEnrollment.objects.values_list("id", "user_id", "course_id", "status")),
            list(CardProgress.objects.values_list("id", "enrollment_id", "card_id", "is_revealed")),
        )
        before = key()
        self.run_cmd("--apply", "--course", "legacy")
        self.assertEqual(key(), before)
        self.run_cmd("--revert", "--course", "legacy")
        self.assertEqual(key(), before)

    def test_revert_skips_edited_card(self):
        self.run_cmd("--apply", "--course", "legacy")
        edited = Card.objects.get(course=self.course, card_id="c0")
        new_lesson = Lesson.objects.exclude(id=edited.lesson_id).first()
        Card.objects.filter(pk=edited.pk).update(lesson=new_lesson)
        out = self.run_cmd("--revert", "--course", "legacy")
        self.assertIn("1 edited cards skipped", out)
        edited.refresh_from_db()
        self.assertEqual(edited.lesson_id, new_lesson.id)
        self.assertEqual(Card.objects.filter(course=self.course, lesson__isnull=False).count(), 1)
        self.course.refresh_from_db()
        self.assertEqual(self.course.structure_version, 1)

    def test_empty_course_stays_v1_without_log(self):
        Card.objects.filter(course=self.course).delete()
        out = self.run_cmd("--apply", "--course", "legacy")
        self.assertIn("nothing to place", out)
        self.course.refresh_from_db()
        self.assertEqual(self.course.structure_version, 1)
        self.assertEqual(JourneyMigrationLog.objects.count(), 0)

    def test_scaffolded_card_can_be_journeyized_and_is_reported(self):
        bad = Card.objects.get(course=self.course, card_id="c3")
        Card.objects.filter(pk=bad.pk).update(content_ar="x التفاصيل التقنية: y")
        before = Card.objects.get(pk=bad.pk).content_ar
        self.run_cmd("--apply", "--course", "legacy")
        bad.refresh_from_db()
        self.assertEqual(bad.content_ar, before)
        self.assertIsNotNone(bad.lesson_id)
        out = StringIO()
        call_command("report_card_scaffolding", "--slugs", "legacy", "other", stdout=out)
        text = out.getvalue()
        self.assertIn(f"CARD|legacy|{bad.id}|content_ar|", text)
        self.assertIn("SUMMARY|legacy|bad_cards=1", text)
        self.assertIn("SUMMARY|other|bad_cards=0", text)
        self.run_cmd("--revert", "--course", "legacy")
        bad.refresh_from_db()
        self.assertEqual(bad.content_ar, before)

    def test_details_ar_scaffolding_card_moves_and_dry_run_counts_it(self):
        bad = Card.objects.get(course=self.course, card_id="c4")
        details = {"example": "الإنجليزية: hello", "nested": [{"k": "ok"}]}
        Card.objects.filter(pk=bad.pk).update(details_ar=details)
        out = StringIO()
        call_command("pilot_journey", "--slugs", "legacy", stdout=out)
        self.assertIn("legacy: old_save_would_reject=1 cards", out.getvalue())
        call_command("pilot_journey", "--slugs", "legacy", "--apply", stdout=StringIO())
        bad.refresh_from_db()
        self.assertEqual(bad.details_ar, details)
        self.assertIsNotNone(bad.lesson_id)
        rep = StringIO()
        call_command("report_card_scaffolding", "--slugs", "legacy", stdout=rep)
        self.assertIn(f"CARD|legacy|{bad.id}|details_ar.example|", rep.getvalue())
        self.assertIn("SUMMARY|legacy|bad_cards=1", rep.getvalue())

    def test_existing_lessons_are_used(self):
        module = CourseModule.objects.create(course=self.course, title="M", position=1)
        lesson = Lesson.objects.create(module=module, title="L", position=1)
        self.run_cmd("--apply", "--course", "legacy")
        self.assertEqual(Card.objects.filter(lesson=lesson).count(), 8)
        self.assertEqual(CourseModule.objects.filter(course=self.course).count(), 1)
