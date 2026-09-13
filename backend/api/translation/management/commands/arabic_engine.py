"""
Management command for the unified Arabic Engine.

Bulk-translate (backfill) any supported model's missing Arabic content,
run the Arabic quality gate, and report coverage — all through the single
ArabicEngine orchestrator (api.core.engines.arabic_engine).

Usage:
    # Backfill a single model (translate everything missing Arabic)
    python manage.py arabic_engine backfill --model courses.Course
    python manage.py arabic_engine backfill --model gamification.Badge

    # Backfill ALL supported models
    python manage.py arabic_engine backfill --all

    # Preview what would be translated without calling the AI / saving
    python manage.py arabic_engine backfill --model courses.Course --dry-run

    # Report Arabic coverage across all supported models
    python manage.py arabic_engine status

    # Run the Arabic quality gate on a single object
    python manage.py arabic_engine quality --model courses.Course --id 42

Supported models are defined in ArabicEngine.FIELD_MAPS.
"""

import logging

from django.apps import apps
from django.core.management.base import BaseCommand, CommandError
from django.db.models import Q

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Unified Arabic Engine: backfill, status, and quality operations."

    def add_arguments(self, parser):
        parser.add_argument(
            "action",
            choices=["backfill", "status", "quality"],
            help="Operation to perform",
        )
        parser.add_argument(
            "--model",
            type=str,
            default=None,
            help="Model label, e.g. 'courses.Course' or 'gamification.Badge'",
        )
        parser.add_argument(
            "--all",
            action="store_true",
            help="Apply to every supported model (backfill only)",
        )
        parser.add_argument(
            "--id",
            type=int,
            default=None,
            help="Object primary key (required for the 'quality' action)",
        )
        parser.add_argument(
            "--batch-size",
            type=int,
            default=10,
            help="Batch size for backfill (default: 10)",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Log what would happen without translating or saving",
        )

    def handle(self, *args, **options):
        from api.core.engines.arabic_engine import arabic_engine, FIELD_MAPS

        action = options["action"]

        if action == "backfill":
            self._backfill(arabic_engine, FIELD_MAPS, options)
        elif action == "status":
            self._status(FIELD_MAPS, options)
        elif action == "quality":
            self._quality(arabic_engine, options)

    # ── backfill ──────────────────────────────────────────────────────────

    def _backfill(self, arabic_engine, field_maps, options):
        dry_run = options["dry_run"]
        batch_size = options["batch_size"]

        if options["all"]:
            labels = list(field_maps.keys())
        elif options["model"]:
            labels = [options["model"].lower()]
        else:
            raise CommandError("Provide --model <app.Model> or --all")

        grand_total = {"processed": 0, "skipped": 0, "errors": 0}

        for label in labels:
            if label not in field_maps:
                self.stderr.write(
                    self.style.WARNING(f"Skipping unsupported model: {label}")
                )
                continue

            model_class = self._resolve_model(label)
            if model_class is None:
                self.stderr.write(self.style.WARNING(f"Model not found: {label}"))
                continue

            self.stdout.write(
                self.style.MIGRATE_HEADING(f"\n▶ Backfilling {label} (dry_run={dry_run})")
            )
            stats = arabic_engine.backfill(
                model_class, batch_size=batch_size, dry_run=dry_run
            )
            for k in grand_total:
                grand_total[k] += stats.get(k, 0)

            self.stdout.write(
                f"   processed={stats['processed']} "
                f"skipped={stats['skipped']} errors={stats['errors']}"
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"\n✅ Backfill complete: "
                f"{grand_total['processed']} processed, "
                f"{grand_total['skipped']} skipped, "
                f"{grand_total['errors']} errors"
            )
        )
        if dry_run:
            self.stdout.write(
                self.style.WARNING("(dry-run — no AI calls made, nothing saved)")
            )

    # ── status ────────────────────────────────────────────────────────────

    def _status(self, field_maps, options):
        """Report Arabic coverage per supported model."""
        self.stdout.write(self.style.MIGRATE_HEADING("\nArabic Coverage Report\n"))
        self.stdout.write(f"{'Model':<38}{'Total':>8}{'Translated':>12}{'Coverage':>10}")
        self.stdout.write("-" * 68)

        labels = [options["model"].lower()] if options["model"] else list(field_maps.keys())

        for label in labels:
            model_class = self._resolve_model(label)
            if model_class is None:
                continue

            field_map = field_maps[label]
            total = model_class.objects.count()
            if total == 0:
                self.stdout.write(f"{label:<38}{0:>8}{0:>12}{'—':>10}")
                continue

            # "Translated" = every EN field with content has a matching AR value
            missing_filter = Q()
            for en_field, ar_field, _ in field_map:
                missing_filter |= (
                    Q(**{f"{en_field}__isnull": False})
                    & ~Q(**{en_field: ""})
                    & (Q(**{f"{ar_field}__isnull": True}) | Q(**{ar_field: ""}))
                )
            missing = model_class.objects.filter(missing_filter).count()
            translated = total - missing
            coverage = (translated / total * 100) if total else 0

            style = self.style.SUCCESS if coverage >= 95 else (
                self.style.WARNING if coverage >= 50 else self.style.ERROR
            )
            self.stdout.write(
                style(f"{label:<38}{total:>8}{translated:>12}{coverage:>9.0f}%")
            )

        self.stdout.write("")

    # ── quality ───────────────────────────────────────────────────────────

    def _quality(self, arabic_engine, options):
        label = options["model"]
        obj_id = options["id"]
        if not label or obj_id is None:
            raise CommandError("quality requires --model <app.Model> and --id <pk>")

        model_class = self._resolve_model(label.lower())
        if model_class is None:
            raise CommandError(f"Model not found: {label}")

        try:
            obj = model_class.objects.get(pk=obj_id)
        except model_class.DoesNotExist:
            raise CommandError(f"{label} pk={obj_id} does not exist")

        result = arabic_engine.quality_check(obj)
        if result is None:
            self.stdout.write(
                self.style.WARNING("Quality gate returned no result (unsupported type?)")
            )
            return

        style = self.style.SUCCESS if result.passed else self.style.ERROR
        self.stdout.write(style(f"\n{result.summary}"))
        if result.issues:
            self.stdout.write("\nIssues:")
            for issue in result.issues:
                marker = "✖" if issue.severity == "block" else "⚠"
                self.stdout.write(
                    f"  {marker} [{issue.severity}] {issue.location}: {issue.detail}"
                )
        self.stdout.write("")

    # ── helpers ───────────────────────────────────────────────────────────

    def _resolve_model(self, label: str):
        """Resolve an 'app.Model' label to a model class (case-insensitive)."""
        try:
            app_label, model_name = label.split(".")
            return apps.get_model(app_label, model_name)
        except (ValueError, LookupError):
            return None
