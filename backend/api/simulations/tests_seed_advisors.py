"""Seed command for the v2 advisors, and the panel feed it unlocks."""
from django.core.management import call_command
from django.test import override_settings

from api.simulations.models_experience import AdvisorProfile
from api.simulations.tests_views_v2 import V2Base


class SeedAdvisorsTests(V2Base):
    def seed(self):
        call_command('seed_sim_v2_advisors', verbosity=0)

    def test_creates_rows_for_the_reference_scenario(self):
        self.seed()
        rows = AdvisorProfile.objects.filter(scenario='marketing_budget_v2')
        self.assertEqual(sorted(r.key for r in rows), ['analyst', 'finance', 'marketing'])
        for r in rows:
            self.assertTrue(r.name_en and r.name_ar and r.viewpoint_en and r.viewpoint_ar)
            self.assertTrue(r.limits_en and r.limits_ar)
            self.assertIsInstance(r.consult_cost['ticks'], int)

    def test_twice_gives_the_same_rows(self):
        self.seed()
        first = list(AdvisorProfile.objects.order_by('pk').values())
        self.seed()
        self.assertEqual(list(AdvisorProfile.objects.order_by('pk').values()), first)

    def test_never_overwrites_a_staff_edit(self):
        self.seed()
        AdvisorProfile.objects.filter(key='finance').update(name_en='Edited by staff', consult_cost={'ticks': 0})
        self.seed()
        row = AdvisorProfile.objects.get(key='finance')
        self.assertEqual((row.name_en, row.consult_cost), ('Edited by staff', {'ticks': 0}))

    @override_settings(SIM_V2_ADVISOR_LIMIT=3)
    def test_panel_feed_shows_advisors_once_seeded_and_a_consult_works(self):
        sid = self.create()
        self.assertEqual(self.c.get(self.url(sid, 'advisors/')).data['advisors'], [])
        self.seed()
        r = self.c.get(self.url(sid, 'advisors/?lang=ar'))
        self.assertEqual(len(r.data['advisors']), 3)
        self.assertEqual(r.data['remaining'], 3)
        c = self.c.post(self.url(sid, 'consult/'), {'consult_id': 'k1', 'advisor': 'finance'}, format='json')
        self.assertEqual(c.status_code, 201, c.content)
        self.assertEqual(c.data['consult']['source'], 'template')
        self.assertEqual(c.data['tick'], 1)
