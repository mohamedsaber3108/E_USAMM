from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from api.simulations.engine.adapters.legacy_v1 import to_narrative_layer
from api.simulations.models import SimulationPhase, SimulationSession, SimulationTemplate


def _make_template(slug, title='T', title_ar='', mode='guided'):
    t = SimulationTemplate.objects.create(
        title=title, title_ar=title_ar, slug=slug, description='d',
        scenario_context={'en': 'World', 'ar': 'عالم'}, simulation_mode=mode)
    SimulationPhase.objects.create(
        template=t, phase_id='p1', order=1, title='Start', title_ar='بداية',
        narrative_prompt='prompt', static_narrative='Hello', static_narrative_ar='مرحبا',
        available_actions=[
            {'id': 'a', 'label': 'Go', 'label_ar': 'اذهب', 'description': 'x', 'hidden_consequences': 'secret'},
            {'id': 'b', 'label': 'Stay', 'label_ar': 'ابق'},
        ],
        transitions={'a': 'p2', 'default': 'p3'})
    SimulationPhase.objects.create(
        template=t, phase_id='p2', order=2, title='Mid', narrative_prompt='p',
        available_actions=[{'id': 'c', 'label': 'Next'}], transitions={'default': 'p3'})
    SimulationPhase.objects.create(
        template=t, phase_id='p3', order=3, title='End', narrative_prompt='p', is_terminal=True)
    return t


class LegacyAdapterTests(TestCase):
    def setUp(self):
        self.templates = [
            _make_template('t-one', 'One', 'واحد'),
            _make_template('t-two', 'Two'),
            _make_template('t-three', 'Three', 'ثلاثة'),
        ]

    def test_three_templates_convert(self):
        for t in self.templates:
            layer = to_narrative_layer(t)
            self.assertEqual(layer['schema_version'], 2)
            self.assertEqual(layer['source'], 'legacy_v1')
            self.assertEqual(layer['start'], 'p1')
            self.assertEqual([p['id'] for p in layer['phases']], ['p1', 'p2', 'p3'])
            self.assertTrue(layer['phases'][2]['terminal'])
        first = to_narrative_layer(self.templates[0])['phases'][0]
        self.assertEqual(first['choices'][0]['next'], 'p2')
        self.assertEqual(first['choices'][1]['next'], 'p3')  # falls back to default
        self.assertEqual(first['default_next'], 'p3')

    def test_arabic_text_kept(self):
        layer = to_narrative_layer(self.templates[0])
        self.assertEqual(layer['title']['ar'], 'واحد')
        self.assertEqual(layer['scenario']['ar'], 'عالم')
        p = layer['phases'][0]
        self.assertEqual(p['narrative']['ar'], 'مرحبا')
        self.assertEqual(p['choices'][0]['label']['ar'], 'اذهب')

    def test_hidden_consequences_not_exposed(self):
        self.assertNotIn('secret', repr(to_narrative_layer(self.templates[0])))

    def test_writes_nothing(self):
        t = SimulationTemplate.objects.get(pk=self.templates[0].pk)
        with CaptureQueriesContext(connection) as ctx:
            to_narrative_layer(t)
        for q in ctx.captured_queries:
            self.assertTrue(q['sql'].lstrip().upper().startswith('SELECT'), q['sql'])
        self.assertEqual(len(ctx.captured_queries), 1)

    def test_sessions_untouched(self):
        before = SimulationSession.objects.count()
        to_narrative_layer(self.templates[1])
        self.assertEqual(SimulationSession.objects.count(), before)

    def test_missing_and_empty_fields(self):
        t = SimulationTemplate.objects.create(
            title='Odd', slug='odd', description='d', scenario_context={})
        SimulationPhase.objects.create(
            template=t, phase_id='x', order=1, title='X', narrative_prompt='p',
            available_actions=[{'label': 'no id'}, 'junk', {'id': 'ok'}],
            transitions={})
        SimulationPhase.objects.create(
            template=t, phase_id='y', order=2, title='Y', narrative_prompt='p',
            available_actions=[], transitions={'default': ''})
        layer = to_narrative_layer(t)
        x, y = layer['phases']
        self.assertEqual(x['choices'], [{'id': 'ok', 'label': {'en': '', 'ar': ''},
                                         'description': '', 'next': None}])
        self.assertEqual(x['narrative'], {'en': '', 'ar': ''})
        self.assertEqual(y['choices'], [])
        self.assertIsNone(y['default_next'])

    def test_bad_json_shapes(self):
        t = SimulationTemplate.objects.create(
            title='Bad', slug='bad', description='d', scenario_context='plain text')
        SimulationPhase.objects.create(
            template=t, phase_id='x', order=1, title='X', narrative_prompt='p',
            available_actions={'not': 'a list'}, transitions=['not', 'a dict'])
        layer = to_narrative_layer(t)
        self.assertEqual(layer['scenario'], {'en': 'plain text', 'ar': ''})
        self.assertEqual(layer['phases'][0]['choices'], [])

    def test_no_phases(self):
        t = SimulationTemplate.objects.create(title='E', slug='e', description='d')
        layer = to_narrative_layer(t)
        self.assertIsNone(layer['start'])
        self.assertEqual(layer['phases'], [])

    def test_dynamic_template_refused(self):
        t = _make_template('dyn', mode='dynamic')
        with self.assertRaises(ValueError):
            to_narrative_layer(t)
