"""P25-A0: ScenarioSpec store, DB-first load_spec with fixture fallback, idempotent import."""
import copy
from io import StringIO

from django.core.management import call_command
from django.test import TestCase, override_settings

from api.simulations.engine.actions.levers import ActionError
from api.simulations.models_specs import ScenarioSpec, spec_checksum
from api.simulations.views_v2 import load_spec


def _fixture():
    return copy.deepcopy(load_spec('marketing_budget_v2'))


class ScenarioSpecStoreTests(TestCase):
    def _row(self, scenario='marketing_budget_v2', status='published', version=1, marker='db'):
        spec = _fixture()
        spec['marker'] = marker
        return ScenarioSpec.objects.create(scenario=scenario, version=version, status=status,
                                           kind=spec.get('kind', ''), spec=spec)

    def test_checksum_set_on_save(self):
        row = self._row()
        self.assertEqual(row.checksum, spec_checksum(row.spec))

    @override_settings(SIM_DB_SPECS_ENABLED=False)
    def test_flag_off_ignores_db(self):
        self._row()
        self.assertNotIn('marker', load_spec('marketing_budget_v2'))

    @override_settings(SIM_DB_SPECS_ENABLED=True)
    def test_flag_on_reads_newest_published(self):
        self._row(version=1, marker='v1')
        self._row(version=2, marker='v2')
        self._row(version=3, status='draft', marker='v3')
        self.assertEqual(load_spec('marketing_budget_v2')['marker'], 'v2')

    @override_settings(SIM_DB_SPECS_ENABLED=True)
    def test_flag_on_without_row_falls_back_to_fixture(self):
        self.assertNotIn('marker', load_spec('marketing_budget_v2'))

    @override_settings(SIM_DB_SPECS_ENABLED=True)
    def test_draft_only_is_not_served(self):
        self._row(status='draft')
        self.assertNotIn('marker', load_spec('marketing_budget_v2'))

    @override_settings(SIM_DB_SPECS_ENABLED=True)
    def test_db_only_scenario_loads_and_unknown_fails(self):
        self._row(scenario='new_one')
        self.assertEqual(load_spec('new_one')['marker'], 'db')
        with self.assertRaises(ActionError):
            load_spec('missing')
        with self.assertRaises(ActionError):
            load_spec('../etc/passwd')

    @override_settings(SIM_DB_SPECS_ENABLED=False)
    def test_flag_off_db_only_scenario_unknown(self):
        self._row(scenario='new_one')
        with self.assertRaises(ActionError):
            load_spec('new_one')

    def test_import_is_idempotent_and_draft(self):
        call_command('import_scenario_specs', stdout=StringIO())
        call_command('import_scenario_specs', stdout=StringIO())
        rows = ScenarioSpec.objects.filter(scenario='marketing_budget_v2')
        self.assertEqual(rows.count(), 1)
        self.assertEqual(rows.first().status, 'draft')
        self.assertEqual(rows.first().spec, _fixture())
