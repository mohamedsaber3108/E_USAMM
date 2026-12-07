"""Read-only: list cards that Card.save() would reject for LLM scaffolding text."""

from django.core.management.base import BaseCommand

from api.courses.models import Card
from api.translation.validators import contains_scaffolding


def _walk(data, path):
    """Yield (path, marker) for every scaffolding match inside a JSON value."""
    if isinstance(data, str):
        marker = contains_scaffolding(data)
        if marker:
            yield path, marker
    elif isinstance(data, dict):
        for key, value in data.items():
            yield from _walk(value, f"{path}.{key}")
    elif isinstance(data, list):
        for i, item in enumerate(data):
            yield from _walk(item, f"{path}[{i}]")


def bad_fields(card):
    """Fields Card.save() rejects (title_ar, content_ar, details_ar) plus content, details."""
    found = []
    # Wider than Card.save() on purpose: also content and details, all keys.
    for name in ("title_ar", "content", "content_ar", "details", "details_ar"):
        found.extend(_walk(getattr(card, name, None), name))
    return found


class Command(BaseCommand):
    help = "Read-only report of cards the content validator would reject."

    def add_arguments(self, parser):
        parser.add_argument("--slugs", nargs="+", required=True)

    def handle(self, *args, **opts):
        for slug in opts["slugs"]:
            bad = 0
            cards = Card.objects.filter(course__slug=slug).order_by("id")
            for card in cards:
                found = bad_fields(card)
                if found:
                    bad += 1
                    for field, marker in found:
                        self.stdout.write(f"CARD|{slug}|{card.id}|{field}|{marker}")
            self.stdout.write(f"SUMMARY|{slug}|bad_cards={bad}")
