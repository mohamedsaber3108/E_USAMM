"""Backfill endings for ALL SimulationTemplate rows that have empty endings.

Generates 3 standard endings per template (excellent, pass, needs_improvement)
with bilingual EN/AR content based on the template's title and domain.
Idempotent: skips templates that already have endings.
"""
from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate


DOMAIN_CONTEXT = {
    'cybersecurity': {'en': 'cybersecurity challenge', 'ar': 'تحدي الأمن السيبراني'},
    'ai-ml': {'en': 'AI/ML scenario', 'ar': 'سيناريو الذكاء الاصطناعي'},
    'marketing': {'en': 'marketing campaign', 'ar': 'الحملة التسويقية'},
    'data-analysis': {'en': 'data analysis project', 'ar': 'مشروع تحليل البيانات'},
    'entrepreneurship': {'en': 'entrepreneurship venture', 'ar': 'المشروع الريادي'},
    'product-management': {'en': 'product management challenge', 'ar': 'تحدي إدارة المنتج'},
    'soft-skills': {'en': 'leadership and communication challenge', 'ar': 'تحدي القيادة والتواصل'},
    'freelancing': {'en': 'freelancing scenario', 'ar': 'سيناريو العمل الحر'},
    'business-strategy': {'en': 'business strategy case', 'ar': 'حالة استراتيجية الأعمال'},
    'ui-ux-design': {'en': 'design challenge', 'ar': 'تحدي التصميم'},
    'diverse': {'en': 'professional scenario', 'ar': 'السيناريو المهني'},
}


def _get_domain_key(template):
    domain = getattr(template, 'domain', None)
    if domain:
        name = domain.slug if hasattr(domain, 'slug') else str(domain)
        for key in DOMAIN_CONTEXT:
            if key in name.lower():
                return key
    slug = template.slug or ''
    for key in DOMAIN_CONTEXT:
        if key in slug:
            return key
    return 'diverse'


def _build_endings(template):
    dk = _get_domain_key(template)
    ctx = DOMAIN_CONTEXT.get(dk, DOMAIN_CONTEXT['diverse'])
    name_en = template.name or template.slug.replace('-', ' ').title()
    name_ar = template.name_ar or name_en

    return [
        {
            'id': 'excellent_outcome',
            'title': 'Outstanding Performance',
            'title_ar': 'أداء متميز',
            'grade': 'excellent',
            'narrative': (
                f'Exceptional work on the {name_en} {ctx["en"]}. '
                f'You demonstrated strategic thinking, made well-reasoned decisions at every stage, '
                f'and achieved results that exceeded expectations. Your approach showed mastery of '
                f'the core concepts and an ability to navigate complex trade-offs effectively. '
                f'This level of performance sets a benchmark for future challenges.'
            ),
            'narrative_ar': (
                f'عمل استثنائي في {ctx["ar"]} {name_ar}. '
                f'أظهرت تفكيراً استراتيجياً واتخذت قرارات مدروسة في كل مرحلة، '
                f'وحققت نتائج فاقت التوقعات. أظهر نهجك إتقاناً للمفاهيم الأساسية '
                f'وقدرة على التعامل مع المقايضات المعقدة بفعالية. '
                f'هذا المستوى من الأداء يضع معياراً للتحديات المستقبلية.'
            ),
            'conditions': {'min_score': 85, 'default': False},
            'xp_multiplier': 1.2,
        },
        {
            'id': 'solid_outcome',
            'title': 'Solid Completion',
            'title_ar': 'إتمام جيد',
            'grade': 'pass',
            'narrative': (
                f'Good work completing the {name_en} {ctx["en"]}. '
                f'You made reasonable decisions throughout and demonstrated a solid understanding '
                f'of the key principles. While there were moments where alternative approaches '
                f'might have yielded better results, your overall performance shows competence '
                f'and readiness to tackle more advanced challenges.'
            ),
            'narrative_ar': (
                f'عمل جيد في إتمام {ctx["ar"]} {name_ar}. '
                f'اتخذت قرارات معقولة طوال الوقت وأظهرت فهماً جيداً للمبادئ الأساسية. '
                f'رغم وجود لحظات كان من الممكن فيها أن تؤدي أساليب بديلة لنتائج أفضل، '
                f'إلا أن أداءك العام يُظهر كفاءة واستعداداً لمواجهة تحديات أكثر تقدماً.'
            ),
            'conditions': {'min_score': 60, 'default': False},
            'xp_multiplier': 1.0,
        },
        {
            'id': 'learning_outcome',
            'title': 'Learning Opportunity',
            'title_ar': 'فرصة للتعلم',
            'grade': 'needs_improvement',
            'narrative': (
                f'The {name_en} {ctx["en"]} presented significant challenges. '
                f'Some decisions did not lead to optimal outcomes, and there are key areas '
                f'where deeper understanding would improve future performance. Review the '
                f'feedback from each phase to identify specific areas for improvement. '
                f'Consider retrying the simulation to apply what you have learned.'
            ),
            'narrative_ar': (
                f'قدّم {ctx["ar"]} {name_ar} تحديات كبيرة. '
                f'بعض القرارات لم تؤدِ لنتائج مثالية، وهناك مجالات رئيسية '
                f'حيث سيحسّن الفهم الأعمق الأداء المستقبلي. راجع الملاحظات من كل '
                f'مرحلة لتحديد مجالات التحسين المحددة. '
                f'فكّر في إعادة المحاكاة لتطبيق ما تعلمته.'
            ),
            'conditions': {'min_score': 0, 'default': True},
            'xp_multiplier': 0.8,
        },
    ]


class Command(BaseCommand):
    help = 'Backfill endings for all SimulationTemplate rows with empty endings'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')
        parser.add_argument('--force', action='store_true', help='Overwrite existing endings')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        force = options['force']

        templates = SimulationTemplate.objects.all()
        updated = 0
        skipped = 0

        for template in templates:
            if template.endings and not force:
                self.stdout.write(f'  "{template.slug}" already has {len(template.endings)} endings — skipping')
                skipped += 1
                continue

            endings = _build_endings(template)

            if dry_run:
                self.stdout.write(f'  [DRY RUN] Would set 3 endings on "{template.slug}"')
                updated += 1
                continue

            template.endings = endings
            template.save(update_fields=['endings'])
            self.stdout.write(self.style.SUCCESS(f'  Set 3 endings on "{template.slug}"'))
            updated += 1

        self.stdout.write(self.style.SUCCESS(
            f'\nDone. updated={updated} skipped={skipped}'
        ))
