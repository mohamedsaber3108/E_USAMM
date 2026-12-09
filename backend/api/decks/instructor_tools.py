"""P21-A7-T2: instructor tools on a deck: simplify, add example, add interaction, translate check,
rehearsal plan, run-of-show.

* simplify / add_example / add_interaction work on a DRAFT deck only. They never edit the original card (it may
  be live in a course). They save a new INACTIVE card made by the AI and put it in the deck (replace, or insert
  after the chosen card). The deck is marked ai_generated and any earlier approval is cleared, so staff must
  approve again before learners can see it.
* translate_check only reads and reports. It saves nothing.
* rehearsal and run-of-show are plain reads of the deck. No model call, no audience.
* Every model call goes through ai_builder.call_model (the one budget gate).
"""
import json

from django.db import transaction

from api.core.audit import record

from .ai_builder import (
    INTERACTIVE, SYSTEM, DeckAIError, call_model, make_card, neutralise, normalise_card, parse_json,
)
from .models import Deck, DeckCard

ACTIONS = ("simplify", "add_example", "add_interaction", "translate_check")
MAX_INSTRUCTION = 500
CARD_JSON = (
    '{"type": "knowledge|quiz|action|discussion", "title": "", "title_ar": "", "content": "", "content_ar": "", '
    '"explanation": "", "explanation_ar": "", "example": "", "example_ar": "", "options": [], "options_ar": [], '
    '"correct": 0, "speaker_notes": "", "speaker_notes_ar": "", "seconds": 60}'
)


def _card_view(card):
    return {
        "type": card.card_type, "title": card.title, "title_ar": card.title_ar,
        "content": card.content, "content_ar": card.content_ar,
        "details": card.details, "details_ar": card.details_ar,
    }


def _task_text(action):
    return {
        "simplify": "Rewrite this card so it is simpler: short sentences, plain words, the same meaning and the same type. "
                    "Keep the same quiz answer. Keep Arabic and English in step.",
        "add_example": "Rewrite this card and add one concrete, correct example. Keep the same type and, for a quiz, the same answer.",
        "add_interaction": "Write ONE new card of type quiz, action or discussion that makes the learner use the idea "
                           "of this card. Do not repeat the card.",
    }[action]


def _row_or_error(deck, card_id):
    row = deck.deck_cards.select_related("card").filter(card_id=card_id).first()
    if row is None:
        raise DeckAIError("unknown_card", "That card is not in this deck.", 400)
    return row


def _renumber(deck, rows):
    """Replace the deck's rows with `rows` (DeckCard objects, unsaved ids ignored) in the given order."""
    DeckCard.objects.filter(deck=deck).delete()
    DeckCard.objects.bulk_create([
        DeckCard(deck=deck, card=r.card, order=n, speaker_notes=r.speaker_notes, speaker_notes_ar=r.speaker_notes_ar)
        for n, r in enumerate(rows)
    ])


def apply_tool(deck, action, card_id, instruction, user, request=None):
    """Run simplify, add_example or add_interaction. Returns {"card_id", "replaced"|"inserted_after"}."""
    if action not in ("simplify", "add_example", "add_interaction"):
        raise DeckAIError("unknown_action", "Unknown tool.", 404)
    if deck.status != Deck.STATUS_DRAFT:
        raise DeckAIError("published", "Unpublish the deck first. Tools only change a draft.", 409)
    if not deck.course_id:
        raise DeckAIError("no_course", "Set a course on the deck first.", 400)
    instruction = (instruction or "")[:MAX_INSTRUCTION] if isinstance(instruction, str) else ""
    source_row = _row_or_error(deck, card_id)
    prompt = (
        f"{_task_text(action)}\n"
        f"<data name=\"card\">\n{neutralise(json.dumps(_card_view(source_row.card), ensure_ascii=False))}\n</data>\n"
        f"<data name=\"instructor_note\">\n{neutralise(instruction)}\n</data>\n"
        f"Return one card as JSON: {CARD_JSON}"
    )
    data = parse_json(call_model(prompt, user, max_tokens=2500, system_prompt=SYSTEM))
    new = normalise_card(data.get("card") if isinstance(data, dict) and "card" in data else data)
    if new is None or (action == "add_interaction" and new["type"] not in INTERACTIVE):
        raise DeckAIError("bad_ai_output", "The AI reply could not be used. Nothing was saved. Please try again.", 502)
    if action == "simplify":
        # Simplify may only change the wording. Type, quiz answer and sources must stay (else nothing is saved).
        old = source_row.card
        old_answer = (old.details or {}).get("correctAnswer")
        old_options = (old.details or {}).get("options") or []
        if new["type"] != old.card_type or (
            old.card_type == "quiz"
            and (new["details"].get("correctAnswer") != old_answer or len(new["details"].get("options", [])) != len(old_options))
        ):
            raise DeckAIError("bad_ai_output", "The AI reply changed the card type or the quiz answer. Nothing was saved. Please try again.", 502)
        kept = (old.details or {}).get("sources")
        if kept:
            new["details"] = {**new["details"], "sources": kept}
    with transaction.atomic():
        locked = Deck.objects.select_for_update().get(pk=deck.pk)
        if locked.status != Deck.STATUS_DRAFT:
            raise DeckAIError("published", "The deck was published while the AI was working.", 409)
        rows = list(locked.deck_cards.select_related("card").order_by("order", "id"))
        index = next((i for i, r in enumerate(rows) if r.card_id == source_row.card_id), None)
        if index is None:
            raise DeckAIError("unknown_card", "That card is no longer in this deck.", 409)
        card = make_card(locked, new, order=len(rows))
        if action == "add_interaction":
            rows.insert(index + 1, DeckCard(deck=locked, card=card, speaker_notes=new["speaker_notes"], speaker_notes_ar=new["speaker_notes_ar"]))
            out = {"card_id": card.pk, "inserted_after": source_row.card_id}
        else:
            old = rows[index]
            rows[index] = DeckCard(
                deck=locked, card=card,
                speaker_notes=new["speaker_notes"] or old.speaker_notes,
                speaker_notes_ar=new["speaker_notes_ar"] or old.speaker_notes_ar,
            )
            out = {"card_id": card.pk, "replaced": source_row.card_id}
        _renumber(locked, rows)
        Deck.objects.filter(pk=locked.pk).update(ai_generated=True, approved_by=None, approved_at=None)
        record(user, f"deck.tool.{action}", "Deck", str(deck.pk), str(deck), changes=out, request=request)
    return out


def translate_check(deck, user, request=None):
    """Ask the AI to compare English and Arabic text card by card. Reads only; saves nothing."""
    rows = list(deck.deck_cards.select_related("card").order_by("order", "id")[:30])
    if not rows:
        raise DeckAIError("empty_deck", "The deck has no cards.", 400)
    payload = [
        {"card_id": r.card_id, "title": r.card.title, "title_ar": r.card.title_ar,
         "content": r.card.content, "content_ar": r.card.content_ar}
        for r in rows
    ]
    prompt = (
        "Compare the English and the Arabic text of each card. Report only real problems: missing Arabic, "
        "a different meaning, or unnatural Arabic.\n"
        f"<data name=\"cards\">\n{neutralise(json.dumps(payload, ensure_ascii=False))}\n</data>\n"
        'Return JSON: {"findings": [{"card_id": 0, "issue": ""}]}. Use an empty list when all is fine.'
    )
    data = parse_json(call_model(prompt, user, max_tokens=2500, temperature=0.2, system_prompt=SYSTEM))
    items = data.get("findings") if isinstance(data, dict) else None
    if not isinstance(items, list):
        raise DeckAIError("bad_ai_output", "The AI reply could not be read. Please try again.", 502)
    valid = {r.card_id for r in rows}
    findings = [
        {"card_id": i["card_id"], "issue": str(i.get("issue", ""))[:500]}
        for i in items
        if isinstance(i, dict) and isinstance(i.get("card_id"), int) and i["card_id"] in valid
    ]
    record(user, "deck.tool.translate_check", "Deck", str(deck.pk), str(deck), changes={"findings": len(findings)}, request=request)
    return {"checked": len(rows), "findings": findings}


def run_of_show(deck):
    """Per-lecture plan: order, type, planned seconds, start offset, interaction flag, notes flag, and totals."""
    rows = list(deck.deck_cards.select_related("card").order_by("order", "id"))
    settings_row = getattr(deck, "settings", None)
    start, items = 0, []
    for r in rows:
        secs = r.card.estimated_seconds
        items.append({
            "card_id": r.card_id, "order": r.order, "title": r.card.title, "title_ar": r.card.title_ar,
            "type": r.card.card_type, "seconds": secs, "start_seconds": start,
            "interactive": r.card.card_type in INTERACTIVE,
            "has_notes": bool(r.speaker_notes or r.speaker_notes_ar),
        })
        start += secs
    target = (settings_row.target_minutes * 60) if settings_row else None
    return {
        "deck": deck.pk, "title": deck.title, "status": deck.status, "ai_generated": deck.ai_generated,
        "cards": items, "total_seconds": start, "target_seconds": target,
        "difference_seconds": (start - target) if target is not None else None,
        "interactive_cards": sum(i["interactive"] for i in items),
    }


def rehearsal(deck):
    """Rehearsal mode data: the run-of-show plus the speaker notes for a timer view. No audience, no live room."""
    plan = run_of_show(deck)
    notes = {r.card_id: (r.speaker_notes, r.speaker_notes_ar) for r in deck.deck_cards.all()}
    for item in plan["cards"]:
        item["speaker_notes"], item["speaker_notes_ar"] = notes.get(item["card_id"], ("", ""))
    return {**plan, "mode": "rehearsal", "audience": False}
