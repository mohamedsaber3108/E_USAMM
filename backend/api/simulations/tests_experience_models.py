"""P05 T2: ScenarioPresentation and AdvisorProfile."""
from django.contrib import admin
from django.db import IntegrityError, transaction
from django.test import RequestFactory, TestCase

from .models_experience import AdvisorProfile, ScenarioPresentation

SC = 'marketing_budget_v2'
BRIEF = {'role': 'Marketing lead', 'context': 'Q3', 'objectives': ['grow'],
         'constraints': ['budget'], 'success_criteria': ['ROI > 1'], 'tools': ['levers']}


class PresentationTests(TestCase):
    def test_default_status_is_draft(self):
        p = ScenarioPresentation.objects.create(scenario=SC, locale='en', briefing=BRIEF)
        self.assertEqual(p.status, 'draft')
        self.assertFalse(p.is_tutorial)

    def test_unique_scenario_locale(self):
        ScenarioPresentation.objects.create(scenario=SC, locale='en')
        with self.assertRaises(IntegrityError), transaction.atomic():
            ScenarioPresentation.objects.create(scenario=SC, locale='en')

    def test_neighbours_of_the_unique_key_are_allowed(self):
        ScenarioPresentation.objects.create(scenario=SC, locale='en')
        ScenarioPresentation.objects.create(scenario=SC, locale='ar')
        ScenarioPresentation.objects.create(scenario='other_v2', locale='en')
        self.assertEqual(ScenarioPresentation.objects.count(), 3)

    def test_draft_is_never_served(self):
        ScenarioPresentation.objects.create(scenario=SC, locale='en', briefing=BRIEF)
        self.assertIsNone(ScenarioPresentation.get_published(SC, 'en'))
        self.assertEqual(ScenarioPresentation.objects.published().count(), 0)

    def test_published_is_served_only_for_its_own_locale_and_scenario(self):
        ScenarioPresentation.objects.create(
            scenario=SC, locale='en', briefing=BRIEF, status='published')
        ScenarioPresentation.objects.create(scenario=SC, locale='ar', briefing=BRIEF)
        self.assertEqual(ScenarioPresentation.get_published(SC, 'en').briefing, BRIEF)
        self.assertIsNone(ScenarioPresentation.get_published(SC, 'ar'))  # draft sibling
        self.assertIsNone(ScenarioPresentation.get_published(SC, 'fr'))  # unknown locale
        self.assertIsNone(ScenarioPresentation.get_published('nope', 'en'))  # unknown scenario
        self.assertIsNone(ScenarioPresentation.get_published('', ''))  # empty input
        self.assertEqual(list(ScenarioPresentation.objects.published().values_list('locale', flat=True)), ['en'])

    def test_unpublishing_hides_again(self):
        p = ScenarioPresentation.objects.create(scenario=SC, locale='en', status='published')
        self.assertIsNotNone(ScenarioPresentation.get_published(SC, 'en'))
        p.status = 'draft'
        p.save()
        self.assertIsNone(ScenarioPresentation.get_published(SC, 'en'))

    def test_arabic_text_and_labels_round_trip(self):
        brief = dict(BRIEF, role='مدير التسويق')
        labels = {'beginner': 'مبتدئ', 'advanced': 'متقدم'}
        p = ScenarioPresentation.objects.create(
            scenario=SC, locale='ar', briefing=brief, difficulty_labels=labels, is_tutorial=True)
        p.refresh_from_db()
        self.assertEqual(p.briefing['role'], 'مدير التسويق')
        self.assertEqual(p.difficulty_labels, labels)
        self.assertTrue(p.is_tutorial)


class AdvisorTests(TestCase):
    def make(self, **kw):
        data = dict(scenario=SC, key='cfo', name_en='CFO', name_ar='المدير المالي',
                    viewpoint_en='Cost first', viewpoint_ar='التكلفة أولا',
                    limits_en='Knows no market data', limits_ar='لا يعرف السوق',
                    consult_cost={'time': 1, 'budget': 500})
        data.update(kw)
        return AdvisorProfile.objects.create(**data)

    def test_en_and_ar_fields_round_trip(self):
        a = self.make()
        a.refresh_from_db()
        self.assertEqual(a.name_ar, 'المدير المالي')
        self.assertEqual(a.limits_ar, 'لا يعرف السوق')
        self.assertEqual(a.consult_cost, {'time': 1, 'budget': 500})

    def test_unique_scenario_key(self):
        self.make()
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.make()
        self.make(key='cmo')
        self.make(scenario='other_v2')
        self.assertEqual(AdvisorProfile.objects.count(), 3)

    def test_optional_text_may_be_empty(self):
        a = self.make(viewpoint_en='', limits_ar='', consult_cost={})
        self.assertEqual(a.consult_cost, {})


class AdminReadOnlyTests(TestCase):
    def test_no_add_change_delete(self):
        req = RequestFactory().get('/')
        for model in (ScenarioPresentation, AdvisorProfile):
            ma = admin.site._registry[model]
            self.assertFalse(ma.has_add_permission(req))
            self.assertFalse(ma.has_change_permission(req))
            self.assertFalse(ma.has_delete_permission(req))
