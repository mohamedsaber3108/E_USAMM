"""Seed command for the v2 briefing, and publishing it from the admin."""
from io import StringIO

from django.contrib.admin.sites import site
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import RequestFactory, TestCase

from api.simulations.models_experience import ScenarioPresentation

SC = 'marketing_budget_v2'


def seed():
    call_command('seed_sim_v2_presentation', stdout=StringIO())


class SeedPresentationTests(TestCase):
    def test_creates_draft_en_and_ar(self):
        seed()
        rows = ScenarioPresentation.objects.filter(scenario=SC)
        self.assertEqual({r.locale for r in rows}, {'en', 'ar'})
        for r in rows:
            self.assertEqual(r.status, 'draft')
            self.assertTrue(r.briefing['title'])
            self.assertEqual(len(r.briefing['objectives']), 3)
        self.assertIsNone(ScenarioPresentation.get_published(SC, 'en'))

    def test_idempotent(self):
        seed()
        seed()
        self.assertEqual(ScenarioPresentation.objects.filter(scenario=SC).count(), 2)

    def test_never_overwrites_published(self):
        ScenarioPresentation.objects.create(
            scenario=SC, locale='en', status='published', briefing={'title': 'Owner text'})
        seed()
        en = ScenarioPresentation.objects.get(scenario=SC, locale='en')
        self.assertEqual(en.status, 'published')
        self.assertEqual(en.briefing, {'title': 'Owner text'})
        self.assertEqual(ScenarioPresentation.objects.get(scenario=SC, locale='ar').status, 'draft')

    def test_rerun_keeps_a_draft_a_draft_and_refreshes_text(self):
        ScenarioPresentation.objects.create(scenario=SC, locale='en', status='draft', briefing={'title': 'old'})
        seed()
        en = ScenarioPresentation.objects.get(scenario=SC, locale='en')
        self.assertEqual(en.status, 'draft')
        self.assertEqual(en.briefing['title'], 'Marketing budget')


class PublishActionTests(TestCase):
    def run_action(self, user):
        seed()
        ma = site._registry[ScenarioPresentation]
        req = RequestFactory().post('/')
        req.user = user
        req.session = {}
        req._messages = type('M', (), {'add': lambda *a, **k: None})()
        ma.publish_selected(req, ScenarioPresentation.objects.all())

    def test_superuser_publishes(self):
        U = get_user_model()
        self.run_action(U.objects.create_superuser(email='su@t.com', password='Str0ng-Test-Pass!42'))
        self.assertEqual(ScenarioPresentation.objects.filter(status='published').count(), 2)

    def test_staff_cannot(self):
        U = get_user_model()
        self.run_action(U.objects.create_user(email='st@t.com', password='Str0ng-Test-Pass!42', is_staff=True))
        self.assertEqual(ScenarioPresentation.objects.filter(status='published').count(), 0)
