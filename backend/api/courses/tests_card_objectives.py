"""P02 task 5: Card.objectives (same-course only) and Card.concept (nullable)."""

from django.contrib.admin.sites import site as admin_site
from django.core.exceptions import ValidationError
from django.db import transaction

from api.courses.admin import CardAdminForm
from api.courses.models import Card, Course, LearningObjective
from api.courses.tests_journey_models import JourneyModelsBase
from api.knowledge.models import Concept


class CardObjectivesTests(JourneyModelsBase):
    def setUp(self):
        super().setUp()
        self.other = Course.objects.create(
            title="Other", slug="other", description="d", category=self.course.category,
            difficulty="beginner", duration_hours=1, instructor=self.teacher,
            status="published",
        )
        self.card = Card.objects.create(
            course=self.course, card_id="k1", card_type="knowledge", title="T", content="C", details={"explanation": "x"}
        )
        self.obj = LearningObjective.objects.create(course=self.course, text="same")
        self.foreign = LearningObjective.objects.create(course=self.other, text="foreign")

    def test_existing_card_save_unchanged(self):
        self.assertEqual(self.card.objectives.count(), 0)
        self.assertIsNone(self.card.concept)
        self.card.title = "New"
        self.card.save()
        self.card.refresh_from_db()
        self.assertEqual(self.card.title, "New")
        self.card.full_clean()

    def test_same_course_objective_accepted(self):
        self.card.objectives.add(self.obj)
        self.card.full_clean()
        self.assertEqual(list(self.card.objectives.all()), [self.obj])

    def test_other_course_objective_rejected_forward(self):
        with self.assertRaises(ValidationError), transaction.atomic():
            self.card.objectives.add(self.foreign)
        self.assertEqual(self.card.objectives.count(), 0)

    def test_mixed_batch_rejected_nothing_linked(self):
        with self.assertRaises(ValidationError), transaction.atomic():
            self.card.objectives.add(self.obj, self.foreign)
        self.assertEqual(self.card.objectives.count(), 0)

    def test_other_course_objective_rejected_reverse(self):
        with self.assertRaises(ValidationError), transaction.atomic():
            self.foreign.linked_cards.add(self.card)
        self.obj.linked_cards.add(self.card)
        self.assertEqual(self.card.objectives.count(), 1)

    def test_model_clean_rejects_after_course_change(self):
        self.card.objectives.add(self.obj)
        self.card.course = self.other
        with self.assertRaises(ValidationError), transaction.atomic():
            self.card.clean()

    def test_clean_on_unsaved_card_is_ok(self):
        Card(course=self.course, card_id="k9", card_type="knowledge", title="T", content="C").clean()

    def test_admin_form_rejects_other_course_objective(self):
        data = {
            "course": self.course.pk, "card_id": "k2", "card_type": "knowledge",
            "title": "T", "content": "C", "details": "{\"explanation\": \"x\"}", "details_ar": "{}",
            "points": 10, "order": 0, "is_active": "on", "estimated_seconds": 60,
            "objectives": [self.foreign.pk],
        }
        form = CardAdminForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn("objectives", form.errors)
        data["objectives"] = [self.obj.pk]
        form = CardAdminForm(data=data)
        self.assertTrue(form.is_valid(), form.errors)

    def test_admin_lists_new_fields(self):
        fields = [f for _, o in admin_site._registry[Card].fieldsets for f in o["fields"]]
        self.assertIn("objectives", fields)
        self.assertIn("concept", fields)

    def test_concept_nullable_and_set_null_on_delete(self):
        concept = Concept.objects.create(name_en="Loops")
        self.card.concept = concept
        self.card.save()
        concept.delete()
        self.card.refresh_from_db()
        self.assertIsNone(self.card.concept)

    def test_deleting_objective_keeps_card(self):
        self.card.objectives.add(self.obj)
        self.obj.delete()
        self.assertTrue(Card.objects.filter(pk=self.card.pk).exists())
        self.assertEqual(self.card.objectives.count(), 0)
