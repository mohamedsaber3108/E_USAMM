"""P04 task 1: AI-parsed numbers are bounded before they are saved. No real AI calls."""

from unittest import mock

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIRequestFactory, force_authenticate

from api.courses.models import Domain
from api.simulations import sim_bounds as sb
from api.simulations.models import (
    ProfessionProfile,
    SimulationSession,
    SimulationTask,
    SimulationTemplate,
    SimulationWorld,
)
from api.simulations.views_dynamic import DynamicSimulationViewSet

User = get_user_model()
NAN = float('nan')
INF = float('inf')
BAD = [NAN, INF, -INF, 'abc', '5', None, True, [1], {'a': 1}]


class SimBoundsUnitTests(SimpleTestCase):
    def test_score(self):
        self.assertEqual(sb.clamp_score(7, 20), 7)
        self.assertEqual(sb.clamp_score(10**9, 20), 20)
        self.assertEqual(sb.clamp_score(-5, 20), 0)
        for bad in BAD:
            self.assertEqual(sb.clamp_score(bad, 20), 0, bad)

    def test_kpi_delta_without_range_is_limited_per_step(self):
        self.assertEqual(sb.apply_kpi_delta(100, 10), 110)  # normal value unchanged
        self.assertEqual(sb.apply_kpi_delta(100, 10**12), 125)  # 25% step cap
        self.assertEqual(sb.apply_kpi_delta(100, -10**12), 75)
        self.assertEqual(sb.apply_kpi_delta(0, 999), 5)  # floor step
        for bad in BAD:
            self.assertEqual(sb.apply_kpi_delta(100, bad), 100, bad)

    def test_kpi_delta_with_range(self):
        kdef = {'min': 0, 'max': 100}
        self.assertEqual(sb.apply_kpi_delta(50, 20, kdef), 70)
        self.assertEqual(sb.apply_kpi_delta(50, 10**9, kdef), 100)
        self.assertEqual(sb.apply_kpi_delta(50, -10**9, kdef), 0)

    def test_kpi_changes_skip_unknown_and_report_applied(self):
        kpis = {'a': 100, 'b': 'oops'}
        applied = sb.apply_kpi_changes(kpis, {'a': 10, 'zzz': 5, 'b': 3}, [])
        self.assertEqual(kpis['a'], 110)
        self.assertNotIn('zzz', kpis)
        self.assertEqual(kpis['b'], 3)  # non-number current value reset to 0, then +3
        self.assertEqual(applied['a'], 10)
        self.assertEqual(sb.apply_kpi_changes(kpis, 'not a dict', []), {})
        self.assertEqual(sb.apply_kpi_changes(kpis, [1, 2], []), {})

    def test_kpi_updates(self):
        kpis = {'a': 100, 'b': 50}
        sb.apply_kpi_updates(kpis, {'a': 10**12, 'b': 'x', 'new': 1}, [{'id': 'b', 'min': 0, 'max': 60}])
        self.assertEqual(kpis, {'a': 125, 'b': 50})
        sb.apply_kpi_updates(kpis, {'a': NAN}, [])
        self.assertEqual(kpis['a'], 125)
        sb.apply_kpi_updates(kpis, {'b': 55}, [{'id': 'b', 'min': 0, 'max': 60}])
        self.assertEqual(kpis['b'], 55)

    def test_trust(self):
        self.assertEqual(sb.apply_trust(50, 5), 55)
        self.assertEqual(sb.apply_trust(50, 10**9), 60)
        self.assertEqual(sb.apply_trust(95, 10), 100)
        self.assertEqual(sb.apply_trust(3, -10), 0)
        self.assertEqual(sb.apply_trust(500, 0), 100)
        self.assertEqual(sb.apply_trust('x', 0), 50)
        for bad in BAD:
            self.assertEqual(sb.apply_trust(50, bad), 50, bad)

    def test_resources(self):
        state = {'cash': 100, 'staff': 5, 'junk': 'x'}
        cfg = [{'id': 'staff', 'min': 1, 'max': 10}]
        sb.apply_resource_changes(state, {'cash': -10**9, 'staff': 10**9, 'junk': 2, 'none': 1}, cfg)
        self.assertEqual(state, {'cash': 0, 'staff': 10, 'junk': 2})
        sb.apply_resource_changes(state, {'cash': 'x', 'staff': NAN}, cfg)
        self.assertEqual(state['cash'], 0)
        self.assertEqual(state['staff'], 10)
        sb.apply_resource_changes(state, {'cash': 10**12}, cfg)
        self.assertEqual(state['cash'], sb.RESOURCE_CAP)
        sb.apply_resource_changes(state, {'cash': -3}, cfg)
        self.assertEqual(state['cash'], sb.RESOURCE_CAP - 3)

    def test_scrub_json(self):
        self.assertEqual(sb.scrub_json({'a': [NAN, 1, {'b': INF}]}), {'a': [None, 1, {'b': None}]})

    def test_warning_logged_per_clamped_field_without_text(self):
        with self.assertLogs('api.simulations.sim_bounds', level='WARNING') as cm:
            sb.apply_kpi_delta(100, 10**9, None, 'kpi_change')
        self.assertEqual(len(cm.records), 1)
        self.assertNotIn('1000000000', cm.output[0])


class _Base(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email='sb@t.com', password='Str0ng-Test-Pass!42')
        domain = Domain.objects.create(name='Marketing', slug='marketing', icon='x')
        profile = ProfessionProfile.objects.create(
            domain=domain, kpis=[{'id': 'nps', 'min': 0, 'max': 100}, {'id': 'roas'}])
        template = SimulationTemplate.objects.create(
            title='T', slug='t-sb', description='d', domain=domain,
            simulation_mode='dynamic', profession_profile=profile,
        )
        self.session = SimulationSession.objects.create(user=self.user, template=template, mode='dynamic')
        self.world = SimulationWorld.objects.create(
            session=self.session, company_context={'name': 'Acme'},
            kpi_values={'nps': 50, 'roas': 2.0},
            stakeholders=[{'id': 'ceo', 'name': 'C', 'trust_level': 50}],
        )
        self.task = SimulationTask.objects.create(
            session=self.session, responsibility_area='strategy', title='Pick', description='d',
            input_type='decision', status='active', max_score=20,
        )

    def call(self, view, data=None):
        request = APIRequestFactory().post('/x/', data or {}, format='json')
        force_authenticate(request, user=self.user)
        response = DynamicSimulationViewSet.as_view({'post': view})(request, pk=self.session.id)
        response.render()
        return response


class HostileSubmitTaskTests(_Base):
    def submit(self, evaluation):
        service = mock.Mock()
        service.evaluate_task_response.return_value = evaluation
        with mock.patch('api.simulations.views_dynamic.get_simulation_ai_service', return_value=service):
            return self.call('submit_task', {'task_id': self.task.id, 'response': {'c': 'a'}})

    def test_hostile_reply_stays_in_range(self):
        response = self.submit({
            'score': 10**9,
            'kpi_changes': {'nps': 10**9, 'roas': 'huge', 'ghost': 5},
            'stakeholder_reactions': {'ceo': {'trust_change': 10**9}, 'x': 'bad'},
        })
        self.assertEqual(response.status_code, 200)
        self.task.refresh_from_db()
        self.session.refresh_from_db()
        self.world.refresh_from_db()
        self.assertEqual(self.task.score, 20)
        self.assertEqual(self.session.current_score, 20)
        self.assertEqual(self.world.kpi_values, {'nps': 100, 'roas': 2.0})
        self.assertEqual(self.world.stakeholders[0]['trust_level'], 60)

    def test_nan_negative_and_wrong_types(self):
        response = self.submit({
            'score': float('nan'),
            'kpi_changes': ['not', 'a', 'dict'],
            'stakeholder_reactions': 'nope',
        })
        self.assertEqual(response.status_code, 200)
        self.task.refresh_from_db()
        self.assertEqual(self.task.score, 0)

    def test_list_reply_does_not_500(self):
        response = self.submit([1, 2, 3])
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['score'], 0)

    def test_normal_reply_unchanged(self):
        response = self.submit({
            'score': 15, 'kpi_changes': {'nps': 5, 'roas': 0.25},
            'stakeholder_reactions': {'ceo': {'trust_change': -4}},
        })
        self.assertEqual(response.status_code, 200)
        self.world.refresh_from_db()
        self.assertEqual(response.data['score'], 15)
        self.assertEqual(self.world.kpi_values, {'nps': 55, 'roas': 2.25})
        self.assertEqual(self.world.stakeholders[0]['trust_level'], 46)


class HostileAdvanceTimeTests(_Base):
    def test_hostile_advance_world(self):
        self.task.status = 'completed'
        self.task.save()
        service = mock.Mock()
        service.advance_world.return_value = {
            'new_day': 'monday', 'new_week': 10**9,
            'kpi_updates': {'nps': 10**9, 'roas': 'x', 'ghost': 1},
            'market_updates': 'bad',
            'stakeholder_updates': [{'id': 'ceo', 'trust_delta': -10**9}, 'junk'],
            'world_log_entry': {'v': float('nan')},
        }
        service.generate_tasks.side_effect = RuntimeError('no ai')
        with mock.patch('api.simulations.views_dynamic.get_simulation_ai_service', return_value=service):
            response = self.call('advance_time')
        self.assertLess(response.status_code, 500)
        self.world.refresh_from_db()
        self.assertEqual(self.world.kpi_values, {'nps': 100, 'roas': 2.0})
        self.assertEqual(self.world.stakeholders[0]['trust_level'], 40)
        self.assertLessEqual(self.world.simulation_week, 520)
