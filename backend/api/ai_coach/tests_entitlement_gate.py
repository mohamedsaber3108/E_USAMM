"""P13B-S2-T02: Masar chat, tutor help and tutor message ask the entitlement seam.
Flag off changes nothing; flag on gives 402 when not granted, or counts one unit."""

from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from api.admin_ai.models import FeatureFlag
from api.ai_coach.models import TutorSession
from api.billing.models import EntitlementOverride, FeatureDefinition, UsageCounter
from api.courses.models import Course, CourseCategory, Domain

User = get_user_model()
PASSWORD = "Str0ng-Test-Pass!42"
KEY = "ai.masar.messages_per_day"


class CoachEntitlementTests(TestCase):
    def setUp(self):
        domain = Domain.objects.create(name="Tech", slug="tech", icon="x")
        cat = CourseCategory.objects.create(name="Prog", slug="prog", domain=domain)
        teacher = User.objects.create_user(email="t@t.com", password=PASSWORD)
        self.course = Course.objects.create(
            title="C", slug="c", description="d", category=cat, difficulty="beginner",
            duration_hours=1, instructor=teacher, status="published",
        )
        self.learner = User.objects.create_user(email="l@t.com", password=PASSWORD)
        self.feature = FeatureDefinition.objects.create(
            key=KEY, name="Msgs", value_type="int", period="day", default_value=0
        )
        self.client = APIClient()
        self.client.force_authenticate(self.learner)

    def _flag_on(self):
        FeatureFlag.objects.update_or_create(key="entitlements.enforce", defaults={"enabled": True})

    def _chat(self, answer="a real answer"):
        svc = mock.Mock()
        svc.coach_respond_with_course_detection.return_value = {"response": answer}
        ctx = mock.Mock()
        ctx.get_coach_context.return_value = {}
        with mock.patch("api.ai_coach.views.get_ai_service", return_value=svc), mock.patch(
            "api.ai_coach.views.get_ai_context_service", return_value=ctx
        ):
            return self.client.post("/api/v1/ai-coach/chat/", {"message": "hi"}, format="json")

    def _help(self):
        svc = mock.Mock()
        svc.tutor_respond.return_value = "help text"
        with mock.patch("api.ai_coach.views.get_ai_service", return_value=svc):
            return self.client.post("/api/v1/ai-coach/help/", {"question": "why"}, format="json")

    def _tutor_message(self):
        session = TutorSession.objects.create(user=self.learner, course=self.course)
        svc = mock.Mock()
        svc.tutor_respond.return_value = "tutor text"
        with mock.patch("api.ai_coach.views.get_ai_service", return_value=svc):
            return self.client.post(f"/api/v1/ai-coach/tutor/{session.pk}/message/", {"message": "hi"}, format="json")

    def test_flag_off_no_grant_still_200_and_nothing_counted(self):
        self.assertEqual(self._chat().status_code, 200)
        self.assertEqual(self._help().status_code, 200)
        self.assertEqual(self._tutor_message().status_code, 200)
        self.assertEqual(UsageCounter.objects.count(), 0)

    def test_flag_on_no_grant_gives_402_on_all_three(self):
        self._flag_on()
        for call in (self._chat, self._help, self._tutor_message):
            response = call()
            self.assertEqual(response.status_code, 402, call.__name__)
            self.assertEqual(response.json()["code"], "feature_locked")
            self.assertEqual(response.json()["feature"], KEY)

    def test_flag_on_with_grant_counts_each_call(self):
        EntitlementOverride.objects.create(user=self.learner, feature=self.feature, value=5)
        self._flag_on()
        for call in (self._chat, self._help, self._tutor_message):
            self.assertEqual(call().status_code, 200)
        self.assertEqual(UsageCounter.objects.get().used, 3)

    def test_flag_on_limit_used_up_gives_402_exceeded(self):
        EntitlementOverride.objects.create(user=self.learner, feature=self.feature, value=1)
        self._flag_on()
        self.assertEqual(self._help().status_code, 200)
        response = self._chat()
        self.assertEqual(response.status_code, 402)
        self.assertEqual(response.json()["code"], "entitlement_exceeded")

    def test_flag_on_chat_without_answer_gives_unit_back(self):
        EntitlementOverride.objects.create(user=self.learner, feature=self.feature, value=1)
        self._flag_on()
        self.assertEqual(self._chat(answer="").status_code, 503)
        self.assertEqual(UsageCounter.objects.get().used, 0)
        self.assertEqual(self._chat().status_code, 200)
