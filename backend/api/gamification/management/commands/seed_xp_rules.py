"""Seed XPRule rows with today's XP amounts. Idempotent; changes no behaviour.

Sources:
- XP_REWARDS in services/gamification_service.py: one rule per key, verb = key.
- xp_map in api/courses/views.py CardActionView._complete: verb
  LEGACY_CARD_VERB with a card_type condition (and "correct" for quiz and
  challenge, which pay more for a correct answer).

shortcut: LEGACY_CARD_XP copies xp_map because that dict is local to a view
and cannot be imported; a test pins the values. Remove when T4 moves the view
onto xp_for_event.
"""

from django.core.management.base import BaseCommand

from api.gamification.models import XPRule, conditions_hash
from services.gamification_service import XP_REWARDS

LEGACY_CARD_VERB = "legacy_card_complete"

# (card_type, correct or None, xp). Unknown card types fall back to 10 in code.
LEGACY_CARD_XP = [
    ("knowledge", None, 10),
    ("quiz", True, 20),
    ("quiz", False, 10),
    ("action", None, 15),
    ("discussion", None, 15),
    ("power", None, 5),
    ("practice", None, 12),
    ("challenge", True, 30),
    ("challenge", False, 20),
]


def desired_rules():
    """Return a list of (verb, conditions, xp) for every seeded rule."""
    rules = [(verb, {}, xp) for verb, xp in XP_REWARDS.items()]
    for card_type, correct, xp in LEGACY_CARD_XP:
        conditions = {"card_type": card_type}
        if correct is not None:
            conditions["correct"] = correct
        rules.append((LEGACY_CARD_VERB, conditions, xp))
    return rules


class Command(BaseCommand):
    help = "Create XPRule rows that equal today's hard-coded XP amounts."

    def handle(self, *args, **options):
        created = 0
        for index, (verb, conditions, xp) in enumerate(desired_rules()):
            # Existing rows are left alone, so admin edits survive a re-run.
            if XPRule.objects.filter(
                verb=verb, conditions_hash=conditions_hash(conditions)
            ).exists():
                continue
            XPRule(verb=verb, conditions=conditions, xp=xp, order=100 + index).save()
            created += 1
        self.stdout.write(f"seed_xp_rules: {created} created")
