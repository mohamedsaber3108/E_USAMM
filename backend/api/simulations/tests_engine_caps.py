import zlib

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase

from api.courses.models import Domain
from api.simulations.engine.schema.definition_v2 import MAX_ERRORS, MAX_TICKS, validate_definition
from api.simulations.engine.snapshots import (
    MAX_EVENTS, MAX_EVENTS_BYTES, SnapshotError, pack_state, save_snapshot, unpack_state)
from api.simulations.models import SimulationSession, SimulationTemplate


def deep(n):
    x = []
    for _ in range(n):
        x = [x]
    return x


def action_def(spec):
    return {'schema_version': 2, 'vars': {'cash': 1}, 'actions': {'a': spec}}


class ValidatorCapTests(SimpleTestCase):
    def test_action_var_wrong_type_is_error_not_typeerror(self):
        for v in ([], ['cash'], {}, {'a': 1}, None, 5, 1.5, True, deep(5000)):
            errs = validate_definition(action_def({'var': v, 'min': 0, 'max': 1}))
            self.assertTrue(any('actions.a.var' in e for e in errs), v)

    def test_action_var_string_still_ok(self):
        self.assertEqual(validate_definition(action_def({'var': 'cash', 'min': 0, 'max': 1})), [])

    def test_nearby_bad_inputs_never_raise(self):
        for bad in (None, 5, 'x', [], deep(5000)):
            self.assertIsInstance(validate_definition(bad), list)
        for field in ('vars', 'equations', 'noise', 'actions', 'title', 'ticks'):
            for val in (None, 5, [], deep(5000)):
                d = {'schema_version': 2, 'vars': {'a': 1}}
                d[field] = val
                self.assertIsInstance(validate_definition(d), list)
        for text in (None, 5, [], {}):
            self.assertIsInstance(
                validate_definition({'schema_version': 2, 'vars': {'a': 1}, 'equations': {'a': text}}), list)

    def _many(self, n):
        return {'schema_version': 2, 'vars': {f'v{i}': 'x' for i in range(n)}}

    def test_error_list_exactly_at_cap(self):
        self.assertEqual(len(validate_definition(self._many(MAX_ERRORS))), MAX_ERRORS)

    def test_error_list_one_over_cap(self):
        errs = validate_definition(self._many(MAX_ERRORS + 1))
        self.assertEqual(len(errs), MAX_ERRORS + 1)
        self.assertIn('too many errors', errs[-1])

    def test_error_list_far_over_cap(self):
        errs = validate_definition(self._many(200))
        self.assertEqual(len(errs), MAX_ERRORS + 1)
        self.assertIn('too many errors', errs[-1])


class PackCapTests(SimpleTestCase):
    def test_deep_state_pack(self):
        with self.assertRaises(SnapshotError):
            pack_state(deep(100_000))

    def test_deep_blob_unpack(self):
        blob = zlib.compress(b'[' * 100_000 + b']' * 100_000)
        with self.assertRaises(SnapshotError):
            unpack_state(blob)

    def test_unpack_bad_types(self):
        for blob in (None, 5, b'', b'junk'):
            with self.assertRaises((SnapshotError, TypeError)):
                unpack_state(blob)

    def test_pack_none_and_int_ok(self):
        self.assertIsNone(unpack_state(pack_state(None)))
        self.assertEqual(unpack_state(pack_state(7)), 7)


class SaveCapTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(email='cap@t.com', password='Str0ng-Test-Pass!42')
        domain = Domain.objects.create(name='Mkt', slug='mkt-cap', icon='x')
        tpl = SimulationTemplate.objects.create(title='t', slug='t-cap', description='d', domain=domain)
        self.session = SimulationSession.objects.create(user=user, template=tpl, engine_version=2, seed=5)

    def test_tick_at_cap_ok_and_over_rejected(self):
        save_snapshot(self.session, 0, {})
        save_snapshot(self.session, MAX_TICKS, {})
        for t in (MAX_TICKS + 1, -1, 10**30, None):
            with self.assertRaises(SnapshotError):
                save_snapshot(self.session, t, {})

    def test_events_count_at_cap_ok_one_over_rejected(self):
        save_snapshot(self.session, 1, {}, [1] * MAX_EVENTS)
        with self.assertRaises(SnapshotError):
            save_snapshot(self.session, 1, {}, [1] * (MAX_EVENTS + 1))

    def test_events_bytes_at_cap_ok_one_over_rejected(self):
        # [" ... "] is 4 bytes of wrapper around the text
        save_snapshot(self.session, 2, {}, ['a' * (MAX_EVENTS_BYTES - 4)])
        with self.assertRaises(SnapshotError):
            save_snapshot(self.session, 2, {}, ['a' * (MAX_EVENTS_BYTES - 3)])

    def test_events_bad_inputs(self):
        for ev in (5, 'abc', {'a': 1}, [object()], [float('nan')], deep(100_000)):
            with self.assertRaises(SnapshotError):
                save_snapshot(self.session, 3, {}, ev)

    def test_events_none_ok(self):
        save_snapshot(self.session, 4, {}, None)

    def test_deep_state_save(self):
        with self.assertRaises(SnapshotError):
            save_snapshot(self.session, 5, deep(100_000))
