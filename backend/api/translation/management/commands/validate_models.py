"""
Validate the curated ModelRouter fallback chains against the AWS Bedrock
models actually available on this account (per AGENTS.md: never rely purely
on a hardcoded model list).

Usage:
    python manage.py validate_models
    python manage.py validate_models --region us-east-2

Exit code 0 = all curated models available (or discovery unavailable).
Exit code 1 = one or more curated models are NOT available on the account.
"""

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Validate ModelRouter chains against available AWS Bedrock models."

    def add_arguments(self, parser):
        parser.add_argument(
            "--region",
            type=str,
            default=None,
            help="AWS region to query (defaults to AWS_BEDROCK_REGION).",
        )

    def handle(self, *args, **options):
        from services.ai_service import ModelRouter

        region = options["region"]
        available = ModelRouter.discover_available_models(region=region, force=True)

        if not available:
            self.stdout.write(
                self.style.WARNING(
                    "Bedrock discovery returned no data (no creds / offline / "
                    "permission). Cannot validate — routing will rely on runtime "
                    "fallback. Not treating as failure."
                )
            )
            return

        self.stdout.write(
            self.style.MIGRATE_HEADING(
                f"\nDiscovered {len(available)} available Bedrock model ids.\n"
            )
        )

        gaps = ModelRouter.validate_chains(region=region)

        if not gaps:
            self.stdout.write(
                self.style.SUCCESS("✅ All curated model chains are available on this account.")
            )
            return

        self.stdout.write(self.style.ERROR("\n❌ Unavailable models referenced by routing:\n"))
        for task, missing in gaps.items():
            self.stdout.write(f"  {task}: {', '.join(missing)}")
        self.stdout.write(
            "\nEither enable these models in the Bedrock console, or update the "
            "FALLBACK_CHAINS in services/ai_service.py to models this account has."
        )
        # Signal failure so CI / ops scripts can catch drift.
        raise SystemExit(1)
