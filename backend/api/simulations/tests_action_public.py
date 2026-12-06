"""Learner responses must not carry server-only keys of available_actions."""

from unittest import mock

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIRequestFactory, force_authenticate

from api.courses.models import Domain
from api.simulations.action_public import PUBLIC_ACTION_KEYS, public_actions
from api.simulations.models import SimulationPhase, SimulationSession, SimulationTemplate
from api.simulations.views import SimulationSessionViewSet, SimulationTemplateViewSet

User = get_user_model()

SECRET_KEYS = ['hidden_consequences', 'expected_output', 'score', 'is_best', 'consequence']

ACTIONS = [
    {
        'id': 'a', 'label': 'Act', 'label_ar': 'تصرف', 'description': 'd',
        'description_ar': 'وصف', 'cost': 5, 'icon': 'x',
        'hidden_consequences': ['bad'], 'expected_output': '42',
        'score': 20, 'is_best': True, 'consequence': 'boom',
    },
    {'id': 'b', 'label': 'B', 'score': 0, 'is_best': False},
]


class PublicActionsUnitTests(SimpleTestCase):
    def test_strips_server_keys_and_keeps_arabic(self):
        out = public_actions(ACTIONS)
        for action in out:
            for key in SECRET_KEYS:
                self.assertNotIn(key, action)
            self.assertTrue(set(action) <= set(PUBLIC_ACTION_KEYS))
        self.assertEqual(out[0]['label_ar'], 'تصرف')
        self.assertEqual(out[0]['description_ar'], 'وصف')
        self.assertEqual(out[0]['cost'], 5)

    def test_empty_and_bad_shapes(self):
        self.assertEqual(public_actions([]), [])
        self.assertEqual(public_actions(None), [])
        self.assertEqual(public_actions('x'), [])
        self.assertEqual(public_actions(['x', 1, {'id': 'z'}]), [{'id': 'z'}])


class ActionLeakApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email='al@t.com', password='Str0ng-Test-Pass!42')
        self.staff = User.objects.create_user(
            email='st@t.com', password='Str0ng-Test-Pass!42', is_staff=True)
        domain = Domain.objects.create(name='Fin', slug='fin-al', icon='x')
        self.template = SimulationTemplate.objects.create(
            title='T', slug='t-al', description='d', domain=domain)
        self.p1 = SimulationPhase.objects.create(
            template=self.template, phase_id='p1', title='P1', order=1,
            available_actions=ACTIONS, transitions={'default': 'p2'})
        self.p2 = SimulationPhase.objects.create(
            template=self.template, phase_id='p2', title='P2', order=2,
            available_actions=ACTIONS, is_terminal=False)
        self.empty = SimulationTemplate.objects.create(
            title='E', slug='e-al', description='d', domain=domain)
        SimulationPhase.objects.create(
            template=self.empty, phase_id='p1', title='P1', order=1)

    def _service(self):
        service = mock.Mock()
        service.generate_phase_narrative.return_value = 'n'
        service.evaluate_decision.return_value = {'score': 5}
        return service

    def _assert_clean(self, actions):
        self.assertEqual(len(actions), 2)
        for action in actions:
            for key in SECRET_KEYS:
                self.assertNotIn(key, action)
        self.assertEqual(actions[0]['label_ar'], 'تصرف')

    def test_start_strips_keys(self):
        request = APIRequestFactory().post('/x/', {'template_slug': 't-al'}, format='json')
        force_authenticate(request, user=self.user)
        with mock.patch('api.simulations.views.get_simulation_ai_service',
                        return_value=self._service()):
            response = SimulationSessionViewSet.as_view({'post': 'start'})(request)
        response.render()
        self.assertEqual(response.status_code, 201)
        self._assert_clean(response.data['current_phase_data']['available_actions'])

    def test_start_template_without_actions(self):
        request = APIRequestFactory().post('/x/', {'template_slug': 'e-al'}, format='json')
        force_authenticate(request, user=self.user)
        with mock.patch('api.simulations.views.get_simulation_ai_service',
                        return_value=self._service()):
            response = SimulationSessionViewSet.as_view({'post': 'start'})(request)
        response.render()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['current_phase_data']['available_actions'], [])

    def test_decide_next_phase_strips_keys(self):
        session = SimulationSession.objects.create(
            user=self.user, template=self.template, current_phase=self.p1)
        request = APIRequestFactory().post(
            '/x/', {'decision_type': 'choice', 'decision_data': {'action_id': 'a'}},
            format='json')
        force_authenticate(request, user=self.user)
        with mock.patch('api.simulations.views.get_simulation_ai_service',
                        return_value=self._service()):
            response = SimulationSessionViewSet.as_view({'post': 'decide'})(request, pk=session.id)
        response.render()
        self.assertEqual(response.status_code, 200)
        self._assert_clean(response.data['next_phase']['available_actions'])

    def _detail(self, user):
        request = APIRequestFactory().get('/x/')
        if user:
            force_authenticate(request, user=user)
        response = SimulationTemplateViewSet.as_view({'get': 'retrieve'})(request, slug='t-al')
        response.render()
        self.assertEqual(response.status_code, 200)
        return response.data['phases'][0]['available_actions']

    def test_template_detail_anonymous_and_learner_stripped(self):
        self._assert_clean(self._detail(None))
        self._assert_clean(self._detail(self.user))

    def test_template_detail_staff_keeps_full_data(self):
        actions = self._detail(self.staff)
        for key in SECRET_KEYS:
            self.assertIn(key, actions[0])
