"""P05 T14: run ranking, Daily Challenge and the seed leaderboard."""
import datetime
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import override_settings
from rest_framework.test import APIClient

from api.simulations.experience import daily
from api.simulations.models import SimulationSession
from api.simulations.models_experience import DailyChallenge, SimulationRunRank
from api.simulations.tests_views_v2 import BASE, V2Base, act

LB = '/api/v1/simulations/sim/v2/leaderboard/'
DAILY = '/api/v1/simulations/sim/v2/daily/'


@override_settings(SIM_DAILY_ENABLED=True)
class RankTests(V2Base):
    def run_one(self, client, seed=7, spend=1500, difficulty=None, advance=12):
        body = {'scenario': 'marketing_budget_v2', 'seed': seed}
        if difficulty:
            body['difficulty'] = difficulty
        sid = client.post(BASE, body, format='json').data['session_id']
        client.post(self.url(sid, 'actions/'), act('a1', spend), format='json')
        client.post(self.url(sid, 'advance/'), {'ticks': advance}, format='json')
        self.assertEqual(client.post(self.url(sid, 'finish/'), {}, format='json').status_code, 200)
        return sid

    def board(self, client=None, seed=7, difficulty='standard'):
        return (client or self.c).get(LB, {'scenario': 'marketing_budget_v2', 'seed': seed, 'difficulty': difficulty})

    def test_finish_writes_one_row_and_board_lists_it(self):
        self.run_one(self.c)
        self.assertEqual(SimulationRunRank.objects.count(), 1)
        rows = self.board().data['rows']
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]['is_self'])
        self.assertIsNone(rows[0]['user_id'])

    def test_two_runs_same_seed_keep_the_best(self):
        self.run_one(self.c, spend=1500)
        first = SimulationRunRank.objects.get().composite
        self.run_one(self.c, spend=100)
        self.run_one(self.c, spend=3000)
        self.assertEqual(SimulationRunRank.objects.count(), 1)
        best = max(first, *[0])  # stored value never goes down
        self.assertGreaterEqual(SimulationRunRank.objects.get().composite, best)

    def test_different_seed_or_difficulty_never_on_the_same_board(self):
        self.run_one(self.c, seed=1)
        self.run_one(self.oc, seed=2)
        self.run_one(self.oc, seed=1, difficulty='hard')
        self.assertEqual(len(self.board(seed=1).data['rows']), 1)
        self.assertEqual(len(self.board(seed=2).data['rows']), 1)
        self.assertEqual(len(self.board(seed=1, difficulty='hard').data['rows']), 1)
        self.assertEqual(self.board(seed=3).data['rows'], [])

    def test_opted_out_user_is_hidden_from_others_but_sees_own_score(self):
        self.run_one(self.c)
        self.run_one(self.oc)
        self.other.profile.leaderboard_opt_out = True
        self.other.profile.save()
        rows = self.board().data['rows']
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]['is_self'])
        mine = self.board(self.oc).data
        self.assertEqual(mine['rows'][0]['is_self'], False)
        self.assertIsNotNone(mine['me']['composite'])
        self.assertNotIn('rank', mine['me'])

    def test_neighbours_window_around_the_caller(self):
        U = get_user_model()
        for i in range(30):
            u = U.objects.create_user(email=f'n{i}@t.com', password='Str0ng-Test-Pass!42')
            SimulationRunRank.objects.create(user=u, scenario='marketing_budget_v2', seed=7,
                                             difficulty='standard', composite=1 - i / 100)
        SimulationRunRank.objects.create(user=self.user, scenario='marketing_budget_v2', seed=7,
                                         difficulty='standard', composite=0.805)  # rank 21
        data = self.board().data
        ranks = [r['rank'] for r in data['rows']]
        self.assertEqual(data['me']['rank'], 21)
        self.assertEqual(ranks, list(range(1, 11)) + list(range(16, 27)))

    def test_rewound_run_is_not_ranked(self):
        with override_settings(SIM_REWIND_ENABLED=True):
            sid = self.create()
            self.c.post(self.url(sid, 'advance/'), {'ticks': 3}, format='json')
            bid = self.c.post(self.url(sid, 'rewind/'), {'tick': 2}, format='json').data['session_id']
        self.c.post(self.url(bid, 'finish/'), {}, format='json')
        self.assertEqual(SimulationRunRank.objects.count(), 0)

    def test_bad_query_is_400(self):
        for q in ({'scenario': 'nope', 'seed': 1}, {'scenario': 'marketing_budget_v2', 'seed': 'x'},
                  {'scenario': 'marketing_budget_v2', 'seed': 1, 'difficulty': 'insane'}):
            self.assertEqual(self.c.get(LB, q).status_code, 400, q)

    def test_bad_difficulty_on_create_is_400(self):
        r = self.c.post(BASE, {'scenario': 'marketing_budget_v2', 'difficulty': 'insane'}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertEqual(SimulationSession.objects.count(), 0)

    def test_anonymous_is_refused(self):
        self.assertIn(APIClient().get(LB).status_code, (401, 403))
        self.assertIn(APIClient().get(DAILY).status_code, (401, 403))


@override_settings(SIM_DAILY_ENABLED=True)
class DailyTests(V2Base):
    def test_same_seed_for_everyone_and_stable_across_calls(self):
        a, b = self.c.get(DAILY).data, self.oc.get(DAILY).data
        self.assertEqual({k: a[k] for k in ('date', 'scenario', 'seed', 'difficulty')},
                         {k: b[k] for k in ('date', 'scenario', 'seed', 'difficulty')})
        self.assertEqual(self.c.get(DAILY).data['seed'], a['seed'])
        self.assertEqual(DailyChallenge.objects.count(), 1)
        self.assertIsNone(a['best'])

    def test_pick_is_deterministic_per_date_and_idempotent(self):
        d = datetime.date(2026, 12, 7)
        first = daily.pick(d)
        DailyChallenge.objects.all().delete()
        again = daily.pick(d)
        self.assertEqual((first.scenario, first.seed), (again.scenario, again.seed))
        self.assertEqual(daily.pick(d).pk, again.pk)
        self.assertNotEqual(daily.pick(datetime.date(2026, 12, 8)).seed, again.seed)

    def test_command(self):
        out = StringIO()
        call_command('pick_daily_challenge', '--date', '2026-12-07', stdout=out)
        call_command('pick_daily_challenge', '--date', '2026-12-07', stdout=out)
        self.assertEqual(DailyChallenge.objects.filter(date=datetime.date(2026, 12, 7)).count(), 1)
        self.assertIn('marketing_budget_v2', out.getvalue())

    def test_best_shows_after_a_run(self):
        d = self.c.get(DAILY).data
        sid = self.c.post(BASE, {'scenario': d['scenario'], 'seed': d['seed'], 'difficulty': d['difficulty']},
                          format='json').data['session_id']
        self.c.post(self.url(sid, 'finish/'), {}, format='json')
        self.assertIsNotNone(self.c.get(DAILY).data['best'])


class DailyFlagOffTests(V2Base):
    @override_settings(SIM_DAILY_ENABLED=False)
    def test_flag_off_is_404_and_nothing_is_written(self):
        self.assertEqual(self.c.get(DAILY).status_code, 404)
        self.assertEqual(self.c.get(LB, {'scenario': 'marketing_budget_v2', 'seed': 1}).status_code, 404)
        sid = self.create()
        self.assertEqual(self.c.post(self.url(sid, 'finish/'), {}, format='json').status_code, 200)
        self.assertEqual(SimulationRunRank.objects.count(), 0)
        self.assertEqual(DailyChallenge.objects.count(), 0)

    def test_default_is_off(self):
        self.assertEqual(self.c.get(DAILY).status_code, 404)
