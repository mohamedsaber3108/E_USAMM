"""P05 T10: rewind and branch."""
from django.test import override_settings
from rest_framework.test import APIClient

from api.simulations.engine.snapshots import load_snapshot
from api.simulations.experience.rewind import MAX_BRANCHES
from api.simulations.models import SimulationSession, SimulationTickSnapshot
from api.simulations.tests_views_v2 import V2Base, act


@override_settings(SIM_REWIND_ENABLED=True)
class RewindTests(V2Base):
    def played(self, seed=7):
        sid = self.create(seed=seed)
        self.c.post(self.url(sid, 'actions/'), act('a1', 1500), format='json')
        self.c.post(self.url(sid, 'advance/'), {'ticks': 5}, format='json')
        self.c.post(self.url(sid, 'actions/'), act('a2', 900), format='json')
        self.c.post(self.url(sid, 'advance/'), {'ticks': 5}, format='json')
        return sid

    def rewind(self, sid, tick, client=None):
        return (client or self.c).post(self.url(sid, 'rewind/'), {'tick': tick}, format='json')

    def test_branch_state_equals_old_state_at_that_tick(self):
        sid = self.played()
        before = SimulationSession.objects.get(pk=sid)
        r = self.rewind(sid, 5)
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.data['tick'], 5)
        self.assertEqual(r.data['parent_session'], sid)
        self.assertEqual(r.data['branch_point_tick'], 5)
        old_state, _ = load_snapshot(before, 5)
        self.assertEqual(r.data['state'], old_state)
        branch = SimulationSession.objects.get(pk=r.data['session_id'])
        self.assertEqual(branch.seed, before.seed)
        self.assertEqual([e['id'] for e in branch.decision_history], ['a1'])  # a2 was made at tick 5

    def test_old_session_is_not_changed(self):
        sid = self.played()
        before = SimulationSession.objects.get(pk=sid)
        log, env, n = before.decision_history, before.environment_state, SimulationTickSnapshot.objects.filter(session=before).count()
        self.rewind(sid, 3)
        after = SimulationSession.objects.get(pk=sid)
        self.assertEqual((after.decision_history, after.environment_state, after.status), (log, env, 'in_progress'))
        self.assertEqual(SimulationTickSnapshot.objects.filter(session=after).count(), n)

    def test_branch_can_continue_on_its_own(self):
        sid = self.played()
        bid = self.rewind(sid, 5).data['session_id']
        r = self.c.post(self.url(bid, 'advance/'), {'ticks': 2}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data['tick'], 7)
        self.assertEqual(self.c.get(self.url(sid)).data['tick'], 10)

    def test_snapshots_are_copied_up_to_the_tick(self):
        sid = self.played()
        bid = self.rewind(sid, 4).data['session_id']
        ticks = list(SimulationTickSnapshot.objects.filter(session_id=bid).values_list('tick', flat=True))
        self.assertEqual(sorted(ticks), [0, 1, 2, 3, 4])

    def test_tick_rules(self):
        sid = self.played()
        for bad in (-1, 11, 2.5, '3', True, None):
            self.assertEqual(self.rewind(sid, bad).status_code, 400, bad)
        self.assertEqual(self.rewind(sid, 0).status_code, 201)
        self.assertEqual(self.rewind(sid, 10).status_code, 201)

    def test_max_branches(self):
        sid = self.played()
        for _ in range(MAX_BRANCHES):
            self.assertEqual(self.rewind(sid, 2).status_code, 201)
        self.assertEqual(self.rewind(sid, 2).status_code, 409)

    def test_other_user_gets_404_and_nothing_is_made(self):
        sid = self.played()
        n = SimulationSession.objects.count()
        self.assertEqual(self.rewind(sid, 2, self.oc).status_code, 404)
        self.assertEqual(self.oc.get(self.url(sid, 'attempts/')).status_code, 404)
        self.assertEqual(SimulationSession.objects.count(), n)

    def test_anonymous_is_refused(self):
        sid = self.played()
        self.assertIn(self.rewind(sid, 2, APIClient()).status_code, (401, 403))

    def test_attempts_list(self):
        sid = self.played()
        bid = self.rewind(sid, 5).data['session_id']
        parent = self.c.get(self.url(sid, 'attempts/')).data
        self.assertIsNone(parent['parent'])
        self.assertEqual([b['session_id'] for b in parent['branches']], [bid])
        child = self.c.get(self.url(bid, 'attempts/')).data
        self.assertEqual(child['parent']['session_id'], sid)
        self.assertEqual(child['branches'], [])

    def test_finished_session_can_be_rewound(self):
        sid = self.played()
        self.c.post(self.url(sid, 'finish/'), {}, format='json')
        r = self.rewind(sid, 5)
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data['status'], 'in_progress')


class RewindFlagOffTests(V2Base):
    @override_settings(SIM_REWIND_ENABLED=False)
    def test_flag_off_is_404_and_nothing_is_made(self):
        sid = self.create()
        n = SimulationSession.objects.count()
        self.assertEqual(self.c.post(self.url(sid, 'rewind/'), {'tick': 0}, format='json').status_code, 404)
        self.assertEqual(self.c.get(self.url(sid, 'attempts/')).status_code, 404)
        self.assertEqual(SimulationSession.objects.count(), n)

    def test_flag_default_is_off(self):
        sid = self.create()
        self.assertEqual(self.c.post(self.url(sid, 'rewind/'), {'tick': 0}, format='json').status_code, 404)
        # the rest of v2 still works with the switch off
        self.assertEqual(self.c.get(self.url(sid)).status_code, 200)
