"""Seed template advisors (EN and AR) for the v2 reference scenario.

Idempotent. Creates a row only when it is missing: an existing row, edited by staff
or not, is never changed. AdvisorProfile has no draft status, so these rows are live
as soon as they exist. They are plain template rows: no AI is called to write them,
and advice at play time is a template unless SIM_V2_ADVISOR_AI_ENABLED is on.
consult_cost is time: {'ticks': n} game steps per question.
"""
from django.core.management.base import BaseCommand

from api.simulations.management.commands.seed_sim_v2_presentation import scenario_id
from api.simulations.models_experience import AdvisorProfile

ADVISORS = [
    {
        'key': 'finance',
        'name_en': 'Finance advisor',
        'name_ar': 'المستشار المالي',
        'viewpoint_en': 'Cash keeps the shop alive. Do not spend more than the shop can earn back.',
        'viewpoint_ar': 'النقد هو ما يُبقي المتجر حياً. لا تنفق أكثر مما يستطيع المتجر استرجاعه.',
        'limits_en': 'Sees money only. Does not know how customers feel about the brand.',
        'limits_ar': 'يرى المال فقط. لا يعرف شعور العملاء تجاه العلامة.',
        'consult_cost': {'ticks': 1},
    },
    {
        'key': 'marketing',
        'name_en': 'Marketing advisor',
        'name_ar': 'مستشار التسويق',
        'viewpoint_en': 'More people must hear about the shop. Steady spend builds awareness over weeks.',
        'viewpoint_ar': 'يجب أن يسمع المزيد من الناس عن المتجر. الإنفاق المستمر يبني الوعي على مدى أسابيع.',
        'limits_en': 'Cares about reach. Does not watch the cash balance.',
        'limits_ar': 'يهتم بالوصول. لا يراقب رصيد النقد.',
        'consult_cost': {'ticks': 1},
    },
    {
        'key': 'analyst',
        'name_en': 'Data analyst',
        'name_ar': 'محلل البيانات',
        'viewpoint_en': 'Look at the numbers over time, not one week. Change one thing at a time.',
        'viewpoint_ar': 'انظر إلى الأرقام عبر الزمن لا إلى أسبوع واحد. غيّر شيئاً واحداً كل مرة.',
        'limits_en': 'Describes what happened. Cannot predict surprise events.',
        'limits_ar': 'يصف ما حدث. لا يستطيع التنبؤ بالأحداث المفاجئة.',
        'consult_cost': {'ticks': 2},
    },
]


class Command(BaseCommand):
    help = 'Create template advisors for marketing_budget_v2 when missing. Never changes an existing row.'

    def handle(self, *args, **options):
        scenario = scenario_id()
        for row in ADVISORS:
            _, created = AdvisorProfile.objects.get_or_create(
                scenario=scenario, key=row['key'],
                defaults={k: v for k, v in row.items() if k != 'key'})
            self.stdout.write(f'{scenario}/{row["key"]}: {"created" if created else "exists, left alone"}')
