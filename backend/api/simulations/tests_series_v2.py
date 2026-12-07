"""P05 T5: series read endpoint for engine v2."""
from django.db import connection
from django.test.utils import CaptureQueriesContext

from api.simulations.engine.actions import decisions
from api.simulations.models import SimulationSession
from api.simulations.tests_views_v2 import SPEC, V2Base, act
from api.simulations.views_v2 import load_spec


class SeriesTests(V2Base):
    def play(self, sid, ticks=7):
        self.assertEqual(self.c.post(self.url(sid, 'actions/'), act('a1', 1500), format='json').status_code, 201)
        r = self.c.post(self.url(sid, 'advance/'), {'ticks': ticks}, format='json')
        self.assertEqual(r.status_code, 200, r.content)

    def test_owner_only_other_user_404(self):
        sid = self.create()
        self.assertEqual(self.c.get(self.url(sid, 'series/')).status_code, 200)
        self.assertEqual(self.oc.get(self.url(sid, 'series/')).status_code, 404)

    def test_values_equal_replay(self):
        sid = self.create()
        self.play(sid)
        r = self.c.get(self.url(sid, 'series/?vars=cash,customers'))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data['ticks'], list(range(8)))
        s = SimulationSession.objects.get(pk=sid)
        for t in range(8):
            world, _ = decisions.rebuild(load_spec('marketing_budget_v2'), s.seed, s.pk, s.decision_history, t)
            self.assertEqual(r.data['series']['cash'][t], world.state['cash'])
            self.assertEqual(r.data['series']['customers'][t], world.state['customers'])

    def test_query_count_is_fixed(self):
        short = self.create()
        self.play(short, 2)
        long = self.create(seed=8)
        self.play(long, 20)
        counts = []
        for sid in (short, long):
            with CaptureQueriesContext(connection) as ctx:
                self.assertEqual(self.c.get(self.url(sid, 'series/')).status_code, 200)
            counts.append(len(ctx))
        self.assertEqual(counts[0], counts[1])
        self.assertLessEqual(counts[0], 3)  # session (with template) and one snapshot query

    def test_pagination(self):
        sid = self.create()
        self.play(sid, 10)
        a = self.c.get(self.url(sid, 'series/?vars=cash&limit=4'))
        self.assertEqual((a.data['ticks'], a.data['next_start']), ([0, 1, 2, 3], 4))
        b = self.c.get(self.url(sid, 'series/?vars=cash&limit=4&start=8'))
        self.assertEqual((b.data['ticks'], b.data['next_start']), ([8, 9, 10], None))

    def test_bad_input_is_400(self):
        sid = self.create()
        for q in ('limit=0', 'limit=100000', 'start=-1', 'start=x', 'vars=nope'):
            self.assertEqual(self.c.get(self.url(sid, 'series/?' + q)).status_code, 400, q)

    def test_default_vars_are_all_state_vars(self):
        sid = self.create()
        r = self.c.get(self.url(sid, 'series/'))
        self.assertEqual(sorted(r.data['vars']), sorted(SPEC['definition']['vars']))

    def test_state_lists_lever_bounds(self):
        sid = self.create()
        r = self.c.get(self.url(sid))
        self.assertEqual(r.data['levers']['set_spend'], {'var': 'spend', 'min': 0, 'max': 5000})
