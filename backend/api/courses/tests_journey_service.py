"""P01 task 8: journey_service. Unlock matrix, resume, idempotent recompute."""

from django.contrib.auth import get_user_model

from api.courses.models import (
    Card, CardProgress, CourseEnrollment, CourseModule, Lesson, LessonProgress, ModuleProgress,
)
from api.courses.tests_journey_models import JourneyModelsBase
from services import journey_service as js

User = get_user_model()


class JourneyServiceBase(JourneyModelsBase):
    """Course v2, one module, two lessons of two cards each (card 2 of lesson 1 is a quiz)."""

    policy = "sequential"

    def setUp(self):
        super().setUp()
        self.course.structure_version = 2
        self.course.unlock_policy = self.policy
        self.course.mastery_threshold = 0.8
        self.course.save()
        self.learner = User.objects.create_user(email="l@t.com", password="Str0ng-Test-Pass!42")
        self.enrollment = CourseEnrollment.objects.create(user=self.learner, course=self.course)
        self.module = CourseModule.objects.create(course=self.course, title="M", position=1)
        self.l1 = Lesson.objects.create(module=self.module, title="L1", position=1)
        self.l2 = Lesson.objects.create(module=self.module, title="L2", position=2)
        self.a1 = self.card("a1", self.l1, 1)
        self.a2 = self.card("a2", self.l1, 2, quiz=True)
        self.b1 = self.card("b1", self.l2, 3)
        self.b2 = self.card("b2", self.l2, 4)

    def card(self, cid, lesson, order, quiz=False):
        return Card.objects.create(
            course=self.course, card_id=cid, lesson=lesson, order=order, title=cid, content="c",
            card_type="quiz" if quiz else "knowledge", details={"correctAnswer": 1} if quiz else {},
        )

    def done(self, card, correct=None):
        CardProgress.objects.update_or_create(
            enrollment=self.enrollment, card=card,
            defaults={"is_revealed": True, "is_completed": True, "is_correct": correct, "attempts": 1},
        )

    def finish_lesson1(self, quiz_correct=True):
        self.done(self.a1)
        self.done(self.a2, correct=quiz_correct)


class UnlockMatrixTests(JourneyServiceBase):
    def test_sequential_locks_lesson2_until_lesson1_complete(self):
        self.assertEqual(js.can_access(self.learner, self.b1), (False, "previous_lesson_incomplete"))
        self.assertEqual(js.can_access(self.learner, self.a1), (True, None))
        self.finish_lesson1(quiz_correct=False)  # completed but wrong: sequential still opens
        self.assertEqual(js.can_access(self.learner, self.b1), (True, None))

    def test_mastery_needs_mastered_lesson1(self):
        self.course.unlock_policy = "mastery"
        self.course.save()
        self.finish_lesson1(quiz_correct=False)  # mastery 0.5 < 0.8
        self.assertEqual(js.can_access(self.learner, self.b1), (False, "previous_lesson_not_mastered"))
        self.done(self.a2, correct=True)  # retry fixes the answer
        self.assertEqual(js.can_access(self.learner, self.b1), (True, None))

    def test_free_policy_never_locks(self):
        self.course.unlock_policy = "free"
        self.course.save()
        self.assertEqual(js.can_access(self.learner, self.b2), (True, None))

    def test_module_threshold_overrides_course(self):
        self.course.unlock_policy = "mastery"
        self.course.save()
        self.module.mastery_threshold = 0.5
        self.module.save()
        self.finish_lesson1(quiz_correct=False)  # 0.5 >= 0.5
        self.assertEqual(js.can_access(self.learner, self.b1), (True, None))

    def test_staff_not_locked(self):
        staff = User.objects.create_user(email="s@t.com", password="Str0ng-Test-Pass!42", is_staff=True)
        self.assertEqual(js.can_access(staff, self.b1), (True, None))

    def test_lesson_less_card_is_never_locked(self):
        orphan = self.card("orphan", None, 9)
        self.assertEqual(js.can_access(self.learner, orphan), (True, None))

    def test_v1_course_never_gated_here(self):
        self.course.structure_version = 1
        self.course.save()
        self.b1.refresh_from_db()
        self.assertEqual(js.can_access(self.learner, self.b1), (True, None))

    def test_empty_lesson_does_not_open_the_gate(self):
        empty = Lesson.objects.create(module=self.module, title="E", position=3)
        c = self.card("c1", empty, 5)
        c.lesson = None
        c.save()
        self.assertFalse(js.can_access(self.learner, self.b1)[0])


class ResumeTests(JourneyServiceBase):
    def test_next_card_walks_forward(self):
        self.assertEqual(js.next_card(self.course, self.learner), self.a1)
        self.done(self.a1)
        self.assertEqual(js.next_card(self.course, self.learner), self.a2)
        self.done(self.a2, correct=True)
        self.assertEqual(js.next_card(self.course, self.learner), self.b1)

    def test_next_card_none_when_everything_done(self):
        for c in (self.a1, self.b1, self.b2):
            self.done(c)
        self.done(self.a2, correct=True)
        self.assertIsNone(js.next_card(self.course, self.learner))

    def test_next_card_stays_in_unlocked_lesson_under_mastery(self):
        self.course.unlock_policy = "mastery"
        self.course.save()
        self.finish_lesson1(quiz_correct=False)
        # Lesson 2 is locked, so the learner has no open card: resume returns None, not b1.
        self.assertIsNone(js.next_card(self.course, self.learner))

    def test_outline_shape_and_statuses(self):
        self.done(self.a1)
        data = js.outline(self.course, self.learner)
        lessons = data["modules"][0]["lessons"]
        self.assertEqual([x["status"] for x in lessons], ["in_progress", "locked"])
        self.assertEqual(lessons[1]["locked_reason"], "previous_lesson_incomplete")
        self.assertEqual(data["next_card_id"], self.a2.id)
        self.assertEqual(data["modules"][0]["status"], "in_progress")


class RecomputeTests(JourneyServiceBase):
    def test_writes_rows_and_is_idempotent(self):
        self.finish_lesson1()
        js.recompute(self.learner, self.l1)
        lp = LessonProgress.objects.get(enrollment=self.enrollment, lesson=self.l1)
        self.assertEqual((lp.status, lp.mastery), ("mastered", 1.0))
        self.assertIsNotNone(lp.completed_at)
        self.assertEqual(LessonProgress.objects.get(lesson=self.l2).status, "available")
        mp = ModuleProgress.objects.get(enrollment=self.enrollment, module=self.module)
        self.assertEqual(mp.status, "in_progress")
        before = list(LessonProgress.objects.values_list("id", "status", "mastery", "updated_at", "completed_at"))
        mbefore = list(ModuleProgress.objects.values_list("id", "status", "mastery", "updated_at"))
        js.recompute(self.learner, self.l1)
        js.recompute(self.learner, self.l2)
        self.assertEqual(before, list(LessonProgress.objects.values_list("id", "status", "mastery", "updated_at", "completed_at")))
        self.assertEqual(mbefore, list(ModuleProgress.objects.values_list("id", "status", "mastery", "updated_at")))
        self.assertEqual((LessonProgress.objects.count(), ModuleProgress.objects.count()), (2, 1))

    def test_status_follows_new_answers(self):
        self.finish_lesson1(quiz_correct=False)
        js.recompute(self.learner, self.l1)
        self.assertEqual(LessonProgress.objects.get(lesson=self.l1).status, "completed")
        self.done(self.a2, correct=True)
        js.recompute(self.learner, self.l1)
        self.assertEqual(LessonProgress.objects.get(lesson=self.l1).status, "mastered")

    def test_not_enrolled_writes_nothing(self):
        other = User.objects.create_user(email="o@t.com", password="Str0ng-Test-Pass!42")
        self.assertIsNone(js.recompute(other, self.l1))
        self.assertEqual(LessonProgress.objects.count(), 0)
