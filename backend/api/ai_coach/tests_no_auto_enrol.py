"""Regression test for audit EDU-002: Masar must suggest courses, never auto-enrol.

Uses the test database so the assertions are on real row counts. The AI call is mocked
(no network).
"""

from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient, APIRequestFactory, force_authenticate

from api.ai_coach.views import CoachChatView
from api.courses.models import Course, CourseBundle, CourseCategory, CourseEnrollment

User = get_user_model()


class MasarDoesNotAutoEnrolTests(TestCase):
    def setUp(self):
        # Course post_save signals enqueue jobs; there is no Redis in tests.
        patcher = mock.patch("django_rq.get_queue")
        patcher.start()
        self.addCleanup(patcher.stop)

        self.instructor = User.objects.create_user(email="i@t.com", password="pw12345!", first_name="I", last_name="N")
        self.learner = User.objects.create_user(email="l@t.com", password="pw12345!")
        cat = CourseCategory.objects.create(name="Tech", slug="tech")
        self.paid = self._course("SQL for Beginners", "sql-for-beginners", cat, "one_time", "49.00")
        self.paid2 = self._course("Excel Essentials", "excel-essentials", cat, "one_time", "59.00")

    def _course(self, title, slug, cat, ptype, price):
        return Course.objects.create(
            title=title, slug=slug, description="d", category=cat, instructor=self.instructor,
            status="published", duration_hours=2, pricing_type=ptype, price=Decimal(price), currency="EGP",
        )

    def _chat(self, reply_text):
        ai = mock.Mock()
        ai.coach_respond_with_course_detection.return_value = {"response": reply_text}
        ctx = mock.Mock()
        ctx.get_coach_context.return_value = {}
        request = APIRequestFactory().post(
            "/api/v1/ai-coach/chat/", {"message": "I want to learn data"}, format="json"
        )
        force_authenticate(request, user=self.learner)
        with mock.patch("api.ai_coach.views.get_ai_service", return_value=ai), mock.patch(
            "api.ai_coach.views.get_ai_context_service", return_value=ctx
        ):
            return CoachChatView.as_view()(request)

    def test_one_paid_course_named_creates_no_enrolment_and_no_bundle(self):
        enrol_before, bundle_before = CourseEnrollment.objects.count(), CourseBundle.objects.count()
        response = self._chat("I suggest SQL for Beginners to start.")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(CourseEnrollment.objects.count(), enrol_before)
        self.assertEqual(CourseBundle.objects.count(), bundle_before)
        self.assertEqual(CourseEnrollment.objects.filter(user=self.learner).count(), 0)
        self.assertEqual([c["slug"] for c in response.data["suggested_courses"]], ["sql-for-beginners"])
        self.assertIn("SQL for Beginners", response.data["suggested_courses"][0]["reason"])

    def test_two_paid_courses_named_create_no_enrolment_and_no_bundle(self):
        enrol_before, bundle_before = CourseEnrollment.objects.count(), CourseBundle.objects.count()
        response = self._chat("Start with SQL for Beginners.\nThen take Excel Essentials.")
        self.assertEqual(CourseEnrollment.objects.count(), enrol_before)
        self.assertEqual(CourseBundle.objects.count(), bundle_before)
        self.assertEqual(
            sorted(c["slug"] for c in response.data["suggested_courses"]),
            ["excel-essentials", "sql-for-beginners"],
        )
        self.assertEqual(response.data["auto_enrolled"], [])
        self.assertFalse(response.data["bundle_created"])
        for c in response.data["suggested_courses"]:
            self.assertEqual(set(c), {"title", "slug", "reason"})

    def test_arabic_only_title_returns_card_with_arabic_title(self):
        cat = CourseCategory.objects.get(slug="tech")
        ar = self._course("Data Basics", "data-basics", cat, "one_time", "49.00")
        ar.title_ar = "أساسيات البيانات"
        ar.save()
        with self.assertLogs("api.ai_coach.views", level="INFO") as logs:
            response = self._chat("أنصحك بدورة أساسيات البيانات للبداية.")
        cards = response.data["suggested_courses"]
        self.assertEqual([c["slug"] for c in cards], ["data-basics"])
        self.assertEqual(cards[0]["title"], "أساسيات البيانات")
        joined = "\n".join(logs.output)
        self.assertIn("masar_suggestions_shown slugs=data-basics count=1", joined)
        self.assertNotIn("أنصحك", joined)

    def test_short_title_is_not_matched(self):
        cat = CourseCategory.objects.get(slug="tech")
        self._course("C", "c-lang", cat, "one_time", "10.00")
        self._course("Go", "go-lang", cat, "one_time", "10.00")
        response = self._chat("Practise a lot, then go and code in C.")
        self.assertEqual(response.data["suggested_courses"], [])

    def test_click_needs_login_and_logs_no_message_text(self):
        url = "/api/v1/ai-coach/suggestion-click/"
        client = APIClient()
        anon = client.post(url, {"slug": "sql-for-beginners"}, format="json")
        self.assertIn(anon.status_code, (401, 403))
        client.force_authenticate(user=self.learner)
        with self.assertLogs("api.ai_coach.views", level="INFO") as logs:
            ok = client.post(url, {"slug": "sql-for-beginners", "message": "secret words"}, format="json")
        self.assertEqual(ok.status_code, 204)
        joined = "\n".join(logs.output)
        self.assertIn("masar_suggestion_clicked slug=sql-for-beginners user_id=%s" % self.learner.id, joined)
        self.assertNotIn("secret words", joined)
        bad = client.post(url, {"slug": "nope"}, format="json")
        self.assertEqual(bad.status_code, 400)

    def test_click_unpublished_slug_is_400_and_not_logged(self):
        cat = CourseCategory.objects.get(slug="tech")
        draft = self._course("Draft Course", "draft-course", cat, "one_time", "10.00")
        Course.objects.filter(pk=draft.pk).update(status="draft")
        client = APIClient()
        client.force_authenticate(user=self.learner)
        with self.assertNoLogs("api.ai_coach.views", level="INFO"):
            resp = client.post("/api/v1/ai-coach/suggestion-click/", {"slug": "draft-course"}, format="json")
        self.assertEqual(resp.status_code, 400)

    def test_no_mention_no_suggestion(self):
        response = self._chat("Keep practising every day.")
        self.assertEqual(response.data["suggested_courses"], [])
        self.assertEqual(CourseEnrollment.objects.count(), 0)
        self.assertEqual(CourseBundle.objects.count(), 0)
