"""P05 T11: debrief read API (and the reflection note used by T12)."""
from api.simulations.models import CompetencyEvidence
from api.simulations.models_experience import AdvisorProfile
from api.simulations.tests_views_v2 import V2Base, act
from django.test import override_settings


class DebriefTests(V2Base):
    def finished(self, seed=7, advance=12):
        sid = self.create(seed=seed)
        self.c.post(self.url(sid, 'actions/'), act('a1', 1500), format='json')
        self.c.post(self.url(sid, 'advance/'), {'ticks': advance}, format='json')
        self.assertEqual(self.c.post(self.url(sid, 'finish/'), {}, format='json').status_code, 200)
        return sid

    def test_not_finished_is_409(self):
        sid = self.create()
        self.assertEqual(self.c.get(self.url(sid, 'debrief/')).status_code, 409)

    def test_owner_only(self):
        sid = self.finished()
        self.assertEqual(self.oc.get(self.url(sid, 'debrief/')).status_code, 404)
        self.assertEqual(self.c.get(self.url(sid, 'debrief/')).status_code, 200)

    def test_content_matches_stored_data(self):
        sid = self.finished()
        d = self.c.get(self.url(sid, 'debrief/')).data
        self.assertEqual(d['ticks_played'], 12)
        self.assertEqual([r['kind'] for r in d['timeline']], ['decision'])
        self.assertEqual(d['timeline'][0]['value'], 1500.0)
        self.assertEqual(d['kpis']['start']['spend'], 500)
        self.assertEqual(d['kpis']['end']['spend'], 1500)
        self.assertEqual(d['expert'], {'available': False})
        self.assertEqual(len(d['evidence']), CompetencyEvidence.objects.filter(assessment__session_id=sid).count())
        self.assertTrue(all(isinstance(e['tick'], int) for e in d['evidence']))
        self.assertEqual(set(d['competencies']), {'data_driven_decisions', 'adaptability',
                                                  'financial_management', 'risk_awareness'})

    @override_settings(SIM_V2_ADVISOR_LIMIT=2)
    def test_consults_are_in_the_timeline(self):
        AdvisorProfile.objects.create(scenario='marketing_budget_v2', key='cfo', name_en='CFO', name_ar='م',
                                      consult_cost={'ticks': 1})
        sid = self.create()
        self.c.post(self.url(sid, 'consult/'), {'consult_id': 'c1', 'advisor': 'cfo'}, format='json')
        self.c.post(self.url(sid, 'finish/'), {}, format='json')
        d = self.c.get(self.url(sid, 'debrief/')).data
        self.assertEqual([r['kind'] for r in d['timeline']], ['consult'])

    def test_attempts_list_own_finished_runs_only(self):
        a = self.finished(seed=1)
        b = self.finished(seed=2, advance=5)
        other = self.create(client=self.oc)
        self.oc.post(self.url(other, 'finish/'), {}, format='json')
        d = self.c.get(self.url(b, 'debrief/')).data
        self.assertEqual({x['session_id'] for x in d['attempts']}, {a, b})
        self.assertEqual([x['session_id'] for x in d['attempts'] if x['current']], [b])

    def test_reflection_is_saved_and_returned(self):
        sid = self.finished()
        r = self.c.post(self.url(sid, 'reflection/'), {'text': ' I waited too long. '}, format='json')
        self.assertEqual(r.status_code, 200)
        d = self.c.get(self.url(sid, 'debrief/')).data
        self.assertEqual(d['reflection']['text'], 'I waited too long.')

    def test_reflection_rules(self):
        open_sid = self.create()
        self.assertEqual(self.c.post(self.url(open_sid, 'reflection/'), {'text': 'x'}, format='json').status_code, 409)
        sid = self.finished()
        for body in ({}, {'text': '  '}, {'text': 'x' * 2001}, {'text': 5}):
            self.assertEqual(self.c.post(self.url(sid, 'reflection/'), body, format='json').status_code, 400, body)
        self.assertEqual(self.oc.post(self.url(sid, 'reflection/'), {'text': 'x'}, format='json').status_code, 404)
