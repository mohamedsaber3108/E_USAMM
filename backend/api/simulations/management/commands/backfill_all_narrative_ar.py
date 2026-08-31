"""Backfill narrative_prompt_ar on ALL SimulationPhase rows that have empty narrative_prompt_ar.

For each phase, sets narrative_prompt_ar to an Arabic instruction wrapper around the
English narrative_prompt. The AI service uses this to generate Arabic-language narratives.
Idempotent: skips phases that already have non-empty narrative_prompt_ar.
"""
from django.core.management.base import BaseCommand
from api.simulations.models import SimulationPhase


PHASE_ORDER_AR = {
    0: 'المرحلة الأولى: وصف الموقف',
    1: 'المرحلة الثانية: التحقيق والتحليل',
    2: 'المرحلة الثالثة: اتخاذ القرار',
    3: 'المرحلة الرابعة: التنفيذ',
    4: 'المرحلة الخامسة: النتائج والمراجعة',
}


def _build_ar_prompt(phase):
    title_ar = phase.title_ar or phase.title
    order_label = PHASE_ORDER_AR.get(phase.order, f'المرحلة {phase.order + 1}')
    return (
        f'{order_label} — {title_ar}\n\n'
        f'اقرأ السيناريو التالي وقدّم السرد باللغة العربية الفصحى بأسلوب مهني وجذاب. '
        f'حافظ على نفس التفاصيل والسياق الموجود في النص الأصلي:\n\n'
        f'{phase.narrative_prompt}'
    )


class Command(BaseCommand):
    help = 'Backfill narrative_prompt_ar for all SimulationPhase rows'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')
        parser.add_argument('--force', action='store_true', help='Overwrite existing narrative_prompt_ar')

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        force = options['force']

        phases = SimulationPhase.objects.select_related('template').all()
        updated = 0
        skipped = 0

        for phase in phases:
            if phase.narrative_prompt_ar and not force:
                skipped += 1
                continue

            if not phase.narrative_prompt:
                skipped += 1
                continue

            ar_prompt = _build_ar_prompt(phase)

            if dry_run:
                self.stdout.write(
                    f'  [DRY RUN] Would set narrative_prompt_ar on '
                    f'"{phase.template.slug}/{phase.phase_id}"'
                )
                updated += 1
                continue

            phase.narrative_prompt_ar = ar_prompt
            phase.save(update_fields=['narrative_prompt_ar'])
            updated += 1

        self.stdout.write(self.style.SUCCESS(
            f'\nDone. updated={updated} skipped={skipped}'
        ))
