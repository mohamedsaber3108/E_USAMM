"""P05 T7: advisor consult API for engine v2."""
from unittest import mock

from django.test import override_settings

from api.simulations.models import SimulationSession
from api.simulations.models_experience import AdvisorProfile
from api.simulations.tests_views_v2 import V2Base, act


def consult(cid='c1', advisor='cfo'):
    return {'consult_id': cid, 'advisor': advisor}


@override_settings(SIM_V2_ADVISOR_LIMIT=3)
class ConsultTests(V2Base):
    def setUp(self):
        super().setUp()
        AdvisorProfile.objects.create(
            scenario='marketing_budget_v2', key='cfo', name_en='The CFO', name_ar='المدير المالي',
            viewpoint_en='Watch the cash.', viewpoint_ar='راقب النقد.',
            limits_en='I only see money.', consult_cost={'ticks': 2})

    def post(self, sid, body, client=None, tail='consult/'):
        return (client or self.c).post(self.url(sid, tail), body, format='json')

    def test_template_advice_and_cost_in_ticks(self):
        sid = self.create()
        r = self.post(sid, consult())
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.data['consult']['source'], 'template')
        self.assertIn('Watch the cash.', r.data['consult']['text'])
        self.assertEqual(r.data['tick'], 2)
        self.assertEqual(r.data['consult']['cost'], {'ticks': 2})

    def test_arabic_text(self):
        sid = self.create()
        r = self.c.post(self.url(sid, 'consult/?lang=ar'), consult(), format='json')
        self.assertIn('راقب النقد.', r.data['consult']['text'])

    def test_same_consult_id_charges_once(self):
        sid = self.create()
        first = self.post(sid, consult())
        again = self.post(sid, consult())
        self.assertEqual(again.status_code, 200)
        self.assertTrue(again.data['replayed'])
        self.assertEqual(again.data['tick'], 2)
        self.assertEqual(again.data['consult']['text'], first.data['consult']['text'])
        self.assertEqual(len(SimulationSession.objects.get(pk=sid).active_events), 1)

    def test_same_id_other_advisor_is_409(self):
        sid = self.create()
        self.post(sid, consult())
        self.assertEqual(self.post(sid, consult(advisor='other')).status_code, 409)

    def test_advice_is_stored_in_the_session_log(self):
        sid = self.create()
        self.post(sid, consult())
        log = SimulationSession.objects.get(pk=sid).active_events
        self.assertEqual((log[0]['kind'], log[0]['advisor'], log[0]['tick']), ('consult', 'cfo', 0))

    def test_consult_never_changes_levers(self):
        sid = self.create()
        self.c.post(self.url(sid, 'actions/'), act('a1', 1500), format='json')
        before = SimulationSession.objects.get(pk=sid).decision_history
        r = self.post(sid, consult())
        self.assertEqual(SimulationSession.objects.get(pk=sid).decision_history, before)
        self.assertEqual(r.data['state']['spend'], 1500)

    def test_limit_zero_setting_denies(self):
        sid = self.create()
        with override_settings(SIM_V2_ADVISOR_LIMIT=0):
            self.assertEqual(self.post(sid, consult()).status_code, 403)
        self.assertEqual(SimulationSession.objects.get(pk=sid).environment_state['tick'], 0)

    def test_limit_counts_per_session(self):
        sid = self.create()
        with override_settings(SIM_V2_ADVISOR_LIMIT=1):
            self.assertEqual(self.post(sid, consult('a')).status_code, 201)
            self.assertEqual(self.post(sid, consult('b')).status_code, 403)

    def test_ai_failure_gives_template(self):
        sid = self.create()
        with override_settings(SIM_V2_ADVISOR_AI_ENABLED=True), \
                mock.patch('services.simulation_ai_service.get_simulation_ai_service', side_effect=RuntimeError('down')):
            r = self.post(sid, consult())
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data['consult']['source'], 'template')

    def test_ai_not_called_when_setting_is_off(self):
        sid = self.create()
        with mock.patch('services.simulation_ai_service.get_simulation_ai_service') as svc:
            self.post(sid, consult())
        svc.assert_not_called()

    def test_ai_text_used_when_enabled(self):
        sid = self.create()
        fake = mock.Mock()
        fake._call_model.return_value = 'Hold the budget.'
        with override_settings(SIM_V2_ADVISOR_AI_ENABLED=True), \
                mock.patch('services.simulation_ai_service.get_simulation_ai_service', return_value=fake):
            r = self.post(sid, consult())
        self.assertEqual((r.data['consult']['source'], r.data['consult']['text']), ('ai', 'Hold the budget.'))

    def test_owner_only_and_unknown_advisor(self):
        sid = self.create()
        self.assertEqual(self.post(sid, consult(), client=self.oc).status_code, 404)
        self.assertEqual(self.post(sid, consult(advisor='nobody')).status_code, 404)

    def test_bad_input_is_400(self):
        sid = self.create()
        for body in ({}, {'consult_id': 'bad id!', 'advisor': 'cfo'}, {'consult_id': 'x'}):
            self.assertEqual(self.post(sid, body).status_code, 400, body)

    def test_finished_session_is_409(self):
        sid = self.create()
        self.c.post(self.url(sid, 'finish/'), {}, format='json')
        self.assertEqual(self.post(sid, consult()).status_code, 409)

    def test_cost_beyond_the_end_is_400(self):
        sid = self.create()
        self.c.post(self.url(sid, 'advance/'), {'ticks': 29}, format='json')
        self.assertEqual(self.post(sid, consult()).status_code, 400)

    def test_bad_profile_cost_is_400(self):
        AdvisorProfile.objects.filter(key='cfo').update(consult_cost={'ticks': 99})
        sid = self.create()
        self.assertEqual(self.post(sid, consult()).status_code, 400)


class AdvisorListTests(V2Base):
    def setUp(self):
        super().setUp()
        AdvisorProfile.objects.create(
            scenario='marketing_budget_v2', key='cfo', name_en='The CFO', name_ar='المدير المالي',
            viewpoint_en='Watch the cash.', limits_en='Money only.', consult_cost={'ticks': 2})
        AdvisorProfile.objects.create(
            scenario='marketing_budget_v2', key='bad', name_en='Bad', name_ar='س', consult_cost={'ticks': 99})
        AdvisorProfile.objects.create(
            scenario='other_scenario', key='x', name_en='X', name_ar='X')

    def get(self, sid, q='', client=None):
        return (client or self.c).get(self.url(sid, 'advisors/' + q))

    def test_lists_this_scenario_with_cost_and_default_remaining(self):
        sid = self.create()
        r = self.get(sid)
        self.assertEqual(r.status_code, 200)
        self.assertEqual([a['key'] for a in r.data['advisors']], ['cfo'])  # bad cost and other scenario hidden
        self.assertEqual(r.data['advisors'][0]['cost'], {'ticks': 2})
        self.assertEqual((r.data['limit'], r.data['used'], r.data['remaining']), (3, 0, 3))
        self.assertEqual(r.data['history'], [])

    def test_arabic_name(self):
        sid = self.create()
        self.assertEqual(self.get(sid, '?lang=ar').data['advisors'][0]['name'], 'المدير المالي')

    def test_remaining_drops_after_consult_and_history_keeps_advice(self):
        sid = self.create()
        self.c.post(self.url(sid, 'consult/'), {'consult_id': 'c1', 'advisor': 'cfo'}, format='json')
        r = self.get(sid)
        self.assertEqual((r.data['used'], r.data['remaining']), (1, 2))
        self.assertIn('Watch the cash.', r.data['history'][0]['text'])

    def test_unlimited_entitlement_gives_null(self):
        sid = self.create()
        with mock.patch('api.simulations.experience.sim_access._entitled', return_value=float('inf')):
            r = self.get(sid)
        self.assertEqual((r.data['limit'], r.data['remaining']), (None, None))

    def test_owner_only(self):
        sid = self.create()
        self.assertEqual(self.get(sid, client=self.oc).status_code, 404)


class DefaultLimitTests(V2Base):
    """No setting override: the built-in allowance of 3 consults per session applies."""

    def setUp(self):
        super().setUp()
        AdvisorProfile.objects.create(
            scenario='marketing_budget_v2', key='cfo', name_en='The CFO', name_ar='م',
            consult_cost={'ticks': 1})

    def go(self, sid, n):
        return self.c.post(self.url(sid, 'consult/'), {'consult_id': f'c{n}', 'advisor': 'cfo'}, format='json')

    def test_default_allows_three_then_denies(self):
        sid = self.create()
        self.assertEqual([self.go(sid, n).status_code for n in range(4)], [201, 201, 201, 403])

    def test_limit_is_per_session(self):
        a, b = self.create(), self.create(seed=8)
        for n in range(3):
            self.go(a, n)
        self.assertEqual(self.go(a, 9).status_code, 403)
        self.assertEqual(self.go(b, 0).status_code, 201)

    @override_settings(SIM_V2_ADVISOR_LIMIT=5)
    def test_setting_overrides_default(self):
        sid = self.create()
        self.assertEqual([self.go(sid, n).status_code for n in range(5)], [201] * 5)
        self.assertEqual(self.go(sid, 5).status_code, 403)

    def test_entitlement_overrides_setting(self):
        sid = self.create()
        with mock.patch('api.simulations.experience.sim_access._entitled', return_value=1):
            self.assertEqual([self.go(sid, n).status_code for n in range(2)], [201, 403])

    def test_entitlement_zero_denies_and_unlimited_allows(self):
        sid = self.create()
        with mock.patch('api.simulations.experience.sim_access._entitled', return_value=0):
            self.assertEqual(self.go(sid, 0).status_code, 403)
        with mock.patch('api.simulations.experience.sim_access._entitled', return_value=float('inf')):
            self.assertEqual([self.go(sid, n).status_code for n in range(1, 6)], [201] * 5)

    def test_unknown_entitlement_falls_back_to_default(self):
        sid = self.create()
        with mock.patch('api.simulations.experience.sim_access._entitled', return_value=None):
            self.assertEqual(self.go(sid, 0).status_code, 201)
