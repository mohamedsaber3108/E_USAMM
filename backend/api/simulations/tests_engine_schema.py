import zlib

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase

from api.courses.models import Domain
from api.simulations.engine.core.world import World
from api.simulations.engine.schema.definition_v2 import validate_definition
from api.simulations.engine.snapshots import (
    MAX_UNPACKED, SnapshotError, load_snapshot, pack_state, save_snapshot, unpack_state)
from api.simulations.models import SimulationSession, SimulationTemplate, SimulationTickSnapshot

GOOD = {
    'schema_version': 2,
    'title': 'Marketing budget',
    'ticks': 30,
    'vars': {'cash': 100, 'demand': 50.5},
    'equations': {'cash': 'cash + demand * 0.1', 'demand': 'clamp(demand * 1.02, 0, 500)'},
    'noise': {'demand': 2},
    'actions': {'spend': {'var': 'cash', 'min': 0, 'max': 100}},
}


def bad(**changes):
    d = dict(GOOD)
    d.update(changes)
    return d


class DefinitionValidatorTests(SimpleTestCase):
    def test_good_definition(self):
        self.assertEqual(validate_definition(GOOD), [])

    def test_minimal_definition(self):
        self.assertEqual(validate_definition({'schema_version': 2, 'vars': {'a': 1}}), [])

    def test_good_definition_runs_in_world(self):
        w = World(GOOD, 1)
        self.assertEqual(w.step()['cash'], 105.05)

    def test_not_an_object(self):
        for x in (None, [], 'x', 3):
            self.assertEqual(validate_definition(x), ['definition must be an object'])

    def test_rejects_each_bad_field(self):
        cases = {
            'version': bad(schema_version=1),
            'bool version': bad(schema_version=True),
            'unknown key': bad(extra=1),
            'title': bad(title=5),
            'ticks 0': bad(ticks=0),
            'ticks big': bad(ticks=10 ** 6),
            'ticks bool': bad(ticks=True),
            'no vars': bad(vars={}),
            'vars list': bad(vars=[1]),
            'var name': bad(vars={'1a': 1}),
            'reserved name': bad(vars={'min': 1}),
            'var nan': bad(vars={'a': float('nan')}),
            'var inf': bad(vars={'a': float('inf')}),
            'var huge': bad(vars={'a': 1e30}),
            'var string': bad(vars={'a': '1'}),
            'var bool': bad(vars={'a': True}),
            'eq unknown var': bad(equations={'zzz': '1'}),
            'eq attribute': bad(equations={'cash': 'cash.real'}),
            'eq import': bad(equations={'cash': '__import__("os")'}),
            'eq unknown name': bad(equations={'cash': 'nope + 1'}),
            'eq not text': bad(equations={'cash': 5}),
            'noise unknown': bad(noise={'zzz': 1}),
            'noise negative': bad(noise={'demand': -1}),
            'action var': bad(actions={'a': {'var': 'zzz', 'min': 0, 'max': 1}}),
            'action range': bad(actions={'a': {'var': 'cash', 'min': 5, 'max': 1}}),
            'action keys': bad(actions={'a': {'var': 'cash', 'min': 0}}),
            'action extra': bad(actions={'a': {'var': 'cash', 'min': 0, 'max': 1, 'x': 1}}),
            'action name': bad(actions={'a b': {'var': 'cash', 'min': 0, 'max': 1}}),
            'actions list': bad(actions=[]),
        }
        for label, d in cases.items():
            with self.subTest(label):
                self.assertTrue(validate_definition(d), label)

    def test_too_many_vars(self):
        d = {'schema_version': 2, 'vars': {f'v{i}': 0 for i in range(201)}}
        self.assertTrue(validate_definition(d))

    def test_long_unknown_key_is_cut_in_message(self):
        msg = validate_definition(bad(**{'k' * 5000: 1}))[0]
        self.assertLess(len(msg), 100)

    def test_does_not_mutate_input(self):
        import copy
        before = copy.deepcopy(GOOD)
        validate_definition(GOOD)
        self.assertEqual(GOOD, before)


class PackTests(SimpleTestCase):
    def test_round_trip_and_stable_bytes(self):
        s = {'b': 2.5, 'a': 1.0}
        self.assertEqual(unpack_state(pack_state(s)), s)
        self.assertEqual(pack_state(s), pack_state({'a': 1.0, 'b': 2.5}))

    def test_rejects_nan_and_objects(self):
        for s in ({'a': float('nan')}, {'a': float('inf')}, {'a': object()}):
            with self.assertRaises(SnapshotError):
                pack_state(s)

    def test_damaged_blob(self):
        for blob in (b'junk', zlib.compress(b'not json'), pack_state({'a': 1})[:-3]):
            with self.assertRaises(SnapshotError):
                unpack_state(blob)

    def test_zip_bomb_is_refused(self):
        with self.assertRaises(SnapshotError):
            unpack_state(zlib.compress(b'0' * (MAX_UNPACKED + 10), 9))

    def test_too_large_to_store(self):
        import os
        with self.assertRaises(SnapshotError):
            pack_state({'x': os.urandom(900_000).hex()})


class SnapshotStorageTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(email='snap@t.com', password='Str0ng-Test-Pass!42')
        domain = Domain.objects.create(name='Mkt', slug='mkt', icon='x')
        tpl = SimulationTemplate.objects.create(title='t', slug='t-snap', description='d', domain=domain)
        self.session = SimulationSession.objects.create(user=user, template=tpl, engine_version=2, seed=5)

    def test_save_load_replace(self):
        save_snapshot(self.session, 0, {'cash': 1.0}, ['start'])
        self.assertEqual(load_snapshot(self.session, 0), ({'cash': 1.0}, ['start']))
        save_snapshot(self.session, 0, {'cash': 2.0})
        self.assertEqual(load_snapshot(self.session, 0), ({'cash': 2.0}, []))
        self.assertEqual(SimulationTickSnapshot.objects.filter(session=self.session).count(), 1)

    def test_missing_tick(self):
        self.assertIsNone(load_snapshot(self.session, 9))

    def test_bad_tick(self):
        for t in (-1, True, '1', 1.5):
            with self.assertRaises(SnapshotError):
                save_snapshot(self.session, t, {})

    def test_replay_equals_stored(self):
        w = World(GOOD, 7)
        for _ in range(5):
            save_snapshot(self.session, w.tick + 1, w.step())
        w2 = World(GOOD, 7)
        for t in range(1, 6):
            self.assertEqual(load_snapshot(self.session, t)[0], w2.step())

    def test_deleted_with_session(self):
        save_snapshot(self.session, 1, {'a': 1})
        self.session.delete()
        self.assertEqual(SimulationTickSnapshot.objects.count(), 0)
