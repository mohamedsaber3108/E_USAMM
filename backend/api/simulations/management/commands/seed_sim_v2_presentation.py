"""Seed a DRAFT briefing (EN and AR) for the v2 reference scenario.

Idempotent. Never changes a row that is already published. Rows are always
created as draft: the owner publishes them in the admin.
"""
from pathlib import Path

from django.core.management.base import BaseCommand

from api.simulations.models_experience import ScenarioPresentation

SPEC = Path(__file__).resolve().parents[2] / 'engine' / 'fixtures' / 'marketing_budget_v2.json'

BRIEFINGS = {
    'en': {
        'title': 'Marketing budget',
        'context': 'Goal: reach 2,400 customers in 30 weeks without running out of cash. You start with 100 customers and 10,000 in cash.',
        'role': 'You are the marketing lead of a small online shop.',
        'objectives': [
            'Set the weekly marketing spend (0 to 5,000) and watch what it does to your customers and sales.',
            'Keep cash above zero in every week.',
            'Adjust your plan when the results surprise you.',
        ],
    },
    'ar': {
        'title': 'ميزانية التسويق',
        'context': 'الهدف: الوصول إلى 2400 عميل خلال 30 أسبوعًا دون أن ينفد النقد. تبدأ بـ 100 عميل و10000 في النقد.',
        'role': 'أنت مسؤول التسويق في متجر إلكتروني صغير.',
        'objectives': [
            'حدد الإنفاق التسويقي الأسبوعي (من 0 إلى 5000) وراقب أثره على عملائك ومبيعاتك.',
            'أبقِ النقد فوق الصفر في كل أسبوع.',
            'عدّل خطتك عندما تفاجئك النتائج.',
        ],
    },
}


def scenario_id():
    """The scenario id is the fixture file name, the same id views_v2 SCENARIOS uses."""
    return SPEC.stem


class Command(BaseCommand):
    help = 'Seed draft EN/AR briefing rows for marketing_budget_v2. Never touches published rows.'

    def handle(self, *args, **options):
        scenario = scenario_id()
        for locale, briefing in BRIEFINGS.items():
            row = ScenarioPresentation.objects.filter(scenario=scenario, locale=locale).first()
            if row is not None and row.status == ScenarioPresentation.STATUS_PUBLISHED:
                self.stdout.write(f'{scenario}/{locale}: published, left alone')
                continue
            ScenarioPresentation.objects.update_or_create(
                scenario=scenario, locale=locale,
                defaults={'briefing': briefing, 'status': ScenarioPresentation.STATUS_DRAFT})
            self.stdout.write(f'{scenario}/{locale}: draft saved')
