"""P25-A4 inventory, extractor and classifier."""
import csv
import json
import os
import tempfile

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, TestCase

from api.simulations import inventory
from api.simulations.models import SimulationPhase, SimulationSession, SimulationTemplate


def tpl(**kw):
    base = {'id': 1, 'slug': 'x', 'title': 'X', 'description': '', 'experience_type': 'scenario',
            'interface_type': 'narrative', 'simulation_mode': 'guided'}
    base.update(kw)
    return base


class ClassifierTests(SimpleTestCase):
    def test_each_signal_maps_to_a_kind(self):
        cases = {
            'supply_chain': tpl(title='Warehouse inventory and logistics'),
            'queue_ops': tpl(title='Customer support helpdesk ticket queue'),
            'stakeholder_roleplay': tpl(title='Sales negotiation', experience_type='conversation'),
            'investigation': tpl(title='Security breach root cause', experience_type='audit'),
            'portfolio_project': tpl(title='Project management roadmap'),
            'stocks_flows': tpl(title='Marketing budget and churn'),
        }
        for kind, t in cases.items():
            self.assertEqual(inventory.classify(t)['kind'], kind, kind)

    def test_arabic_keyword(self):
        self.assertEqual(inventory.classify(tpl(title='x', title_ar='سلسلة التوريد'))['kind'], 'supply_chain')

    def test_no_signal_falls_back_with_low_confidence(self):
        r = inventory.classify(tpl(title='Zzz'))
        self.assertEqual((r['kind'], r['confidence']), (inventory.FALLBACK_KIND, 0.2))

    def test_result_is_always_a_known_kind_with_bounded_confidence(self):
        for t in (tpl(), tpl(title='crisis outage deadline'), tpl(interface_type='code')):
            r = inventory.classify(t)
            self.assertIn(r['kind'], inventory.KINDS)
            self.assertTrue(0 <= r['confidence'] <= 1)
            self.assertTrue(r['reason'])

    def test_language_and_engine(self):
        self.assertEqual(inventory.language(tpl(title_ar='ا', description_ar='ب')), 'en+ar')
        self.assertEqual(inventory.language(tpl()), 'en')
        self.assertEqual(inventory.engine_label(tpl(engine_version=2)), 'v2')
        self.assertEqual(inventory.engine_label(tpl(engine_version=None)), 'v1')


class ExtractorTests(SimpleTestCase):
    def test_draft_keeps_narrative_and_orders_stages(self):
        t = tpl(title='Supply chain', title_ar='ع', description_ar='د', learning_objectives=['a'],
                target_skills=['planning'], resources_config=[{'id': 'cash', 'name': 'Cash', 'initial_value': 5}],
                personas=[{'id': 'p1'}], endings=[{'id': 'e1'}])
        phases = [
            {'phase_id': 'b', 'title': 'B', 'order': 2, 'is_terminal': True},
            {'phase_id': 'a', 'title': 'A', 'order': 1, 'static_narrative': 'Story', 'available_actions': [{'id': 1}]},
        ]
        d = inventory.extract_v1_draft(t, phases)
        self.assertEqual([s['id'] for s in d['stages']], ['a', 'b'])
        self.assertEqual(d['stages'][0]['narrative']['en'], 'Story')
        self.assertEqual(d['kpis'][0]['start'], 5)
        self.assertEqual(d['stakeholders'], [{'id': 'p1'}])
        self.assertEqual(d['kind'], 'supply_chain')
        self.assertTrue(d['needs_review'])
        self.assertEqual(d['status'], 'draft')
        self.assertEqual(d['gaps'], [])

    def test_gaps_listed_for_thin_template(self):
        d = inventory.extract_v1_draft(tpl(), [])
        self.assertEqual(d['gaps'], ['no phases', 'no kpis', 'no arabic', 'no endings'])


class InventoryCommandTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.a = SimulationTemplate.objects.create(
            title='Supply chain game', title_ar='ع', description='d', description_ar='د', slug='sc',
            scenario_context={}, learner_role={}, engine_version=2)
        cls.b = SimulationTemplate.objects.create(
            title='Dynamic day', description='d', slug='dyn', simulation_mode='dynamic',
            scenario_context={}, learner_role={})
        SimulationPhase.objects.create(template=cls.a, phase_id='p1', title='P1', order=1)
        user = get_user_model().objects.create_user(email='u@example.com', password='x')
        SimulationSession.objects.create(user=user, template=cls.a, status='completed')
        SimulationSession.objects.create(user=user, template=cls.a, status='in_progress')

    def run_cmd(self, *args):
        path = os.path.join(tempfile.mkdtemp(), args[0])
        call_command('sim_inventory', '--output', path, *args[1:], verbosity=0)
        return path

    def test_json_report_counts_usage_and_does_not_write_db(self):
        before = (SimulationTemplate.objects.count(), SimulationSession.objects.count())
        path = self.run_cmd('r.json')
        data = json.load(open(path, encoding='utf-8'))
        self.assertEqual(data['summary']['total'], 2)
        rows = {r['slug']: r for r in data['templates']}
        self.assertEqual((rows['sc']['plays'], rows['sc']['completions']), (2, 1))
        self.assertEqual((rows['sc']['engine'], rows['sc']['language'], rows['sc']['phases']), ('v2', 'en+ar', 1))
        self.assertEqual(rows['dyn']['type'], 'dynamic')
        self.assertEqual(rows['sc']['target_kind'], 'supply_chain')
        self.assertNotIn('drafts', data)
        self.assertEqual(before, (SimulationTemplate.objects.count(), SimulationSession.objects.count()))

    def test_csv_and_drafts(self):
        rows = list(csv.DictReader(open(self.run_cmd('r.csv'), encoding='utf-8')))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]['slug'], 'sc')
        data = json.load(open(self.run_cmd('d.json', '--with-drafts'), encoding='utf-8'))
        self.assertEqual(len(data['drafts']), 2)

    def test_drafts_with_csv_refused(self):
        with self.assertRaises(CommandError):
            self.run_cmd('r.csv', '--with-drafts')

    def test_write_drafts_without_store_is_refused(self):
        try:
            import api.simulations.models_specs  # noqa: F401
            self.skipTest('spec store present')
        except ImportError:
            pass
        with self.assertRaises(CommandError):
            self.run_cmd('r.json', '--write-drafts')
