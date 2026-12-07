"""P05 T9: what-if forecast for engine v2."""
from unittest import mock

from django.test import override_settings

from api.simulations.models import SimulationSession, SimulationTickSnapshot
from api.simulations.tests_views_v2 import V2Base, act


def plans(*values):
    return {'plans': [{'name': f'p{i}', 'actions': {'set_spend': v}} for i, v in enumerate(values)], 'runs': 6}


class ForecastTests(V2Base):
    def post(self, sid, body, client=None):
        return (client or self.c).post(self.url(sid, 'forecast/'), body, format='json')

    def test_same_input_same_output(self):
        sid = self.create()
        self.c.post(self.url(sid, 'advance/'), {'ticks': 5}, format='json')
        a = self.post(sid, plans(0, 3000)).data
        b = self.post(sid, plans(0, 3000)).data
        for d in (a, b):
            d.pop('used'), d.pop('remaining')
        self.assertEqual(a, b)

    def test_plans_differ_and_bands_are_ordered(self):
        sid = self.create()
        r = self.post(sid, plans(0, 3000))
        self.assertEqual(r.status_code, 200, r.content)
        low_spend, high_spend = r.data['plans']
        self.assertNotEqual(low_spend['final']['cash'], high_spend['final']['cash'])
        for p in r.data['plans']:
            for band in p['final'].values():
                self.assertLessEqual(band['low'], band['median'])
                self.assertLessEqual(band['median'], band['high'])
        self.assertEqual((r.data['from_tick'], r.data['to_tick'], r.data['runs']), (0, 30, 6))

    def test_nothing_changes_in_the_session(self):
        sid = self.create()
        self.c.post(self.url(sid, 'actions/'), act('a1', 1500), format='json')
        self.c.post(self.url(sid, 'advance/'), {'ticks': 3}, format='json')
        before = SimulationSession.objects.get(pk=sid)
        log, tick = list(before.decision_history), before.environment_state
        snaps = SimulationTickSnapshot.objects.filter(session_id=sid).count()
        state_before = self.c.get(self.url(sid)).data['state']
        self.assertEqual(self.post(sid, plans(100)).status_code, 200)
        after = SimulationSession.objects.get(pk=sid)
        self.assertEqual((after.decision_history, after.environment_state), (log, tick))
        self.assertEqual(SimulationTickSnapshot.objects.filter(session_id=sid).count(), snaps)
        self.assertEqual(self.c.get(self.url(sid)).data['state'], state_before)

    def test_caps_on_plans_and_runs(self):
        sid = self.create()
        self.assertEqual(self.post(sid, plans(1, 2, 3, 4)).status_code, 400)
        self.assertEqual(self.post(sid, {'plans': []}).status_code, 400)
        self.assertEqual(self.post(sid, {**plans(1), 'runs': 51}).status_code, 400)
        self.assertEqual(self.post(sid, {**plans(1), 'runs': 0}).status_code, 400)
        self.assertEqual(self.post(sid, {**plans(1), 'runs': True}).status_code, 400)

    def test_bad_lever_or_value_is_400(self):
        sid = self.create()
        self.assertEqual(self.post(sid, {'plans': [{'actions': {'nope': 1}}]}).status_code, 400)
        self.assertEqual(self.post(sid, plans(999999)).status_code, 400)
        self.assertEqual(self.post(sid, {'plans': [{'actions': 5}]}).status_code, 400)

    def test_limit_default_five_then_403(self):
        sid = self.create()
        codes = [self.post(sid, {**plans(10), 'runs': 1}).status_code for _ in range(6)]
        self.assertEqual(codes, [200] * 5 + [403])

    @override_settings(SIM_V2_FORECAST_LIMIT=1)
    def test_setting_and_entitlement_override(self):
        sid = self.create()
        self.assertEqual(self.post(sid, {**plans(10), 'runs': 1}).data['remaining'], 0)
        self.assertEqual(self.post(sid, {**plans(10), 'runs': 1}).status_code, 403)
        with mock.patch('api.simulations.experience.sim_access._entitled', return_value=float('inf')):
            r = self.post(sid, {**plans(10), 'runs': 1})
        self.assertEqual((r.status_code, r.data['remaining']), (200, None))

    def test_owner_only_finished_and_last_tick(self):
        sid = self.create()
        self.assertEqual(self.post(sid, plans(1), client=self.oc).status_code, 404)
        self.c.post(self.url(sid, 'advance/'), {'ticks': 30}, format='json')
        self.assertEqual(self.post(sid, plans(1)).status_code, 400)  # no ticks left
        self.c.post(self.url(sid, 'finish/'), {}, format='json')
        self.assertEqual(self.post(sid, plans(1)).status_code, 409)
