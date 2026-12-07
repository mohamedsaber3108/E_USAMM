"""P13B: workspace chat asks the entitlement seam. Flag off changes nothing; flag on denies with 402 or allows."""

from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from api.admin_ai.models import FeatureFlag
from api.billing.models import EntitlementOverride, FeatureDefinition, Package, PackageFeature, UsageCounter
from api.courses.models import Card, Course, CourseCategory, Domain

User = get_user_model()
PASSWORD = "Str0ng-Test-Pass!42"
KEY = "ai.masar.messages_per_day"


class WorkspaceChatEntitlementTests(TestCase):
    def setUp(self):
        domain = Domain.objects.create(name="Tech", slug="tech", icon="x")
        cat = CourseCategory.objects.create(name="Prog", slug="prog", domain=domain)
        teacher = User.objects.create_user(email="t@t.com", password=PASSWORD)
        course = Course.objects.create(
            title="C", slug="c", description="d", category=cat, difficulty="beginner",
            duration_hours=1, instructor=teacher, status="published",
        )
        self.card = Card.objects.create(
            course=course, card_id="k1", card_type="knowledge", title="Card", content="content", order=1
        )
        self.learner = User.objects.create_user(email="l@t.com", password=PASSWORD)
        self.feature = FeatureDefinition.objects.create(
            key=KEY, name="Msgs", value_type="int", period="day", default_value=0
        )
        self.client = APIClient()
        self.client.force_authenticate(self.learner)

    def _post(self):
        svc = mock.Mock()
        svc._call_api.return_value = "a real answer"
        with mock.patch("api.ai_workspace.views.get_ai_service", return_value=svc):
            return self.client.post(f"/api/v1/workspace/{self.card.id}/chat/", {"message": "hi"}, format="json")

    def _flag_on(self):
        FeatureFlag.objects.update_or_create(key="entitlements.enforce", defaults={"enabled": True})

    def test_flag_off_no_grant_still_200_and_nothing_counted(self):
        self.assertEqual(self._post().status_code, 200)
        self.assertEqual(UsageCounter.objects.count(), 0)

    def test_flag_on_no_grant_gives_402_with_upsell_and_no_prices(self):
        pkg = Package.objects.create(code="plus", version=1, name="Plus", status="draft")
        PackageFeature.objects.create(package=pkg, feature=self.feature, value=100)
        Package.objects.filter(pk=pkg.pk).update(status="active")
        self._flag_on()
        response = self._post()
        self.assertEqual(response.status_code, 402)
        body = response.json()
        self.assertEqual(body["code"], "feature_locked")
        self.assertEqual(body["feature"], KEY)
        self.assertEqual(
            body["upsell"], [{"package": "plus", "name": "Plus", "version": 1, "value": 100}]
        )

    def test_flag_on_with_grant_gives_200_and_counts_one(self):
        EntitlementOverride.objects.create(user=self.learner, feature=self.feature, value=2)
        self._flag_on()
        self.assertEqual(self._post().status_code, 200)
        self.assertEqual(UsageCounter.objects.get().used, 1)

    def test_flag_on_limit_used_up_gives_402_exceeded(self):
        EntitlementOverride.objects.create(user=self.learner, feature=self.feature, value=1)
        self._flag_on()
        self.assertEqual(self._post().status_code, 200)
        response = self._post()
        self.assertEqual(response.status_code, 402)
        self.assertEqual(response.json()["code"], "entitlement_exceeded")
