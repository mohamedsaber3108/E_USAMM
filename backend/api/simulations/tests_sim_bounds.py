"""P04 task 1: AI-parsed numbers are bounded before they are saved. No real AI calls."""

from decimal import Decimal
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
        self.assertEqual(response.status_code, 200)
        self.world.refresh_from_db()
        self.assertEqual(self.world.kpi_values, {'nps': 100, 'roas': 2.0})
        self.assertEqual(self.world.stakeholders[0]['trust_level'], 40)
        self.assertLessEqual(self.world.simulation_week, 520)

    def advance(self, update):
        self.task.status = 'completed'
        self.task.save()
        service = mock.Mock()
        service.advance_world.return_value = update
        service.generate_tasks.side_effect = RuntimeError('no ai')
        with mock.patch('api.simulations.views_dynamic.get_simulation_ai_service', return_value=service):
            return self.call('advance_time')

    def test_huge_int_and_decimal_kpi_updates(self):
        response = self.advance({
            'kpi_updates': {'nps': 10**400, 'roas': Decimal('2.5')},
            'stakeholder_updates': [{'id': 'ceo', 'trust_delta': 10**400}],
        })
        self.assertEqual(response.status_code, 200)
        self.world.refresh_from_db()
        self.assertEqual(self.world.kpi_values['nps'], 50)  # huge int ignored
        self.assertEqual(self.world.kpi_values['roas'], 2.5)
        self.assertEqual(self.world.stakeholders[0]['trust_level'], 50)

    def test_new_events_market_and_world_log_are_capped(self):
        deep = {'a': {'b': {'c': {'d': {'e': {'f': 1}}}}}}
        self.world.world_log = [{'n': i} for i in range(sb.WORLD_LOG_MAX)]
        self.world.save()
        response = self.advance({
            'new_events': [{'t': 'x' * 5000}] * 100 + [deep],
            'market_updates': {f'k{i}': i for i in range(500)},
            'world_log_entry': {'last': True},
        })
        self.assertEqual(response.status_code, 200)
        self.world.refresh_from_db()
        self.assertEqual(len(self.world.upcoming_events), sb.JSON_MAX_ITEMS)
        self.assertEqual(len(self.world.upcoming_events[0]['t']), sb.JSON_MAX_STR)
        self.assertLessEqual(len(self.world.market_state), sb.JSON_MAX_KEYS)
        self.assertEqual(len(self.world.world_log), sb.WORLD_LOG_MAX)
        self.assertEqual(self.world.world_log[-1], {'last': True})
        self.assertEqual(self.world.world_log[0], {'n': 1})  # oldest dropped


class CapJsonUnitTests(SimpleTestCase):
    def test_key_count_key_length_string_and_list(self):
        out = sb.cap_json({str(i) + ('k' * 100): i for i in range(80)})
        self.assertEqual(len(out), sb.JSON_MAX_KEYS)
        self.assertTrue(all(len(k) <= sb.JSON_MAX_KEY_LEN for k in out))
        self.assertEqual(len(sb.cap_json('x' * 9999)), sb.JSON_MAX_STR)
        self.assertEqual(len(sb.cap_json(list(range(99)))), sb.JSON_MAX_ITEMS)

    def test_depth_cap(self):
        value = 1
        for _ in range(8):
            value = {'n': value}
        out = sb.cap_json(value)
        depth = 0
        while isinstance(out, dict):
            out = out['n']
            depth += 1
        self.assertEqual(depth, sb.JSON_MAX_DEPTH)
        self.assertIsNone(out)

    def test_small_value_unchanged_and_nan_scrubbed(self):
        self.assertEqual(sb.cap_json({'a': [1, 'b', {'c': 2}]}), {'a': [1, 'b', {'c': 2}]})
        self.assertEqual(sb.cap_json({'a': NAN}), {'a': None})

    def test_huge_int_and_decimal(self):
        self.assertIsNone(sb.as_number(10**400))
        self.assertIsNone(sb.as_number(-10**400))
        self.assertEqual(sb.as_number(Decimal('2.5')), 2.5)
        self.assertIsNone(sb.as_number(Decimal('NaN')))
        self.assertEqual(sb.apply_kpi_delta(Decimal('100'), Decimal('10')), 110)
        self.assertEqual(sb.clamp_score(Decimal('7.5'), Decimal('20')), 7.5)
        self.assertEqual(sb.apply_kpi_delta(100, 10**400), 100)
        state = {'cash': 10.0}
        sb.apply_resource_changes(state, {'cash': 10**400}, [])
        self.assertEqual(state['cash'], 10.0)
        kpis = {'a': 100}
        sb.apply_kpi_updates(kpis, {'a': 10**400}, [])
        self.assertEqual(kpis['a'], 100)

    def test_apply_step_failure_keeps_old_value(self):
        kpis = {'a': 100}
        with mock.patch.object(sb, 'apply_kpi_delta', side_effect=RuntimeError('boom')):
            with self.assertLogs('api.simulations.sim_bounds', level='WARNING') as cm:
                sb.apply_kpi_changes(kpis, {'a': 5}, [])
        self.assertEqual(kpis['a'], 100)
        self.assertEqual(len(cm.records), 1)


class GuidedDecideTests(TestCase):
    def test_decide_with_hostile_resource_and_environment_changes(self):
        from api.simulations.views import SimulationSessionViewSet
        from api.simulations.models import SimulationPhase
        user = User.objects.create_user(email='dc@t.com', password='Str0ng-Test-Pass!42')
        domain = Domain.objects.create(name='Fin', slug='fin', icon='x')
        template = SimulationTemplate.objects.create(
            title='G', slug='g-sb', description='d', domain=domain,
            resources_config=[{'id': 'cash', 'min': 0, 'max': 100}])
        SimulationPhase.objects.create(
            template=template, phase_id='p1', title='P1', order=1,
            transitions={'default': 'p2'}, max_phase_score=20)
        p2 = SimulationPhase.objects.create(
            template=template, phase_id='p2', title='P2', order=2, is_terminal=True)
        session = SimulationSession.objects.create(
            user=user, template=template, current_phase=template.phases.get(phase_id='p1'),
            resources_state={'cash': 50}, environment_state={'old': 1})
        evaluation = {
            'score': 10**400,
            'resource_changes': {'cash': 10**400, 'ghost': 5},
            'environment_changes': {
                **{f'k{i}': {'v': 'y' * 5000} for i in range(80)}, 'nan': float('nan')},
        }
        service = mock.Mock()
        service.evaluate_decision.return_value = evaluation
        service.generate_phase_narrative.return_value = 'next'
        request = APIRequestFactory().post(
            '/x/', {'decision_type': 'choice', 'decision_data': {'action_id': 'a'}}, format='json')
        force_authenticate(request, user=user)
        with mock.patch('api.simulations.views.get_simulation_ai_service', return_value=service):
            response = SimulationSessionViewSet.as_view({'post': 'decide'})(request, pk=session.id)
        response.render()
        self.assertEqual(response.status_code, 200)
        session.refresh_from_db()
        self.assertEqual(session.resources_state, {'cash': 50})
        self.assertEqual(session.current_score, 0)
        self.assertLessEqual(len(session.environment_state), sb.JSON_MAX_KEYS)
        self.assertEqual(session.current_phase_id, p2.id)
