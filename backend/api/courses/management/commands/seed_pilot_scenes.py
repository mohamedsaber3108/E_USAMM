"""Create DRAFT card scenes for pilot courses (P17 pilot scenes).

    manage.py seed_pilot_scenes --slugs a b c            (dry run, writes nothing)
    manage.py seed_pilot_scenes --slugs a b c --apply    (creates draft CardExperience rows)

No AI calls. Every beat text is a sentence taken as stored from the card's own English and
Arabic fields (content, details.example, details.whyItMatters). Nothing is written or invented.
A row is created only as DRAFT. A card that already has an experience row is never touched.
Chunks that fail the EN/AR parity checks are left out. A scene that does not validate is skipped.

Output: SUMMARY|slug|cards|scenes_created|skipped_reason  (dry run counts scenes that would be created)
"""
import re
from collections import Counter

from django.core.management.base import BaseCommand
from django.db import transaction

from api.courses.models import Card, CardExperience, Course
from services import scene_parity, scene_spec

_SENTENCE_RE = re.compile(r"(?<=[.!?\u061f])\s+")
# Beats taken per source field. 4 + 2 + 3 = 9 = scene_spec.MAX_BEATS.
_TAKE = (("content", 4), ("example", 2), ("whyItMatters", 3))
_TITLE_ID = "card_title"


def _text(value):
    return value.strip() if isinstance(value, str) else ""


def _pairs_for(card, field):
    """(en, ar) text pairs for one field, or [] when the field cannot be paired safely."""
    if field == "content":
        en, ar = _text(card.content), _text(card.content_ar)
    else:
        d, d_ar = card.details, card.details_ar
        en = _text(d.get(field)) if isinstance(d, dict) else ""
        ar = _text(d_ar.get(field)) if isinstance(d_ar, dict) else ""
    if not en or not ar or "\n" in en or "\n" in ar:
        return []
    en_s, ar_s = _SENTENCE_RE.split(en), _SENTENCE_RE.split(ar)
    if len(en_s) == len(ar_s):  # same sentence count: one beat per sentence pair
        return list(zip(en_s, ar_s))
    return [(en, ar)]  # otherwise keep the whole field as one beat


def _beat(i, en, ar, first):
    return {
        "id": f"b{i}", "block": "explainer_canvas", "text": {"en": en, "ar": ar},
        "ops": [{"op": "add", "target": _TITLE_ID}] if first else [], "reveal": "auto",
    }


def _title_element(card):
    en, ar = _text(card.title), _text(card.title_ar)
    if not en or not ar or max(len(en), len(ar)) > scene_spec.MAX_LABEL_LEN:
        return None
    return {"id": _TITLE_ID, "kind": "box", "x": 5, "y": 3, "style": "primary", "label": {"en": en, "ar": ar}}


def _problems(spec):
    errors = scene_spec.validate_scene_spec(spec)
    fails = [r for r in scene_parity.check_parity(spec) if r["status"] == "fail"]
    return errors, fails


def _chunk_ok(en, ar):
    """True when the pair alone passes the validator and the parity checks (no title element)."""
    spec = {"elements": [], "beats": [_beat(i, en, ar, False) for i in (1, 2, 3)]}
    errors, fails = _problems(spec)
    return not errors and not fails


def build_scene(card):
    """Return (spec, None) or (None, reason). Deterministic: same card content gives the same spec."""
    if card.card_type != "knowledge":
        return None, "not_knowledge_card"
    if not _text(card.title_ar) or not _text(card.content_ar):
        return None, "no_arabic"
    chunks = []
    for field, take in _TAKE:
        ok = [(en, ar) for en, ar in _pairs_for(card, field) if _chunk_ok(en, ar)]
        chunks.extend(ok[:take])
    if len(chunks) < scene_spec.MIN_BEATS:
        return None, "too_few_beats"
    title = _title_element(card)
    for elements in ([title] if title else [], []):
        beats = [_beat(i, en, ar, i == 1 and bool(elements)) for i, (en, ar) in enumerate(chunks, 1)]
        spec = {"elements": elements, "beats": beats}
        errors, fails = _problems(spec)
        if not errors and not fails:
            return spec, None
    return None, "parity_failed"


class Command(BaseCommand):
    help = "Create draft card scenes for pilot courses (dry run unless --apply)."

    def add_arguments(self, parser):
        parser.add_argument("--slugs", nargs="+", required=True)
        parser.add_argument("--apply", action="store_true", help="write the draft rows (default is a dry run)")

    def handle(self, *args, **options):
        # Same shape as every seed_* command (tests_publish_routes_gate checks it). This command
        # never publishes a course and only creates draft scenes.
        from api.courses.publish_guard import allow_ungated_publish

        with allow_ungated_publish():
            return self._handle_seed(*args, **options)

    def _handle_seed(self, *args, **options):
        apply = options["apply"]
        self.stdout.write(f"MODE|{'apply' if apply else 'dry-run'}")
        for slug in options["slugs"]:
            course = Course.objects.filter(slug=slug).first()
            if course is None:
                self.stdout.write(f"SUMMARY|{slug}|0|0|course_not_found")
                continue
            cards = list(course.cards.filter(is_active=True).select_related("experience").order_by("order", "id"))
            created, reasons = 0, Counter()
            for card in cards:
                reason = self._one(card, apply)
                if reason is None:
                    created += 1
                else:
                    reasons[reason] += 1
                self.stdout.write(f"CARD|{slug}|{card.card_id}|{'created' if reason is None else reason}")
            skipped = ",".join(f"{k}:{v}" for k, v in sorted(reasons.items())) or "none"
            self.stdout.write(f"SUMMARY|{slug}|{len(cards)}|{created}|{skipped}")

    def _one(self, card, apply):
        """None when a scene was (or in a dry run would be) created, else the skip reason."""
        if hasattr(card, "experience"):
            return "already_has_experience"
        spec, reason = build_scene(card)
        if spec is None:
            return reason
        if apply:
            with transaction.atomic():
                row = CardExperience(card=card, spec=spec, status=CardExperience.STATUS_DRAFT)
                row.full_clean()
                row.save()
        return None
