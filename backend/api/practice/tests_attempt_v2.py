from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase

from api.practice.models import ItemInstance, ItemTemplate, PracticeAttemptV2
from api.practice.tests_helpers import create_published


class PracticeAttemptV2Tests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(email="a1@example.com", password="pw-not-real-123")
        self.other = User.objects.create_user(email="a2@example.com", password="pw-not-real-123")
        tpl = create_published(code="t", family="mcq_param", title="T", stem="s")
        self.inst = ItemInstance.objects.create(template=tpl, user=self.user)

    def make(self, user=None, key="k1", **kw):
        return PracticeAttemptV2.objects.create(user=user or self.user, instance=self.inst, idempotency_key=key, **kw)

    def test_defaults(self):
        a = self.make()
        self.assertEqual((a.score, a.hints_used, a.time_spent_ms, a.xp_awarded), (0, 0, 0, 0))
        self.assertFalse(a.correct)
        self.assertFalse(a.revealed_solution)
        self.assertIsNone(a.confidence)
        self.assertEqual(a.submission, {})
        self.assertEqual(a.results, {})

    def test_idempotency_key_unique_per_user(self):
        self.make(key="same")
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.make(key="same")
        self.make(user=self.other, key="same")
        self.assertEqual(PracticeAttemptV2.objects.filter(idempotency_key="same").count(), 2)

    def test_newest_first(self):
        first = self.make(key="a")
        second = self.make(key="b")
        self.assertEqual(list(PracticeAttemptV2.objects.all()), [second, first])
