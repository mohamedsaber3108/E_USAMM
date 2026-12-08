"""P20-A6 (RQ-045): item visibility, answer-key boundary, AI item generator, staff item API.

No AI call is made: the model call is replaced by a fake that returns fixed JSON.
"""

import json
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog, PlatformSettings
from api.courses.models import (
    AssessmentQuestion, Card, Course, CourseAssessment, CourseCategory, CourseEnrollment,
    CourseModule, Domain, Lesson,
)
from api.practice.models import ItemInstance, ItemTemplate
from api.practice.tests_helpers import create_published
from services.assessment_item_generator import AIOff, generate_items

User = get_user_model()
ADMIN = "/api/v1/practice/admin/items/"
V2 = "/api/v1/practice/v2/"
GOOD = {
    "title": "Pick the code", "title_ar": "اختر الرمز",
    "stem": "Which code matches {a}?", "stem_ar": "أي رمز يطابق {a}؟",
    "params": [{"name": "a", "kind": "int", "min": 1, "max": 99}],
    "correct": "answer-{a}", "distractors": ["wrong-one", "wrong-two", "wrong-{a}"],
    "hints": ["Read it again"], "worked_solution": "It is answer-{a}.", "worked_solution_ar": "هو answer-{a}.",
}
BAD = dict(GOOD, title="Fixed", stem="No slot here", stem_ar="لا يوجد متغير", params=[{"name": "a", "kind": "int", "min": 1, "max": 1}])
KEY_WORDS = ("is_correct", "answer_spec", "answer_key", "distractors", "SECRET-KEY-TEXT", "validation_report")


def fake_ask(items):
    return lambda prompt: json.dumps({"items": items})


class Base(TestCase):
    def setUp(self):
        cache.clear()
        domain = Domain.objects.create(name="Tech", slug="tech", icon="x")
        cat = CourseCategory.objects.create(name="Prog", slug="prog", domain=domain)
        self.teacher = User.objects.create_user(email="t@t.com", password="pw-not-real-123")
        self.course = Course.objects.create(
            title="Intro", slug="intro", description="d", category=cat, difficulty="beginner",
            duration_hours=1, instructor=self.teacher, status="published",
        )
        self.module = CourseModule.objects.create(course=self.course, title="M", position=1)
        self.lesson = Lesson.objects.create(module=self.module, title="L", position=1)
        self.staff = User.objects.create_user(email="s@example.com", password="pw-not-real-123", is_staff=True)
        self.learner = User.objects.create_user(email="l@example.com", password="pw-not-real-123")

    def client_for(self, user=None):
        c = APIClient()
        if user is not None:
            c.force_authenticate(user)
        return c


class VisibilityDefaults(Base):
    def test_existing_style_rows_default_to_learner(self):
        a = CourseAssessment.objects.create(course=self.course)
        q = AssessmentQuestion.objects.create(assessment=a, question_text="Q", options=[])
        t = ItemTemplate.objects.create(code="t1", family="mcq_param", title="T", stem="s")
        self.assertEqual((q.visibility, t.visibility, t.ai_generated), ("learner", "learner", False))


class LearnerAssessmentLeak(Base):
    def setUp(self):
        super().setUp()
        CourseEnrollment.objects.create(user=self.learner, course=self.course, progress_percentage=100)
        self.assessment = CourseAssessment.objects.create(course=self.course, question_count=5, shuffle_questions=False)
        opts = [{"text": "yes", "is_correct": True}, {"text": "no", "is_correct": False}]
        self.shown = AssessmentQuestion.objects.create(assessment=self.assessment, question_text="Shown?", options=opts, order=1)
        self.hidden = {}
        for i, vis in enumerate(("instructor_only", "internal"), start=2):
            self.hidden[vis] = AssessmentQuestion.objects.create(
                assessment=self.assessment, question_text="SECRET-KEY-TEXT %s" % vis, options=opts,
                explanation="SECRET-KEY-TEXT why", visibility=vis, order=i,
            )
        self.base = "/api/v1/courses/%s/assessment/" % self.course.slug
        self.c = self.client_for(self.learner)

    def test_detail_lists_only_learner_questions_and_no_marks(self):
        r = self.c.get(self.base)
        self.assertEqual(r.status_code, 200, r.content)
        body = r.content.decode()
        self.assertEqual([q["id"] for q in r.json()["questions"]], [self.shown.pk])
        self.assertEqual(r.json()["total_questions_available"], 1)
        for word in KEY_WORDS:
            self.assertNotIn(word, body)

    def test_start_never_presents_hidden_questions(self):
        r = self.c.post(self.base + "start/")
        self.assertIn(r.status_code, (200, 201), r.content)
        body = r.content.decode()
        for word in KEY_WORDS:
            self.assertNotIn(word, body)
        from api.courses.models import AssessmentAttempt
        attempt = AssessmentAttempt.objects.get(user=self.learner)
        self.assertEqual(attempt.questions_presented, [self.shown.pk])


@override_settings(PRACTICE_V2_ENABLED=True)
class LearnerPracticeLeak(Base):
    def make(self, code, vis):
        return create_published(
            code=code, family="mcq_param", title=code, stem="Pick {a}", stem_ar="اختر {a}",
            param_schema=[{"name": "a", "kind": "int", "min": 2, "max": 9}],
            answer_spec={"correct": "answer-{a}", "distractors": ["bad-1", "bad-2"]}, visibility=vis,
        )

    def test_hidden_templates_are_not_listed_drawn_or_served(self):
        shown = self.make("shown-one", "learner")
        hidden = [self.make("hid-instr", "instructor_only"), self.make("hid-int", "internal")]
        c = self.client_for(self.learner)
        r = c.get(V2 + "templates/")
        self.assertEqual([t["code"] for t in r.json()], ["shown-one"])
        for t in hidden:
            self.assertEqual(c.post(V2 + "next/", {"template": t.code}, format="json").status_code, 404)
        self.assertEqual(c.post(V2 + "next/", {"template": shown.code}, format="json").status_code, 201)
        daily = c.get(V2 + "daily/").json()
        self.assertEqual([i["code"] for i in daily["items"]], ["shown-one"])
        for word in ("answer_spec", "answer_key", "distractors", "validation_report"):
            self.assertNotIn(word, json.dumps(daily))

    def test_instance_made_before_hiding_is_served_no_more(self):
        t = self.make("later-hidden", "learner")
        c = self.client_for(self.learner)
        inst_id = c.post(V2 + "next/", {"template": t.code}, format="json").json()["id"]
        self.assertEqual(c.get(V2 + "instances/%d/" % inst_id).status_code, 200)
        ItemTemplate.objects.filter(pk=t.pk).update(visibility="internal")
        self.assertEqual(c.get(V2 + "instances/%d/" % inst_id).status_code, 404)
        self.assertTrue(ItemInstance.objects.filter(pk=inst_id).exists())


class Generator(Base):
    def test_valid_items_are_saved_as_hidden_drafts_and_bad_ones_dropped(self):
        out = generate_items(self.course, lesson=self.lesson, count=5, ask=fake_ask([GOOD, BAD]))
        self.assertEqual(len(out["created"]), 1)
        self.assertEqual(len(out["rejected"]), 1)
        t = out["created"][0]
        self.assertEqual((t.status, t.visibility, t.ai_generated), ("draft", "internal", True))
        self.assertEqual((t.course_id, t.lesson_id), (self.course.pk, self.lesson.pk))
        self.assertTrue(t.validation_report["passed"])
        self.assertEqual(ItemTemplate.objects.count(), 1)

    def test_same_item_twice_is_skipped(self):
        generate_items(self.course, ask=fake_ask([GOOD]))
        out = generate_items(self.course, ask=fake_ask([GOOD]))
        self.assertEqual((len(out["created"]), out["skipped"]), (0, 1))

    def test_never_learner_visible_even_when_asked(self):
        out = generate_items(self.course, visibility="learner", ask=fake_ask([GOOD]))
        self.assertEqual(out["created"][0].visibility, "internal")

    def test_garbage_model_output_saves_nothing(self):
        for text in ("not json", "{}", '{"items": "x"}', "[1, 2]"):
            out = generate_items(self.course, ask=lambda p, t=text: t)
            self.assertEqual(out["created"], [])
        self.assertEqual(ItemTemplate.objects.count(), 0)

    def test_kill_switch_stops_the_call(self):
        PlatformSettings.objects.update_or_create(pk=1, defaults={"ai_enabled": False})
        ask = mock.Mock()
        with self.assertRaises(AIOff):
            generate_items(self.course, ask=ask)
        ask.assert_not_called()

    def test_task_switch_stops_the_call(self):
        PlatformSettings.objects.update_or_create(pk=1, defaults={"ai_disabled_tasks": ["assessment_generation"]})
        with self.assertRaises(AIOff):
            generate_items(self.course, ask=mock.Mock())


@override_settings(ASSESS_V2_ENABLED=True)
class StaffApi(Base):
    def setUp(self):
        super().setUp()
        self.c = self.client_for(self.staff)

    def fake_model(self, items):
        return mock.patch("services.assessment_item_generator._default_ask", side_effect=fake_ask(items))

    def test_generate_list_and_audit(self):
        with self.fake_model([GOOD]):
            r = self.c.post(ADMIN + "generate/", {"course": self.course.pk, "lesson": self.lesson.pk}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(len(r.json()["created"]), 1)
        self.assertEqual(AdminAuditLog.objects.filter(model_name="ItemTemplate", action="create").count(), 1)
        rows = self.c.get(ADMIN, {"course": self.course.pk, "lesson": self.lesson.pk, "visibility": "internal"}).json()
        self.assertEqual(rows["count"], 1)
        self.assertEqual(self.c.get(ADMIN, {"visibility": "learner"}).json()["count"], 0)
        for word in ("answer_spec", "distractors", "answer-"):
            self.assertNotIn(word, json.dumps(rows))

    def test_list_includes_assessment_questions_by_lesson(self):
        a = CourseAssessment.objects.create(course=self.course)
        card = Card.objects.create(course=self.course, card_id="k1", card_type="knowledge", title="C", content="c",
                                   lesson=self.lesson, phase="hook")
        AssessmentQuestion.objects.create(assessment=a, question_text="Q1", options=[], source_card=card, visibility="internal")
        AssessmentQuestion.objects.create(assessment=a, question_text="Q2", options=[])
        r = self.c.get(ADMIN, {"kind": "assessment", "lesson": self.lesson.pk}).json()
        self.assertEqual([x["title"] for x in r["results"]], ["Q1"])
        self.assertEqual(self.c.get(ADMIN, {"kind": "assessment", "course": self.course.pk}).json()["count"], 2)

    def test_generate_with_kill_switch_is_503_and_saves_nothing(self):
        PlatformSettings.objects.update_or_create(pk=1, defaults={"ai_enabled": False})
        with self.fake_model([GOOD]) as ask:
            r = self.c.post(ADMIN + "generate/", {"course": self.course.pk}, format="json")
        self.assertEqual(r.status_code, 503)
        self.assertEqual(r.json()["code"], "ai_off")
        ask.assert_not_called()
        self.assertEqual(ItemTemplate.objects.count(), 0)

    def test_generate_validates_input(self):
        for body in ({}, {"course": "1"}, {"course": self.course.pk, "count": 99}, {"course": self.course.pk, "visibility": "learner"},
                     {"course": self.course.pk, "lesson": "x"}):
            self.assertEqual(self.c.post(ADMIN + "generate/", body, format="json").status_code, 400, body)
        self.assertEqual(self.c.post(ADMIN + "generate/", {"course": 999999}, format="json").status_code, 404)
        other = Lesson.objects.create(
            module=CourseModule.objects.create(
                course=Course.objects.create(title="O", slug="o", description="d", category=self.course.category,
                                             difficulty="beginner", duration_hours=1, instructor=self.teacher),
                title="M2", position=1),
            title="L2", position=1)
        self.assertEqual(self.c.post(ADMIN + "generate/", {"course": self.course.pk, "lesson": other.pk}, format="json").status_code, 404)

    def test_visibility_patch_is_audited(self):
        t = ItemTemplate.objects.create(code="t1", family="mcq_param", title="T", stem="s")
        r = self.c.patch(ADMIN + "practice/%d/visibility/" % t.pk, {"visibility": "internal"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        t.refresh_from_db()
        self.assertEqual(t.visibility, "internal")
        self.assertEqual(AdminAuditLog.objects.filter(model_name="ItemTemplate", action="update").count(), 1)
        self.assertEqual(self.c.patch(ADMIN + "practice/%d/visibility/" % t.pk, {"visibility": "nope"}, format="json").status_code, 400)
        self.assertEqual(self.c.patch(ADMIN + "other/%d/visibility/" % t.pk, {"visibility": "internal"}, format="json").status_code, 404)
        a = CourseAssessment.objects.create(course=self.course)
        q = AssessmentQuestion.objects.create(assessment=a, question_text="Q", options=[])
        self.assertEqual(self.c.patch(ADMIN + "assessment/%d/visibility/" % q.pk, {"visibility": "instructor_only"}, format="json").status_code, 200)
        q.refresh_from_db()
        self.assertEqual(q.visibility, "instructor_only")


class RouteMatrix(Base):
    """anonymous and learner are refused, staff gets 404 with the flag off and works with it on."""

    def routes(self):
        t, _ = ItemTemplate.objects.get_or_create(code="t1", defaults={"family": "mcq_param", "title": "T", "stem": "s"})
        return [
            ("get", ADMIN), ("post", ADMIN + "generate/"),
            ("patch", ADMIN + "practice/%d/visibility/" % t.pk),
        ]

    def test_strangers_are_refused_in_both_flag_states(self):
        for flag in (False, True):
            with override_settings(ASSESS_V2_ENABLED=flag):
                for method, url in self.routes():
                    for who in (self.client_for(), self.client_for(self.learner)):
                        self.assertIn(getattr(who, method)(url, {}, format="json").status_code, (401, 403), (flag, method, url))

    def test_staff_gets_404_while_flag_off(self):
        with override_settings(ASSESS_V2_ENABLED=False):
            for method, url in self.routes():
                self.assertEqual(getattr(self.client_for(self.staff), method)(url, {}, format="json").status_code, 404, url)
        self.assertEqual(ItemTemplate.objects.exclude(code="t1").count(), 0)

    def test_flag_is_off_by_default(self):
        from django.conf import settings
        self.assertFalse(settings.ASSESS_V2_ENABLED)
