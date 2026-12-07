"""P17 T4: CardExperience model, validator in clean(), admin."""

from django.contrib import admin
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import RequestFactory, override_settings
from rest_framework.test import APIClient

from api.courses.admin import CardExperienceAdmin
from api.courses.models import Card, CardExperience
from api.courses.tests_journey_service import JourneyServiceBase
from services.card_public import public_card
from services.tests.test_scene_spec import make_spec, with_check


@override_settings(JOURNEY_V2_ENABLED=True, EXPERIENCE_ENGINE_ENABLED=True)
class LearnerReadTests(JourneyServiceBase):
    """P17 T6: public_card adds `experience` only for a published scene with the flag on."""

    def setUp(self):
        super().setUp()
        self.client = APIClient()
        self.client.force_authenticate(self.learner)

    def read(self, card):
        return self.client.get(f"/api/v1/courses/{self.course.slug}/journey/card/{card.id}/")

    def test_no_row_gives_the_same_body_as_before(self):
        body = self.read(self.a1).json()
        self.assertNotIn("experience", body)
        self.assertEqual(body, public_card(self.a1))

    def test_draft_is_not_shown(self):
        CardExperience.objects.create(card=self.a1, spec=make_spec(), status="draft")
        self.assertNotIn("experience", self.read(self.a1).json())

    def test_flag_off_is_not_shown(self):
        CardExperience.objects.create(card=self.a1, spec=make_spec(), status="published")
        with override_settings(EXPERIENCE_ENGINE_ENABLED=False):
            self.assertNotIn("experience", self.read(self.a1).json())

    def test_published_scene_is_shown_without_server_blocks(self):
        CardExperience.objects.create(card=self.a1, spec=with_check(make_spec()), status="published", version=3)
        r = self.read(self.a1)
        self.assertEqual(r.status_code, 200)
        exp = r.json()["experience"]
        self.assertEqual(exp["version"], 3)
        self.assertEqual(len(exp["spec"]["beats"]), 3)
        self.assertEqual(exp["spec"]["beats"][1]["check"]["type"], "predict")
        text = r.content.decode()
        self.assertNotIn("check_key", text)
        self.assertNotIn('"server"', text)
        self.assertIn("no-store", r["Cache-Control"])

    def test_reserved_names_in_a_stored_spec_are_stripped(self):
        spec = make_spec()
        spec["beats"][0]["answer"] = "x"  # would be refused by the validator; the read must still strip it
        CardExperience.objects.create(card=self.a1, spec=spec, status="published")
        self.assertNotIn('"answer"', self.read(self.a1).content.decode())


class CardExperienceTests(JourneyServiceBase):
    def test_card_without_row_is_unchanged(self):
        self.assertFalse(CardExperience.objects.exists())
        self.assertIsNone(getattr(self.a1, "experience", None))
        self.a1.title = "changed"
        self.a1.save()
        self.assertFalse(CardExperience.objects.exists())

    def test_valid_draft_and_published_save(self):
        exp = CardExperience(card=self.a1, spec=with_check(make_spec()))
        exp.full_clean()
        exp.save()
        self.assertEqual((exp.status, exp.version), ("draft", 1))
        self.assertEqual(self.a1.experience.pk, exp.pk)
        exp.status = "published"
        exp.full_clean()
        exp.save()
        self.assertEqual(CardExperience.objects.get(pk=exp.pk).status, "published")

    def test_invalid_spec_is_refused_with_validator_errors(self):
        spec = make_spec(n_beats=2)
        exp = CardExperience(card=self.a1, spec=spec)
        with self.assertRaises(ValidationError) as cm:
            exp.full_clean()
        self.assertTrue(any("beats" in m for m in cm.exception.message_dict["spec"]))

    def test_empty_spec_is_refused(self):
        with self.assertRaises(ValidationError):
            CardExperience(card=self.a1).full_clean()

    def test_one_row_per_card(self):
        CardExperience.objects.create(card=self.a1, spec=make_spec())
        with self.assertRaises(IntegrityError), transaction.atomic():
            CardExperience.objects.create(card=self.a1, spec=make_spec())

    def test_deleting_the_card_deletes_the_row(self):
        CardExperience.objects.create(card=self.b1, spec=make_spec())
        Card.objects.filter(pk=self.b1.pk).delete()
        self.assertFalse(CardExperience.objects.exists())

    def test_admin_sets_updated_by_and_form_runs_validator(self):
        model_admin = CardExperienceAdmin(CardExperience, admin.site)
        request = RequestFactory().post("/")
        request.user = self.learner
        form_class = model_admin.get_form(request)
        bad = form_class(data={"card": self.a1.pk, "spec": "{}", "version": 1, "status": "draft"})
        self.assertFalse(bad.is_valid())
        self.assertIn("spec", bad.errors)
        exp = CardExperience(card=self.a1, spec=make_spec())
        model_admin.save_model(request, exp, None, False)
        self.assertEqual(CardExperience.objects.get(pk=exp.pk).updated_by_id, self.learner.pk)
