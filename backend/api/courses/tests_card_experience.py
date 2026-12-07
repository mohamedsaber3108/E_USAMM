"""P17 T4: CardExperience model, validator in clean(), admin."""

from django.contrib import admin
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import RequestFactory

from api.courses.admin import CardExperienceAdmin
from api.courses.models import Card, CardExperience
from api.courses.tests_journey_service import JourneyServiceBase
from services.tests.test_scene_spec import make_spec, with_check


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
