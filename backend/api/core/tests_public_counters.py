from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from api.core.views_public_counters import compute_counters


class PublicCountersTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_anonymous_gets_real_counts(self):
        r = APIClient().get("/api/v1/public/counters/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), compute_counters())
        self.assertEqual(set(r.json()), {"courses", "cards", "categories"})

    def test_cached(self):
        APIClient().get("/api/v1/public/counters/")
        with self.assertNumQueries(0):
            APIClient().get("/api/v1/public/counters/")
