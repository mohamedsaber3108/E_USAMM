"""P27-09: ink stories. Flag OFF is 404 after auth, import validation, staff-only, publish, learner read."""

from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog
from api.courses.models import InkStory
from django.contrib.auth import get_user_model

User = get_user_model()

PW = "Str0ng-Test-Pass!42"
STORY = {"inkVersion": 21, "root": [["^Hello", "\n", "done", None], "done", None], "listDefs": {}}
LIST = "/api/v1/admin/ink-stories/"


class InkBase(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(email="root@t.com", password=PW)
        self.learner = User.objects.create_user(email="l@t.com", password=PW)
        self.api = APIClient()
        self.api.force_authenticate(self.admin)
        self.learner_api = APIClient()
        self.learner_api.force_authenticate(self.learner)


@override_settings(INK_STORY_ENABLED=False)
class InkFlagOff(InkBase):
    def test_off_is_404_for_staff_and_learner(self):
        story = InkStory.objects.create(title="s", compiled_json=STORY, status="published")
        self.assertEqual(self.api.get(LIST).status_code, 404)
        self.assertEqual(self.api.post(LIST, {"title": "t", "compiled_json": STORY}, format="json").status_code, 404)
        self.assertEqual(self.api.post(f"{LIST}{story.pk}/publish/").status_code, 404)
        self.assertEqual(self.learner_api.get(f"/api/v1/ink-stories/{story.pk}/").status_code, 404)
        self.assertEqual(InkStory.objects.count(), 1)

    def test_auth_comes_first(self):
        self.assertIn(APIClient().get(LIST).status_code, (401, 403))
        self.assertEqual(self.learner_api.get(LIST).status_code, 403)
        self.assertIn(APIClient().get("/api/v1/ink-stories/1/").status_code, (401, 403))


@override_settings(INK_STORY_ENABLED=True)
class InkFlagOn(InkBase):
    def test_import_publish_read(self):
        r = self.api.post(LIST, {"title": "Tale", "compiled_json": STORY}, format="json")
        self.assertEqual(r.status_code, 201)
        pk = r.data["id"]
        self.assertEqual(r.data["status"], "draft")
        self.assertEqual(self.learner_api.get(f"/api/v1/ink-stories/{pk}/").status_code, 404)  # a draft is hidden
        self.assertEqual(self.api.post(f"{LIST}{pk}/publish/").data["status"], "published")
        got = self.learner_api.get(f"/api/v1/ink-stories/{pk}/")
        self.assertEqual(got.status_code, 200)
        self.assertEqual(got.data["compiled_json"]["inkVersion"], 21)
        self.assertEqual(AdminAuditLog.objects.filter(model_name="InkStory", object_id=str(pk)).count(), 2)

    def test_text_json_is_accepted(self):
        r = self.api.post(LIST, {"title": "T", "compiled_json": '{"inkVersion": 21, "root": []}'}, format="json")
        self.assertEqual(r.status_code, 201)

    def test_non_staff_cannot_import_or_publish(self):
        self.assertEqual(self.learner_api.post(LIST, {"title": "t", "compiled_json": STORY}, format="json").status_code, 403)
        story = InkStory.objects.create(title="s", compiled_json=STORY)
        self.assertEqual(self.learner_api.post(f"{LIST}{story.pk}/publish/").status_code, 403)
        self.assertEqual(APIClient().post(LIST, {}, format="json").status_code in (401, 403), True)
        self.assertEqual(InkStory.objects.get(pk=story.pk).status, "draft")

    def test_bad_input_is_rejected(self):
        for body in (
            {"title": "t", "compiled_json": "{not json"},
            {"title": "t", "compiled_json": {"root": []}},
            {"title": "t", "compiled_json": {"inkVersion": "21"}},
            {"title": "t", "compiled_json": [1, 2]},
            {"title": "", "compiled_json": STORY},
            {"title": "t"},
        ):
            self.assertEqual(self.api.post(LIST, body, format="json").status_code, 400, body)
        self.assertEqual(InkStory.objects.count(), 0)

    def test_too_large_is_rejected(self):
        big = {"inkVersion": 21, "root": ["x" * 1_100_000]}
        self.assertEqual(self.api.post(LIST, {"title": "t", "compiled_json": big}, format="json").status_code, 413)
        self.assertEqual(InkStory.objects.count(), 0)
