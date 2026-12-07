"""P17 pilot scenes: seed_pilot_scenes makes valid, parity-clean DRAFT scenes only."""

from io import StringIO

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import RequestFactory

from api.courses.admin import CardExperienceAdmin
from api.courses.management.commands.seed_pilot_scenes import build_scene
from api.courses.models import Card, CardExperience
from api.courses.tests_journey_models import JourneyModelsBase
from services import scene_parity, scene_spec


class SeedPilotScenesTests(JourneyModelsBase):
    def setUp(self):
        super().setUp()
        self.good = Card.objects.create(
            course=self.course, card_id="k1", card_type="knowledge", order=1,
            title="Closures", title_ar="الإغلاقات",
            content="A closure keeps its outer variables. It can read them later.",
            content_ar="الإغلاق يحتفظ بمتغيراته الخارجية. يمكنه قراءتها لاحقا.",
            details={"example": "A counter keeps count between calls.", "whyItMatters": "Hooks rely on closures."},
            details_ar={"example": "العداد يحتفظ بالرقم بين النداءات.", "whyItMatters": "الخطافات تعتمد على الإغلاقات."},
        )
        self.no_ar = Card.objects.create(
            course=self.course, card_id="k2", card_type="knowledge", order=2,
            title="T", content="One. Two. Three. Four.", details={},
        )
        self.quiz = Card.objects.create(
            course=self.course, card_id="q1", card_type="quiz", order=3, title="Q", content="Q?",
            title_ar="س", content_ar="س؟",
        )

    def run_cmd(self, *extra):
        out = StringIO()
        call_command("seed_pilot_scenes", "--slugs", self.course.slug, *extra, stdout=out)
        return out.getvalue()

    def test_dry_run_writes_nothing(self):
        out = self.run_cmd()
        self.assertEqual(CardExperience.objects.count(), 0)
        self.assertIn("MODE|dry-run", out)
        self.assertIn("SUMMARY|legacy|3|1|no_arabic:1,not_knowledge_card:1", out)

    def test_apply_creates_valid_parity_clean_drafts_and_is_idempotent(self):
        out = self.run_cmd("--apply")
        self.assertIn("SUMMARY|legacy|3|1|no_arabic:1,not_knowledge_card:1", out)
        row = CardExperience.objects.get()
        self.assertEqual((row.card_id, row.status), (self.good.id, "draft"))
        self.assertEqual(scene_spec.validate_scene_spec(row.spec), [])
        results = scene_parity.check_parity(row.spec)
        self.assertEqual([r for r in results if r["status"] == "fail"], [])
        self.assertEqual(len(row.spec["beats"]), 4)
        again = self.run_cmd("--apply")
        self.assertEqual(CardExperience.objects.count(), 1)
        self.assertIn("SUMMARY|legacy|3|0|already_has_experience:1,no_arabic:1,not_knowledge_card:1", again)

    def test_published_row_is_never_overwritten(self):
        CardExperience.objects.create(card=self.good, spec={"elements": [], "beats": []}, status="published")
        self.run_cmd("--apply")
        row = CardExperience.objects.get()
        self.assertEqual((row.status, row.spec), ("published", {"elements": [], "beats": []}))

    def test_same_card_gives_the_same_spec(self):
        self.assertEqual(build_scene(self.good), build_scene(self.good))

    def test_unknown_slug_is_reported(self):
        out = StringIO()
        call_command("seed_pilot_scenes", "--slugs", "nope", stdout=out)
        self.assertIn("SUMMARY|nope|0|0|course_not_found", out.getvalue())


class PublishActionTests(JourneyModelsBase):
    def setUp(self):
        super().setUp()
        card = Card.objects.create(course=self.course, card_id="k1", card_type="knowledge", title="t", content="c")
        spec = {"elements": [], "beats": [
            {"id": f"b{i}", "block": "explainer_canvas", "text": {"en": "Hello there", "ar": "مرحبا بكم"},
             "ops": [], "reveal": "auto"} for i in (1, 2, 3)]}
        self.exp = CardExperience.objects.create(card=card, spec=spec)
        self.ma = CardExperienceAdmin(CardExperience, admin.site)
        User = get_user_model()
        self.staff = User.objects.create_user(email="s@t.com", password="Str0ng-Test-Pass!42", is_staff=True)
        self.root = User.objects.create_superuser(email="r@t.com", password="Str0ng-Test-Pass!42")

    def run_action(self, user):
        request = RequestFactory().post("/")
        request.user = user
        request.session, request._messages = {}, type("M", (), {"add": lambda *a, **k: None})()
        self.ma.publish_selected(request, CardExperience.objects.all())
        self.exp.refresh_from_db()

    def test_staff_cannot_publish(self):
        self.run_action(self.staff)
        self.assertEqual(self.exp.status, "draft")

    def test_superuser_publishes(self):
        self.run_action(self.root)
        self.assertEqual(self.exp.status, "published")

    def test_invalid_spec_is_not_published(self):
        self.exp.spec = {"elements": [], "beats": []}
        self.exp.save()
        self.run_action(self.root)
        self.assertEqual(self.exp.status, "draft")
