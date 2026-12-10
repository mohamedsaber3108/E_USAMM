"""P05 T15: staff page API to see and override the Daily Challenge pick."""
import datetime

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog
from api.simulations.experience import daily, ranking
from api.simulations.models_experience import DailyChallenge

URL = '/api/v1/simulations/admin/daily/'


class AdminDailyTests(TestCase):
    def setUp(self):
        U = get_user_model()
        self.staff = U.objects.create_user(email='dstaff@t.com', password='Str0ng-Test-Pass!42', is_staff=True)
        self.learner = U.objects.create_user(email='dlearn@t.com', password='Str0ng-Test-Pass!42')
        self.c = APIClient()
        self.c.force_authenticate(self.staff)
        self.today = timezone.now().date()
        self.scenario = sorted(ranking.known_scenarios())[0]

    def body(self, **kw):
        base = {'date': self.today.isoformat(), 'scenario': self.scenario, 'difficulty': 'hard',
                'reason': 'owner asked'}
        base.update(kw)
        return base

    def test_learner_and_anonymous_are_denied(self):
        lc = APIClient()
        lc.force_authenticate(self.learner)
        for client in (lc, APIClient()):
            self.assertIn(client.get(URL).status_code, (401, 403))
            self.assertIn(client.post(URL, self.body(), format='json').status_code, (401, 403))
        self.assertEqual(DailyChallenge.objects.count(), 0)

    def test_get_lists_seven_days_and_writes_nothing(self):
        r = self.c.get(URL)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.data['days']), 7)
        self.assertEqual(r.data['days'][0]['date'], self.today)
        self.assertFalse(r.data['days'][0]['stored'])
        self.assertEqual(DailyChallenge.objects.count(), 0)
        self.assertEqual(r.data['days'][0]['seed'], daily.pick(self.today).seed)

    def test_override_changes_pick_and_writes_audit_row(self):
        before = daily.pick(self.today)
        r = self.c.post(URL, self.body(), format='json')
        self.assertEqual(r.status_code, 200, r.content)
        row = DailyChallenge.objects.get(date=self.today)
        self.assertEqual((row.scenario, row.difficulty, row.seed), (self.scenario, 'hard', before.seed))
        log = AdminAuditLog.objects.get(model_name='DailyChallenge')
        self.assertEqual((log.action, log.user_id, log.reason), ('override', self.staff.pk, 'owner asked'))
        self.assertEqual(log.changes['before']['difficulty'], 'standard')
        self.assertEqual(log.changes['after']['difficulty'], 'hard')

    def test_override_a_future_day_and_set_seed(self):
        day = self.today + datetime.timedelta(days=3)
        r = self.c.post(URL, self.body(date=day.isoformat(), seed=42), format='json')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(DailyChallenge.objects.get(date=day).seed, 42)
        self.assertIsNone(AdminAuditLog.objects.get(model_name='DailyChallenge').changes['before'])

    def test_bad_input_is_400_and_writes_nothing(self):
        past = (self.today - datetime.timedelta(days=1)).isoformat()
        far = (self.today + datetime.timedelta(days=31)).isoformat()
        for bad in (dict(date=past), dict(date=far), dict(date='nope'), dict(scenario='nope'),
                    dict(difficulty='insane'), dict(seed=-1), dict(seed=True), dict(seed='7'),
                    dict(reason=''), dict(reason='x' * 301), dict(reason=5)):
            r = self.c.post(URL, self.body(**bad), format='json')
            self.assertEqual(r.status_code, 400, bad)
        self.assertEqual(DailyChallenge.objects.count(), 0)
        self.assertEqual(AdminAuditLog.objects.filter(model_name='DailyChallenge').count(), 0)
