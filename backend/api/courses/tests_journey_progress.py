"""P01 tasks 6-7: progress models. Defaults and constraints only."""

from django.db import IntegrityError, transaction

from api.courses.models import (
    Card, CardAttempt, CardProgress, CourseEnrollment, CourseModule, Lesson,
    LessonProgress, ModuleProgress,
)
from api.courses.tests_journey_models import JourneyModelsBase


class ProgressBase(JourneyModelsBase):
    def setUp(self):
        super().setUp()
        self.enrollment = CourseEnrollment.objects.create(user=self.teacher, course=self.course)
        self.card = Card.objects.create(course=self.course, card_id="k1", card_type="knowledge",
                                        title="C1", content="c", order=1)


class CardProgressFieldsTests(ProgressBase):
    def test_new_fields_default(self):
        cp = CardProgress.objects.create(enrollment=self.enrollment, card=self.card)
        cp.refresh_from_db()
        self.assertEqual((cp.attempts, cp.time_spent_sec), (0, 0))
        self.assertIsNone(cp.confidence)
        self.assertIsNone(cp.first_attempt_correct)
        self.assertIsNone(cp.last_attempt_at)
        self.assertFalse(cp.is_revealed)
        self.assertFalse(cp.is_completed)

    def test_card_progress_still_unique(self):
        CardProgress.objects.create(enrollment=self.enrollment, card=self.card)
        with self.assertRaises(IntegrityError), transaction.atomic():
            CardProgress.objects.create(enrollment=self.enrollment, card=self.card)


class LessonModuleProgressTests(ProgressBase):
    def setUp(self):
        super().setUp()
        self.module = CourseModule.objects.create(course=self.course, title="M", position=1)
        self.lesson = Lesson.objects.create(module=self.module, title="L", position=1)

    def test_defaults(self):
        lp = LessonProgress.objects.create(enrollment=self.enrollment, lesson=self.lesson)
        mp = ModuleProgress.objects.create(enrollment=self.enrollment, module=self.module)
        for row in (lp, mp):
            row.refresh_from_db()
            self.assertEqual((row.status, row.mastery), ("locked", 0.0))
            self.assertIsNone(row.started_at)
            self.assertIsNone(row.completed_at)
            self.assertIsNotNone(row.updated_at)

    def test_unique_per_enrollment(self):
        LessonProgress.objects.create(enrollment=self.enrollment, lesson=self.lesson)
        ModuleProgress.objects.create(enrollment=self.enrollment, module=self.module)
        with self.assertRaises(IntegrityError), transaction.atomic():
            LessonProgress.objects.create(enrollment=self.enrollment, lesson=self.lesson)
        with self.assertRaises(IntegrityError), transaction.atomic():
            ModuleProgress.objects.create(enrollment=self.enrollment, module=self.module)


class CardAttemptTests(ProgressBase):
    def test_defaults_and_many_per_card(self):
        a = CardAttempt.objects.create(enrollment=self.enrollment, card=self.card)
        CardAttempt.objects.create(enrollment=self.enrollment, card=self.card, answer={"x": 1})
        a.refresh_from_db()
        self.assertIsNone(a.answer)
        self.assertIsNone(a.is_correct)
        self.assertIsNone(a.score)
        self.assertEqual((a.time_spent_sec, a.hint_level_used), (0, 0))
        self.assertIsNotNone(a.created_at)
        self.assertEqual(CardAttempt.objects.filter(card=self.card).count(), 2)
