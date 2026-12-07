"""P17 T5: CardBeatProgress model."""

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from api.courses.models import Card, CardBeatProgress, CourseEnrollment
from api.courses.tests_journey_service import JourneyServiceBase


class BeatProgressModelTests(JourneyServiceBase):
    def test_row_saves_with_defaults(self):
        row = CardBeatProgress.objects.create(enrollment=self.enrollment, card=self.a1, beat_index=0)
        self.assertEqual(row.interactions, {})
        self.assertIsNotNone(row.completed_at)
        self.assertEqual(self.a1.beat_progress.count(), 1)

    def test_unique_per_enrollment_card_and_beat(self):
        CardBeatProgress.objects.create(enrollment=self.enrollment, card=self.a1, beat_index=1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            CardBeatProgress.objects.create(enrollment=self.enrollment, card=self.a1, beat_index=1)
        CardBeatProgress.objects.create(enrollment=self.enrollment, card=self.a1, beat_index=2)
        CardBeatProgress.objects.create(enrollment=self.enrollment, card=self.a2, beat_index=1)

    def test_interactions_cap_is_4kb(self):
        ok = CardBeatProgress(enrollment=self.enrollment, card=self.a1, beat_index=0, interactions={"k": "x" * 4000})
        ok.full_clean()
        big = CardBeatProgress(enrollment=self.enrollment, card=self.a1, beat_index=0, interactions={"k": "x" * 4100})
        with self.assertRaises(ValidationError) as cm:
            big.full_clean()
        self.assertIn("interactions", cm.exception.message_dict)

    def test_deleting_the_card_or_enrollment_deletes_rows(self):
        CardBeatProgress.objects.create(enrollment=self.enrollment, card=self.a1, beat_index=0)
        CardBeatProgress.objects.create(enrollment=self.enrollment, card=self.b1, beat_index=0)
        Card.objects.filter(pk=self.a1.pk).delete()
        self.assertEqual(CardBeatProgress.objects.count(), 1)
        CourseEnrollment.objects.filter(pk=self.enrollment.pk).delete()
        self.assertEqual(CardBeatProgress.objects.count(), 0)
