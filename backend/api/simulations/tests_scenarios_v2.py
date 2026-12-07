"""P05 T1: scenario list seam and GET sim/v2/scenarios/."""
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.simulations.experience.scenarios import list_v2_scenarios
from api.simulations.views_v2 import SCENARIOS

URL = '/api/v1/simulations/sim/v2/scenarios/'


@override_settings(SIM_ENGINE_V2_ENABLED=True)
class ScenarioListTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = get_user_model().objects.create_user(email='sc@t.com', password='Str0ng-Test-Pass!42')
        self.c = APIClient()
        self.c.force_authenticate(self.user)

    def test_list_equals_allow_list_with_only_three_keys(self):
        r = self.c.get(URL)
        self.assertEqual(r.status_code, 200)
        rows = r.json()['scenarios']
        self.assertEqual({x['id'] for x in rows}, set(SCENARIOS))
        for row in rows:
            self.assertEqual(set(row), {'id', 'title', 'ticks'})
            self.assertIsInstance(row['ticks'], int)
            self.assertTrue(row['title'])
        self.assertEqual(rows, list_v2_scenarios())

    def test_title_falls_back_to_definition_title(self):
        row = list_v2_scenarios()[0]
        self.assertEqual(row['title'], 'Marketing budget (reference scenario)')
        self.assertEqual(row['ticks'], 30)

    def test_presentation_title_wins_when_present(self):
        with mock.patch.dict('api.simulations.experience.scenarios._PRESENTATION_TITLES',
                             {'marketing_budget_v2': 'Pitch title'}):
            self.assertEqual(list_v2_scenarios()[0]['title'], 'Pitch title')

    @override_settings(SIM_ENGINE_V2_ENABLED=False)
    def test_flag_off_is_404_even_for_anonymous(self):
        for client in (self.c, APIClient()):
            self.assertEqual(client.get(URL).status_code, 404)

    def test_anonymous_is_refused(self):
        self.assertIn(APIClient().get(URL).status_code, (401, 403))

    def test_query_and_path_input_changes_nothing(self):
        base = self.c.get(URL).json()
        for q in ('?scenario=../../etc/passwd', '?id=other', '?path=/etc/passwd', '?scenario=%00'):
            r = self.c.get(URL + q)
            self.assertEqual(r.status_code, 200, q)
            self.assertEqual(r.json(), base, q)

    def test_other_methods_and_paths_are_not_allowed(self):
        for method in ('post', 'put', 'patch', 'delete'):
            r = getattr(self.c, method)(URL, {'scenario': 'x'}, format='json')
            self.assertEqual(r.status_code, 405, method)
        self.assertEqual(self.c.get(URL + 'marketing_budget_v2/').status_code, 404)
        self.assertEqual(self.c.get(URL + '..%2F..%2Fetc/').status_code, 404)
