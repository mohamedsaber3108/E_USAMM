"""P04 T5 review fixes: huge lever values and ExprError mapping."""
from unittest import mock

from django.test import SimpleTestCase

from api.simulations.engine.actions.levers import ActionError, resolve_lever
from api.simulations.engine.core.expr import ExprError
from api.simulations.tests_views_v2 import V2Base, act

DEF = {'actions': {'set_spend': {'var': 'spend', 'min': 0, 'max': 5000}}}


class ResolveLeverTests(SimpleTestCase):
    def test_huge_and_non_finite_values_are_action_errors(self):
        for bad in (10 ** 400, -10 ** 400, float('nan'), float('inf'), float('-inf'), True, False):
            with self.subTest(value=repr(bad)[:20]):
                with self.assertRaises(ActionError):
                    resolve_lever(DEF, 'set_spend', bad)

    def test_edges_and_ints_still_work(self):
        self.assertEqual(resolve_lever(DEF, 'set_spend', 0), ('spend', 0.0))
        self.assertEqual(resolve_lever(DEF, 'set_spend', 5000), ('spend', 5000.0))
        self.assertEqual(resolve_lever(DEF, 'set_spend', 2500.5), ('spend', 2500.5))


class ApiTests(V2Base):
    def test_huge_int_is_400_not_500(self):
        sid = self.create()
        for v in (10 ** 400, -10 ** 400):
            r = self.c.post(self.url(sid, 'actions/'), act('a', v), format='json')
            self.assertEqual(r.status_code, 400)

    def test_expr_error_is_400(self):
        sid = self.create()
        with mock.patch('api.simulations.views_v2.load_spec', side_effect=ExprError('bad expression')):
            r = self.c.get(self.url(sid))
        self.assertEqual((r.status_code, r.data['detail']), (400, 'bad expression'))
