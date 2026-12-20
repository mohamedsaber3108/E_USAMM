"""H5b: leave and remove, join throttle, join-code retry, rejoin and replay rules."""
from unittest import mock

from django.test import override_settings
from rest_framework.permissions import IsAuthenticated
from rest_framework.test import APIClient

from api.simulations.models import SimulationSession
from api.simulations.models_instructor import InstructorRun, InstructorRunMember
from api.simulations.models_rounds import SimulationRound
from api.simulations.tests_instructor_run import SCEN, Base, I
from api.simulations.views_instructor import JoinView


class HardeningBase(Base):
    def join(self, user, code, sid):
        return self.client_for(user).post(I + 'join/', {'code': code, 'session_id': sid}, format='json')

    def joined(self, user=None):
        user = user or self.l1
        run = self.make_run()
        sid = self.learner_session(self.client_for(user))
        self.assertEqual(self.join(user, run['join_code'], sid).status_code, 201)
        return run, sid


class LeaveAndRemoveTests(HardeningBase):
    def test_learner_leaves_own_membership_only(self):
        run, _ = self.joined()
        url = I + f'runs/{run["run_id"]}/leave/'
        self.assertEqual(self.client_for(self.l2).post(url).status_code, 404)  # not a member
        self.assertEqual(InstructorRunMember.objects.count(), 1)
        self.assertEqual(self.client_for(self.l1).post(url).status_code, 204)
        self.assertEqual(InstructorRunMember.objects.count(), 0)
        self.assertEqual(self.client_for(self.l1).post(url).status_code, 404)

    def test_leave_needs_sign_in_and_flags(self):
        run, _ = self.joined()
        url = I + f'runs/{run["run_id"]}/leave/'
        self.assertIn(APIClient().post(url).status_code, (401, 403))
        with override_settings(SIM_V3_KINDS_ENABLED=False):
            self.assertEqual(self.client_for(self.l1).post(url).status_code, 404)
        with override_settings(SIM_ENGINE_V2_ENABLED=False):
            self.assertEqual(self.client_for(self.l1).post(url).status_code, 404)
        self.assertEqual(InstructorRunMember.objects.count(), 1)

    def test_instructor_removes_a_member(self):
        run, _ = self.joined()
        mid = self.t.get(I + f'runs/{run["run_id"]}/dashboard/').data['learners'][0]['member_id']
        url = I + f'runs/{run["run_id"]}/members/{mid}/remove/'
        self.assertEqual(self.client_for(self.l1).post(url).status_code, 403)  # learner
        self.assertEqual(self.client_for(self.teacher2).post(url).status_code, 404)  # other instructor
        self.assertEqual(InstructorRunMember.objects.count(), 1)
        self.assertEqual(self.t.post(url + 'x').status_code, 404)
        self.assertEqual(self.t.post(url).status_code, 204)
        self.assertEqual(InstructorRunMember.objects.count(), 0)
        self.assertEqual(self.t.post(url).status_code, 404)

    def test_remove_cannot_reach_another_runs_member(self):
        run, _ = self.joined()
        other = self.make_run()
        mid = InstructorRunMember.objects.get().pk
        url = I + f'runs/{other["run_id"]}/members/{mid}/remove/'
        self.assertEqual(self.t.post(url).status_code, 404)
        self.assertEqual(InstructorRunMember.objects.count(), 1)
        self.assertNotEqual(run['run_id'], other['run_id'])

    def test_remove_anonymous_and_flags(self):
        run, _ = self.joined()
        mid = InstructorRunMember.objects.get().pk
        url = I + f'runs/{run["run_id"]}/members/{mid}/remove/'
        self.assertIn(APIClient().post(url).status_code, (401, 403))
        with override_settings(SIM_V3_KINDS_ENABLED=False):
            self.assertEqual(self.t.post(url).status_code, 404)
        self.assertEqual(InstructorRunMember.objects.count(), 1)


class JoinThrottleAndPermissionTests(HardeningBase):
    def test_join_view_names_its_permission(self):
        self.assertEqual(JoinView.permission_classes, [IsAuthenticated])

    @override_settings(SIM_INSTRUCTOR_JOIN_THROTTLE_RATE='2/min')
    def test_join_is_throttled_per_user(self):
        c = self.client_for(self.l1)
        body = {'code': 'WRONG123', 'session_id': 1}
        self.assertEqual(c.post(I + 'join/', body, format='json').status_code, 404)
        self.assertEqual(c.post(I + 'join/', body, format='json').status_code, 404)
        self.assertEqual(c.post(I + 'join/', body, format='json').status_code, 429)
        # another user has their own counter
        self.assertEqual(self.client_for(self.l2).post(I + 'join/', body, format='json').status_code, 404)

    def test_default_join_rate_is_ten_a_minute(self):
        c = self.client_for(self.l1)
        codes = [c.post(I + 'join/', {'code': 'WRONG123', 'session_id': 1}, format='json').status_code
                 for _ in range(11)]
        self.assertEqual(codes[:10], [404] * 10)
        self.assertEqual(codes[10], 429)

    @override_settings(SIM_INSTRUCTOR_JOIN_THROTTLE_RATE='1/min')
    def test_join_throttle_does_not_touch_other_routes(self):
        for _ in range(3):
            self.assertEqual(self.t.get(I + 'runs/').status_code, 200)


class JoinCodeRetryTests(HardeningBase):
    def test_code_clash_is_retried_not_a_500(self):
        first = self.make_run()
        fresh = 'ZZZZ2345'
        with mock.patch('api.simulations.views_instructor.ins.new_join_code',
                        side_effect=[first['join_code'], first['join_code'], fresh]):
            r = self.t.post(I + 'runs/', {'scenario': SCEN}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.data['join_code'], fresh)
        self.assertEqual(InstructorRun.objects.count(), 2)

    def test_code_clash_every_time_is_503_not_500(self):
        first = self.make_run()
        with mock.patch('api.simulations.views_instructor.ins.new_join_code', return_value=first['join_code']):
            r = self.t.post(I + 'runs/', {'scenario': SCEN}, format='json')
        self.assertEqual(r.status_code, 503)
        self.assertEqual(InstructorRun.objects.count(), 1)

    def test_open_run_cap_still_holds(self):
        with mock.patch('api.simulations.experience.instructor.MAX_OPEN_RUNS', 1):
            self.make_run()
            self.assertEqual(self.t.post(I + 'runs/', {'scenario': SCEN}, format='json').status_code, 409)


class RejoinAndReplayTests(HardeningBase):
    def test_rejoin_with_another_session_is_409(self):
        run, sid = self.joined()
        sid2 = self.learner_session(self.client_for(self.l1))
        self.assertNotEqual(sid, sid2)
        r = self.join(self.l1, run['join_code'], sid2)
        self.assertEqual(r.status_code, 409)
        self.assertEqual(InstructorRunMember.objects.get().session_id, sid)
        self.assertEqual(self.join(self.l1, run['join_code'], sid).status_code, 200)  # same session: fine

    def test_leave_then_join_with_another_session_works(self):
        run, _ = self.joined()
        sid2 = self.learner_session(self.client_for(self.l1))
        self.client_for(self.l1).post(I + f'runs/{run["run_id"]}/leave/')
        self.assertEqual(self.join(self.l1, run['join_code'], sid2).status_code, 201)
        self.assertEqual(InstructorRunMember.objects.get().session_id, sid2)

    def test_scored_round_played_before_join_does_not_count(self):
        run = self.make_run()
        sid = self.learner_session(self.client_for(self.l1))
        s = SimulationSession.objects.get(pk=sid)
        SimulationRound.objects.create(session=s, number=2, kind='scored', status='closed', seed=1, score=90.0,
                                       actions=[{'approach': 'pressure'}])
        self.assertEqual(self.join(self.l1, run['join_code'], sid).status_code, 201)
        d = self.t.get(I + f'runs/{run["run_id"]}/dashboard/').data
        self.assertEqual(d['with_scored_result'], 0)
        self.assertEqual(d['strategy_counts']['pressure'], 0)
        self.assertEqual(d['learners'][0]['best_score'], None)
        SimulationRound.objects.create(session=s, number=3, kind='scored', status='closed', seed=2, score=55.0,
                                       actions=[{'approach': 'listen'}])
        d = self.t.get(I + f'runs/{run["run_id"]}/dashboard/').data
        self.assertEqual(d['with_scored_result'], 1)
        self.assertEqual(d['learners'][0]['best_score'], 55.0)
        self.assertEqual(d['score_distribution']['40-69'], 1)


class RoutePermissionRuleTests(HardeningBase):
    def test_every_instructor_route_refuses_anonymous_get_and_post(self):
        urls = [I + 'runs/', I + 'runs/1/dashboard/', I + 'runs/1/leave/', I + 'runs/1/members/1/remove/',
                I + 'join/', I + f'teaching-notes/{SCEN}/']
        for u in urls:
            for method in ('get', 'post'):
                self.assertIn(getattr(APIClient(), method)(u).status_code, (401, 403, 405), (method, u))
        for u in urls:
            self.assertIn(APIClient().post(u).status_code, (401, 403), u)
