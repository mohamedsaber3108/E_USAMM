"""P05 T3: briefing read API."""
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.simulations.models_experience import ScenarioPresentation

SC = 'marketing_budget_v2'
URL = f'/api/v1/simulations/sim/v2/scenarios/{SC}/briefing/'
SESSIONS = '/api/v1/simulations/sim/v2/sessions/'


def make(locale, status='published', role='r'):
    return ScenarioPresentation.objects.create(
        scenario=SC, locale=locale, status=status, briefing={'role': role, 'context': 'c-' + locale},
        difficulty_labels={'easy': locale})


@override_settings(SIM_ENGINE_V2_ENABLED=True)
class BriefingTests(TestCase):
    def setUp(self):
        cache.clear()
        U = get_user_model()
        self.user = U.objects.create_user(email='br1@t.com', password='Str0ng-Test-Pass!42')
        self.other = U.objects.create_user(email='br2@t.com', password='Str0ng-Test-Pass!42')
        self.c = APIClient()
        self.c.force_authenticate(self.user)

    def test_language_by_query_and_header(self):
        make('en')
        make('ar')
        self.assertEqual(self.c.get(URL + '?lang=ar').data['briefing']['context'], 'c-ar')
        r = self.c.get(URL, HTTP_ACCEPT_LANGUAGE='ar-EG,ar;q=0.9,en;q=0.5')
        self.assertEqual(r.data['language'], 'ar')
        self.assertEqual(self.c.get(URL).data['language'], 'en')

    def test_falls_back_to_other_language(self):
        make('en')
        r = self.c.get(URL + '?lang=ar')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data['language'], 'en')
        self.assertEqual(r.data['requested_language'], 'ar')
        self.assertTrue(r.data['fallback'])

    def test_drafts_are_hidden(self):
        make('en', status='draft')
        self.assertEqual(self.c.get(URL).status_code, 404)
        make('ar')
        r = self.c.get(URL + '?lang=en')  # draft en is skipped, published ar is the fallback
        self.assertEqual(r.data['language'], 'ar')

    def test_unknown_scenario_404(self):
        make('en')
        r = self.c.get('/api/v1/simulations/sim/v2/scenarios/nope/briefing/')
        self.assertEqual(r.status_code, 404)

    def test_seed_only_for_started_own_session(self):
        make('en')
        self.assertNotIn('seed', self.c.get(URL).data)
        sid = self.c.post(SESSIONS, {'scenario': SC, 'seed': 77}, format='json').data['session_id']
        self.assertEqual(self.c.get(URL + f'?session={sid}').data['seed'], 77)
        oc = APIClient()
        oc.force_authenticate(self.other)
        self.assertEqual(oc.get(URL + f'?session={sid}').status_code, 404)
        self.assertEqual(self.c.get(URL + '?session=999999').status_code, 404)
        self.assertEqual(self.c.get(URL + '?session=abc').status_code, 400)

    def test_flag_off_404_and_login_required(self):
        make('en')
        with override_settings(SIM_ENGINE_V2_ENABLED=False):
            self.assertEqual(self.c.get(URL).status_code, 404)
            self.assertEqual(APIClient().get(URL).status_code, 404)
        self.assertIn(APIClient().get(URL).status_code, (401, 403))
