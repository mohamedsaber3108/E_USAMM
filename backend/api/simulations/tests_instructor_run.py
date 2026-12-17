"""H5: instructor-led run, teaching note, class dashboard."""
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.simulations.models import SimulationSession
from api.simulations.models_instructor import InstructorRun, InstructorRunMember

B = '/api/v1/simulations/sim/v2/'
I = B + 'instructor/'
SH = B + 'stakeholders/'
SCEN = 'feature_cut_alignment'
PW = 'Str0ng-Test-Pass!42'


@override_settings(SIM_ENGINE_V2_ENABLED=True, SIM_V3_KINDS_ENABLED=True)
class Base(TestCase):
    def setUp(self):
        cache.clear()
        U = get_user_model()
        grp, _ = Group.objects.get_or_create(name='Instructor')
        self.teacher = U.objects.create_user(email='ins1@t.com', password=PW)
        self.teacher.groups.add(grp)
        self.teacher2 = U.objects.create_user(email='ins2@t.com', password=PW)
        self.teacher2.groups.add(grp)
        self.l1 = U.objects.create_user(email='lr1@t.com', password=PW)
        self.l2 = U.objects.create_user(email='lr2@t.com', password=PW)
        self.t = self.client_for(self.teacher)

    def client_for(self, user):
        c = APIClient()
        c.force_authenticate(user)
        return c

    def make_run(self, client=None):
        r = (client or self.t).post(I + 'runs/', {'scenario': SCEN, 'title': 'Class A'}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        return r.data

    def learner_session(self, client):
        r = client.post(SH + 'runs/', {'scenario': SCEN, 'seed': 5}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        return r.data['session_id']


class FlagAndPermissionTests(Base):
    def urls(self):
        return [('get', I + f'teaching-notes/{SCEN}/', None), ('get', I + 'runs/', None),
                ('post', I + 'runs/', {'scenario': SCEN}), ('get', I + 'runs/1/dashboard/', None),
                ('post', I + 'runs/1/rounds/open/', {}), ('post', I + 'runs/1/rounds/close/', {}),
                ('post', I + 'runs/1/close/', {}), ('post', I + 'join/', {'code': 'ABCD2345', 'session_id': 1})]

    def call(self, client, method, url, body):
        return getattr(client, method)(url, body, format='json') if body is not None else getattr(client, method)(url)

    def test_anonymous_is_refused_even_with_flags_off_and_on(self):
        for flags in (dict(SIM_V3_KINDS_ENABLED=False), dict(SIM_V3_KINDS_ENABLED=True)):
            with override_settings(**flags):
                for m, u, b in self.urls():
                    self.assertIn(self.call(APIClient(), m, u, b).status_code, (401, 403), u)

    def test_learner_is_403_on_instructor_routes_but_not_on_join(self):
        c = self.client_for(self.l1)
        for m, u, b in self.urls():
            code = self.call(c, m, u, b).status_code
            if u.endswith('join/'):
                self.assertEqual(code, 404, u)  # unknown code, never 403
            else:
                self.assertEqual(code, 403, u)

    def test_flag_off_is_404_for_instructor_and_learner(self):
        for flags in (dict(SIM_V3_KINDS_ENABLED=False), dict(SIM_ENGINE_V2_ENABLED=False)):
            with override_settings(**flags):
                for client in (self.t, self.client_for(self.l1)):
                    for m, u, b in self.urls():
                        code = self.call(client, m, u, b).status_code
                        self.assertIn(code, (403, 404), u)
                        if client is self.t:
                            self.assertEqual(code, 404, u)
        self.assertEqual(InstructorRun.objects.count(), 0)

    def test_flag_exactly_true_only(self):
        with override_settings(SIM_V3_KINDS_ENABLED='yes'):
            self.assertEqual(self.t.get(I + 'runs/').status_code, 404)

    def test_staff_passes_role_check(self):
        U = get_user_model()
        staff = U.objects.create_user(email='st@t.com', password=PW, is_staff=True)
        self.assertEqual(self.client_for(staff).get(I + 'runs/').status_code, 200)


class RunLifecycleTests(Base):
    def test_teaching_note_en_ar(self):
        en = self.t.get(I + f'teaching-notes/{SCEN}/?lang=en').data
        ar = self.t.get(I + f'teaching-notes/{SCEN}/?lang=ar').data
        for note in (en, ar):
            self.assertTrue(note['objectives'] and note['debrief_questions'] and note['timing'])
            self.assertEqual(len(note['people']), 3)
        self.assertNotEqual(en['title'], ar['title'])
        self.assertEqual(self.t.get(I + f'teaching-notes/{SCEN}/?lang=en').data, en)  # same every time
        self.assertEqual(self.t.get(I + 'teaching-notes/nope/').status_code, 400)

    def test_create_validates_and_lists_only_mine(self):
        self.assertEqual(self.t.post(I + 'runs/', {'scenario': 'nope'}, format='json').status_code, 400)
        self.assertEqual(self.t.post(I + 'runs/', {'scenario': SCEN, 'title': '<b>x'}, format='json').status_code, 400)
        run = self.make_run()
        self.assertEqual(len(run['join_code']), 8)
        self.assertEqual(len(self.t.get(I + 'runs/').data['runs']), 1)
        self.assertEqual(self.client_for(self.teacher2).get(I + 'runs/').data['runs'], [])

    def test_another_instructor_gets_404(self):
        run = self.make_run()
        o = self.client_for(self.teacher2)
        for url in (f'runs/{run["run_id"]}/dashboard/',):
            self.assertEqual(o.get(I + url).status_code, 404)
        for url in ('rounds/open/', 'rounds/close/', 'close/'):
            self.assertEqual(o.post(I + f'runs/{run["run_id"]}/{url}', {}, format='json').status_code, 404)

    def test_rounds_open_close_and_limit(self):
        rid = self.make_run()['run_id']
        r = self.t.post(I + f'runs/{rid}/rounds/open/', {}, format='json')
        self.assertEqual((r.data['round_number'], r.data['round_state']), (1, 'open'))
        again = self.t.post(I + f'runs/{rid}/rounds/open/', {}, format='json')
        self.assertEqual(again.data['round_number'], 1)  # idempotent
        self.assertEqual(self.t.post(I + f'runs/{rid}/rounds/close/', {}, format='json').data['round_state'], 'closed')
        for _ in range(2):
            self.t.post(I + f'runs/{rid}/rounds/open/', {}, format='json')
            self.t.post(I + f'runs/{rid}/rounds/close/', {}, format='json')
        self.assertEqual(self.t.post(I + f'runs/{rid}/rounds/open/', {}, format='json').status_code, 409)
        self.assertEqual(self.t.post(I + f'runs/{rid}/close/', {}, format='json').data['status'], 'closed')
        self.assertEqual(self.t.post(I + f'runs/{rid}/rounds/open/', {}, format='json').status_code, 409)


class JoinAndDashboardTests(Base):
    def join(self, user, code, sid):
        return self.client_for(user).post(I + 'join/', {'code': code, 'session_id': sid}, format='json')

    def test_join_checks_owner_scenario_and_status(self):
        run = self.make_run()
        sid = self.learner_session(self.client_for(self.l1))
        self.assertEqual(self.join(self.l2, run['join_code'], sid).status_code, 404)  # not my session
        self.assertEqual(self.join(self.l1, 'WRONG123', sid).status_code, 404)
        r = self.join(self.l1, run['join_code'].lower(), sid)
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(self.join(self.l1, run['join_code'], sid).status_code, 200)  # idempotent
        self.assertEqual(InstructorRunMember.objects.count(), 1)
        self.t.post(I + f'runs/{run["run_id"]}/close/', {}, format='json')
        sid2 = self.learner_session(self.client_for(self.l2))
        self.assertEqual(self.join(self.l2, run['join_code'], sid2).status_code, 404)  # closed

    def test_dashboard_has_no_personal_data(self):
        run = self.make_run()
        sid = self.learner_session(self.client_for(self.l1))
        self.join(self.l1, run['join_code'], sid)
        self.t.post(I + f'runs/{run["run_id"]}/rounds/open/', {}, format='json')
        s = SimulationSession.objects.get(pk=sid)
        from api.simulations.models_rounds import SimulationRound
        SimulationRound.objects.filter(session=s).update(status='closed')
        SimulationRound.objects.create(session=s, number=2, kind='scored', status='closed', seed=1, score=82.0,
                                       actions=[{'approach': 'listen'}, {'approach': 'pressure'}])
        d = self.t.get(I + f'runs/{run["run_id"]}/dashboard/').data
        self.assertEqual((d['members'], d['with_scored_result']), (1, 1))
        self.assertEqual(d['score_distribution']['70-100'], 1)
        self.assertEqual(d['strategy_counts']['listen'], 1)
        self.assertEqual(d['learners'][0]['label'], 'Learner 1')
        self.assertNotIn('lr1', str(d))
        self.assertEqual(set(d['learners'][0]), {'label', 'member_id', 'closed_rounds', 'best_score'})
