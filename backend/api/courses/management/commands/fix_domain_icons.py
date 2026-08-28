"""
Fix domain icons that store Lucide icon names instead of emoji.

The frontend renders domain.icon as text content in a <span>, so it must be
an emoji character, not a component/icon-font name. This command updates any
domain whose icon field contains a plain ASCII word (e.g. "box") to the
correct emoji equivalent.
"""

from django.core.management.base import BaseCommand
from api.courses.models import Domain


# Mapping of known Lucide/icon-font names to their emoji equivalents
ICON_NAME_TO_EMOJI = {
    "box": "\U0001F4E6",          # 📦
    "briefcase": "\U0001F4BC",    # 💼
    "code": "\U0001F4BB",         # 💻
    "chart": "\U0001F4CA",        # 📊
    "trending-up": "\U0001F4C8",  # 📈
    "palette": "\U0001F3A8",      # 🎨
    "shield": "\U0001F512",       # 🔒
    "cloud": "☁️",      # ☁️
    "smartphone": "\U0001F4F1",   # 📱
    "globe": "\U0001F310",        # 🌐
    "zap": "⚡",              # ⚡
    "book": "\U0001F4D6",         # 📖
    "rocket": "\U0001F680",       # 🚀
    "target": "\U0001F3AF",       # 🎯
    "users": "\U0001F465",        # 👥
    "dollar-sign": "\U0001F4B0",  # 💰
    "cpu": "\U0001F916",          # 🤖
    "database": "\U0001F4BE",     # 💾
    "layout": "\U0001F5BC️", # 🖼️
    "pen-tool": "\U0001F3A8",     # 🎨
    "clipboard": "\U0001F4CB",    # 📋
    "package": "\U0001F4E6",      # 📦
}


class Command(BaseCommand):
    help = "Fix domain icons that use Lucide/icon-font names instead of emoji"

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show what would be changed without making changes",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        fixed_count = 0

        domains = Domain.objects.all()
        for domain in domains:
            icon = (domain.icon or "").strip()

            # Skip if already an emoji (non-ASCII) or empty
            if not icon or not icon.isascii():
                continue

            # This is likely a Lucide icon name (all ASCII, no emoji)
            emoji = ICON_NAME_TO_EMOJI.get(icon.lower())

            if emoji:
                if dry_run:
                    self.stdout.write(
                        self.style.WARNING(
                            f'[DRY RUN] Would fix "{domain.name}": '
                            f'"{icon}" -> "{emoji}"'
                        )
                    )
                else:
                    domain.icon = emoji
                    domain.save(update_fields=["icon"])
                    self.stdout.write(
                        self.style.SUCCESS(
                            f'Fixed "{domain.name}": "{icon}" -> "{emoji}"'
                        )
                    )
                fixed_count += 1
            else:
                self.stdout.write(
                    self.style.ERROR(
                        f'Unknown icon name "{icon}" for domain "{domain.name}" '
                        f"- add it to ICON_NAME_TO_EMOJI mapping"
                    )
                )

        if fixed_count == 0:
            self.stdout.write(self.style.SUCCESS("All domain icons are already emoji."))
        elif dry_run:
            self.stdout.write(
                self.style.WARNING(f"\n[DRY RUN] {fixed_count} domain(s) would be fixed.")
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(f"\nFixed {fixed_count} domain icon(s).")
            )
