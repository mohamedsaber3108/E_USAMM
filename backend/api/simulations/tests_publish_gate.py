"""P25-A5-T3: publish gate. Failing playtest report refuses publish; flag off changes nothing."""
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from api.simulations.engine.kinds.playtest_samples import SAMPLE_SPECS
from api.simulations.models_specs import ScenarioSpec
from api.simulations.publish_gate import PublishGateError, check_spec, enforce

_PLAYTEST = 'api.simulations.publish_gate.playtest'
_OK = {'kind': 'queue_ops', 'runs': 5, 'spread': 10.0, 'top': 'expert', 'issues': [], 'ok': True}
_BAD = dict(_OK, issues=['scores are flat: bot means differ by only 0.0 points'], ok=False)


def _row(status=ScenarioSpec.DRAFT, spec=None):
    return ScenarioSpec(scenario='gate_demo', version=1, status=status, kind='queue_ops',
                        spec=spec or SAMPLE_SPECS['queue_ops'])


class PublishGateServiceTests(TestCase):
    def test_real_playtest_returns_report(self):
        report = check_spec(SAMPLE_SPECS['queue_ops'], runs=3)
        self.assertIn('ok', report)
        self.assertEqual(report['runs'], 3)

    def test_spec_without_kind_is_skipped(self):
        self.assertIsNone(check_spec({'name': 'v2 spec'}))

    def test_enforce_fails_and_passes(self):
        with mock.patch(_PLAYTEST, return_value=_BAD):
            with self.assertRaises(PublishGateError) as ctx:
                enforce(SAMPLE_SPECS['queue_ops'])
        self.assertIn('flat', str(ctx.exception))
        with mock.patch(_PLAYTEST, return_value=_OK):
            self.assertEqual(enforce(SAMPLE_SPECS['queue_ops']), _OK)


class PublishGateSaveTests(TestCase):
    @override_settings(SIM_PUBLISH_GATE_ENABLED=True)
    def test_flag_on_failing_report_refuses_publish(self):
        with mock.patch(_PLAYTEST, return_value=_BAD):
            with self.assertRaises(PublishGateError):
                _row(ScenarioSpec.PUBLISHED).save()
        self.assertEqual(ScenarioSpec.objects.count(), 0)

    @override_settings(SIM_PUBLISH_GATE_ENABLED=True)
    def test_flag_on_passing_report_publishes(self):
        with mock.patch(_PLAYTEST, return_value=_OK):
            _row(ScenarioSpec.PUBLISHED).save()
        self.assertEqual(ScenarioSpec.objects.get().status, ScenarioSpec.PUBLISHED)

    @override_settings(SIM_PUBLISH_GATE_ENABLED=True)
    def test_flag_on_draft_save_is_not_gated(self):
        with mock.patch(_PLAYTEST, side_effect=AssertionError('must not run')):
            _row(ScenarioSpec.DRAFT).save()
        self.assertEqual(ScenarioSpec.objects.count(), 1)

    @override_settings(SIM_PUBLISH_GATE_ENABLED=True)
    def test_unchanged_published_row_is_not_replayed(self):
        with mock.patch(_PLAYTEST, return_value=_OK):
            row = _row(ScenarioSpec.PUBLISHED)
            row.save()
        with mock.patch(_PLAYTEST, side_effect=AssertionError('must not run')):
            row.save()

    @override_settings(SIM_PUBLISH_GATE_ENABLED=False)
    def test_flag_off_publishes_without_playtest(self):
        with mock.patch(_PLAYTEST, side_effect=AssertionError('must not run')):
            _row(ScenarioSpec.PUBLISHED).save()
        self.assertEqual(ScenarioSpec.objects.get().status, ScenarioSpec.PUBLISHED)

    @override_settings(SIM_PUBLISH_GATE_ENABLED='yes')
    def test_flag_needs_exact_true(self):
        with mock.patch(_PLAYTEST, side_effect=AssertionError('must not run')):
            _row(ScenarioSpec.PUBLISHED).save()


class PublishGateCommandTests(TestCase):
    def setUp(self):
        _row().save()

    def _run(self, *args):
        out = StringIO()
        call_command('publish_gate_check', '--scenario', 'gate_demo', *args, stdout=out)
        return out.getvalue()

    def test_pass_check_only_leaves_draft(self):
        with mock.patch(_PLAYTEST, return_value=_OK):
            self.assertIn('OK', self._run())
        self.assertEqual(ScenarioSpec.objects.get().status, ScenarioSpec.DRAFT)

    def test_pass_publish(self):
        with mock.patch(_PLAYTEST, return_value=_OK):
            self._run('--publish')
        self.assertEqual(ScenarioSpec.objects.get().status, ScenarioSpec.PUBLISHED)

    def test_fail_refuses_even_with_flag_off(self):
        with mock.patch(_PLAYTEST, return_value=_BAD):
            with self.assertRaises(CommandError):
                self._run('--publish')
        self.assertEqual(ScenarioSpec.objects.get().status, ScenarioSpec.DRAFT)

    def test_unknown_scenario(self):
        with self.assertRaises(CommandError):
            call_command('publish_gate_check', '--scenario', 'nope', stdout=StringIO())
