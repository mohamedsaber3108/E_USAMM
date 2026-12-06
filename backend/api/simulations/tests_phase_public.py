"""Learner phase and template responses must not carry server-only fields."""

from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIRequestFactory, force_authenticate

from api.courses.models import Domain
from api.simulations.models import SimulationPhase, SimulationTemplate
from api.simulations.serializers import PUBLIC_PHASE_FIELDS
from api.simulations.views import SimulationSessionViewSet, SimulationTemplateViewSet

User = get_user_model()

LEAKED = [
    'evaluation_criteria', 'transitions', 'narrative_prompt', 'narrative_prompt_ar',
    'max_phase_score', 'timeout_action',
]
TEMPLATE_LEAKED = ['ai_config', 'ai_config_overrides', 'endings', 'random_events']


class PhasePublicTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email='pp@t.com', password='Str0ng-Test-Pass!42')
        self.staff = User.objects.create_user(
            email='pps@t.com', password='Str0ng-Test-Pass!42', is_staff=True)
        domain = Domain.objects.create(name='Fin', slug='fin-pp', icon='x')
        self.template = SimulationTemplate.objects.create(
            title='T', slug='t-pp', description='d', domain=domain,
            scenario_context={'en': 'ctx', 'ar': 'سياق', 'balance': {'secret': 1}},
            endings=[{'id': 'win', 'conditions': 'x'}],
            random_events=[{'id': 'e', 'impact': 'y'}],
            ai_config_overrides={'k': 'v'})
        self.p1 = SimulationPhase.objects.create(
            template=self.template, phase_id='p1', title='P1', title_ar='م١',
            order=1, narrative_prompt='SECRET PROMPT', narrative_prompt_ar='سر',
            static_narrative='S', static_narrative_ar='قصة',
            evaluation_criteria={'rubric': 1}, transitions={'default': 'p2'},
            max_phase_score=77, timeout_action='fail',
            available_actions=[{'id': 'a', 'label': 'A', 'label_ar': 'أ', 'score': 9}])

    def _detail(self, user):
        request = APIRequestFactory().get('/x/')
        if user:
            force_authenticate(request, user=user)
        response = SimulationTemplateViewSet.as_view({'get': 'retrieve'})(request, slug='t-pp')
        response.render()
        self.assertEqual(response.status_code, 200)
        return response.data

    def test_anonymous_detail_has_no_leaked_keys(self):
        data = self._detail(None)
        phase = data['phases'][0]
        for key in LEAKED:
            self.assertNotIn(key, phase)
        self.assertTrue(set(phase) <= set(PUBLIC_PHASE_FIELDS))
        for key in TEMPLATE_LEAKED:
            self.assertNotIn(key, data)
        self.assertNotIn('balance', data['scenario_context'])

    def test_arabic_fields_survive(self):
        data = self._detail(self.user)
        phase = data['phases'][0]
        self.assertEqual(phase['title_ar'], 'م١')
        self.assertEqual(phase['static_narrative_ar'], 'قصة')
        self.assertEqual(phase['available_actions'][0]['label_ar'], 'أ')
        self.assertNotIn('score', phase['available_actions'][0])
        self.assertEqual(data['scenario_context']['ar'], 'سياق')

    def test_staff_keeps_full_fields(self):
        data = self._detail(self.staff)
        phase = data['phases'][0]
        for key in LEAKED:
            self.assertIn(key, phase)
        self.assertEqual(phase['available_actions'][0]['score'], 9)
        for key in TEMPLATE_LEAKED:
            self.assertIn(key, data)
        self.assertIn('balance', data['scenario_context'])

    def test_learner_start_has_no_leaked_keys(self):
        service = mock.Mock()
        service.generate_phase_narrative.return_value = 'n'
        request = APIRequestFactory().post('/x/', {'template_slug': 't-pp'}, format='json')
        force_authenticate(request, user=self.user)
        with mock.patch('api.simulations.views.get_simulation_ai_service',
                        return_value=service):
            response = SimulationSessionViewSet.as_view({'post': 'start'})(request)
        response.render()
        self.assertEqual(response.status_code, 201)
        phase = response.data['current_phase_data']
        for key in LEAKED:
            self.assertNotIn(key, phase)
        self.assertNotIn('SECRET PROMPT', response.content.decode())
