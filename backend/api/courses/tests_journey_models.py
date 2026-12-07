"""P01 tasks 2-5: additive model fields. Defaults must keep legacy behavior."""

from django.contrib.auth import get_user_model
from django.test import TestCase

from api.courses.models import (
    Card, Course, CourseCategory, CourseModule, Domain, LearningObjective, Lesson,
)

User = get_user_model()


class JourneyModelsBase(TestCase):
    def setUp(self):
        domain = Domain.objects.create(name="Tech", slug="tech", icon="x")
        cat = CourseCategory.objects.create(name="Prog", slug="prog", domain=domain)
        self.teacher = User.objects.create_user(email="t@t.com", password="Str0ng-Test-Pass!42")
        self.course = Course.objects.create(
            title="Legacy", slug="legacy", description="d", category=cat, difficulty="beginner",
            duration_hours=1, instructor=self.teacher, status="published",
        )


class LessonModuleFieldsTests(JourneyModelsBase):
    def test_defaults_and_objective_links(self):
        module = CourseModule.objects.create(course=self.course, title="M", position=1)
        lesson = Lesson.objects.create(module=module, title="L", position=1)
        self.assertIsNone(module.mastery_threshold)
        self.assertEqual((lesson.summary, lesson.summary_ar), ("", ""))
        obj = LearningObjective.objects.create(course=self.course, text="O")
        module.objectives.add(obj)
        lesson.objectives.add(obj)
        self.assertEqual(list(module.objectives.all()), [obj])
        self.assertEqual(list(lesson.objectives.all()), [obj])

    def test_admin_changelists_load(self):
        admin_user = User.objects.create_superuser(email="a@t.com", password="Str0ng-Test-Pass!42")
        self.client.force_login(admin_user)
        for name in ("card", "course"):
            r = self.client.get(f"/django-admin/courses/{name}/")
            self.assertEqual(r.status_code, 200, name)


class CardJourneyFieldsTests(JourneyModelsBase):
    def test_defaults_and_save_unchanged(self):
        card = Card.objects.create(course=self.course, card_id="k1", card_type="knowledge",
                                   title="C1", content="c", order=1)
        card.refresh_from_db()
        self.assertIsNone(card.lesson)
        self.assertIsNone(card.phase)
        self.assertEqual(card.variant, "")
        self.assertEqual(card.estimated_seconds, 60)
        card.title = "C1b"
        card.save()
        self.assertEqual(Card.objects.get(pk=card.pk).title, "C1b")

    def test_lesson_link_and_set_null(self):
        module = CourseModule.objects.create(course=self.course, title="M", position=1)
        lesson = Lesson.objects.create(module=module, title="L", position=1)
        card = Card.objects.create(course=self.course, card_id="k1", card_type="knowledge",
                                   title="C1", content="c", lesson=lesson, phase="hook")
        self.assertEqual(list(lesson.cards.all()), [card])
        lesson.delete()
        card.refresh_from_db()
        self.assertIsNone(card.lesson)


class LearningObjectiveTests(JourneyModelsBase):
    def test_create_defaults_and_order(self):
        b = LearningObjective.objects.create(course=self.course, text="B", order=2)
        a = LearningObjective.objects.create(course=self.course, text="A", order=1)
        self.assertEqual(a.bloom_level, "understand")
        self.assertIsNone(a.module)
        self.assertIsNone(a.lesson)
        self.assertEqual(list(self.course.objectives.all()), [a, b])


class CourseUnlockPolicyTests(JourneyModelsBase):
    def test_defaults(self):
        self.assertEqual(self.course.unlock_policy, "mastery")
        self.assertEqual(self.course.mastery_threshold, 0.8)

    def test_v1_course_keeps_learning_mode_rule(self):
        # unlock_policy is not read for v1: learning_mode and structure_version are untouched.
        self.assertEqual(self.course.learning_mode, "browse")
        self.assertEqual(self.course.structure_version, 1)
