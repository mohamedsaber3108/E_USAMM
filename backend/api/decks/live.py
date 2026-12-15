"""Live classroom service (RQ-065, P21-A5-T3/T4/T5). Plain Django: no websocket package needed.

The server owns the state (card index, status, version). Phones either poll `state_for_audience`
every 2 s, or, when channels is installed, get a small "version changed" push and then poll once.
Broadcast payloads carry no names, no emails and no card content, only {version, index, status}.
"""
import logging
import re
import secrets
from datetime import timedelta

from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.db.models import Count
from django.utils import timezone

from services.card_public import public_card

from .models import Deck, LiveParticipant, LiveResponse, LiveSession

logger = logging.getLogger(__name__)

CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O/1/I
CODE_LENGTH = 8  # 32^8 is about 1.1e12 combinations, plus the join throttles
MAX_PARTICIPANTS = 300
MAX_TEXT = 280
MAX_TEXT_PER_CARD = 3
MAX_CHOICE = 19
POLL_MS = 2000
SEEN_EVERY = timedelta(seconds=30)
# Control characters, zero-width and bidi override/isolate characters (they can reorder or hide text on the big screen).
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u00ad\u200b\u202a-\u202e\u2060-\u206f\ufeff]")
# U+200C to U+200F (ZWNJ, ZWJ, LRM, RLM) stay: Arabic and Persian words need them.
ENTITLED_TTL = 10  # seconds a "still entitled" answer is reused per (session, user)
SINCE_RE = re.compile(r"^[0-9]{1,9}$")
SHARED_TTL = 1  # seconds: one card/text read per (session, version) is shared by every phone

ACTIONS = ("advance", "back", "goto", "pause", "resume", "end", "rotate_code")


class LiveError(Exception):
    def __init__(self, code, status=400, detail=""):
        super().__init__(code)
        self.code, self.status, self.detail = code, status, detail or code


def normalize_code(raw):
    return re.sub(r"[^A-Za-z0-9]", "", str(raw or "")).upper()[:CODE_LENGTH + 4]


def _new_code():
    for _ in range(10):
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))
        if not LiveSession.objects.filter(code=code).exists():
            return code
    raise LiveError("code_unavailable", 503)


def total_cards(session):
    return session.deck.deck_cards.count()


def current_card(session):
    """The courses.Card on screen, or None."""
    rows = list(session.deck.deck_cards.select_related("card", "card__experience")[session.current_index:session.current_index + 1])
    return rows[0].card if rows else None


def start(deck, presenter):
    # Same publish rule as the learner read: a draft, or an AI deck nobody approved, never goes in front of learners.
    if deck.status != Deck.STATUS_PUBLISHED:
        raise LiveError("not_published", 409, "Publish the deck before going live.")
    if deck.ai_generated and not deck.approved_by_id:
        raise LiveError("needs_approval", 409, "An AI deck must be approved before going live.")
    if not deck.deck_cards.exists():
        raise LiveError("empty_deck", 400, "Add cards before going live.")
    for _ in range(5):
        try:
            with transaction.atomic():
                return LiveSession.objects.create(deck=deck, presenter=presenter, code=_new_code())
        except IntegrityError:  # two starts drew the same code at once
            continue
    raise LiveError("code_unavailable", 503)


def _bump(session, **fields):
    for k, v in fields.items():
        setattr(session, k, v)
    session.version += 1
    session.save(update_fields=[*fields, "version", "updated_at"])
    transaction.on_commit(lambda: broadcast(session))


def control(session_id, action, index=None):
    """Apply a presenter action under a row lock. Returns the fresh session."""
    if action not in ACTIONS:
        raise LiveError("bad_action")
    with transaction.atomic():
        s = LiveSession.objects.select_for_update().select_related("deck").get(pk=session_id)
        if s.status == LiveSession.STATUS_ENDED:
            raise LiveError("ended", 409, "The session has ended.")
        total = total_cards(s)
        if action == "advance":
            _bump(s, current_index=min(s.current_index + 1, max(total - 1, 0)))
        elif action == "back":
            _bump(s, current_index=max(s.current_index - 1, 0))
        elif action == "goto":
            if not isinstance(index, int) or isinstance(index, bool) or not 0 <= index < total:
                raise LiveError("bad_index")
            _bump(s, current_index=index)
        elif action == "pause":
            _bump(s, status=LiveSession.STATUS_PAUSED)
        elif action == "resume":
            _bump(s, status=LiveSession.STATUS_OPEN)
        elif action == "rotate_code":
            _bump(s, code=_new_code(), code_rotated_at=timezone.now())  # the old code stops working at once
        elif action == "end":
            _bump(s, status=LiveSession.STATUS_ENDED, ended_at=timezone.now())
        return s


def join(user, raw_code):
    code = normalize_code(raw_code)
    if len(code) != CODE_LENGTH:
        raise LiveError("not_found", 404)
    with transaction.atomic():
        try:
            s = LiveSession.objects.select_for_update().get(code=code, status__in=("open", "paused"))
        except LiveSession.DoesNotExist:
            raise LiveError("not_found", 404)  # same answer for a wrong, rotated or ended code
        p = LiveParticipant.objects.filter(session=s, user=user).first()
        if p is None:
            # The code is not enough: the learner must be entitled to the deck (course, program and cohort) or be staff.
            # Same 404 as a wrong code, so a code holder learns nothing. A deck with no course or program is staff-only.
            from .views import entitled

            if not (s.presenter_id == user.pk or entitled(user, s.deck)):
                raise LiveError("not_found", 404)
            count = s.participants.count()
            if count >= MAX_PARTICIPANTS:
                raise LiveError("full", 409, "This session is full.")
            last = s.participants.order_by("-number").values_list("number", flat=True).first() or 0
            p = LiveParticipant.objects.create(session=s, user=user, number=last + 1, last_seen=timezone.now())
    from api.gamification import room_points

    # attendance row: no-op while ROOM_POINTS_ENABLED is off. The host gets none (they run the room).
    if s.presenter_id != user.pk:
        room_points.track_join(user, s.pk)
    return s, p


def participant_for(session_id, user):
    return LiveParticipant.objects.filter(session_id=session_id, user=user).select_related("session", "user").first()


def _base(s, total):
    return {
        "id": s.pk,
        "status": s.status,
        "index": s.current_index,
        "total": total,
        "version": s.version,
        "poll_ms": POLL_MS,
    }


def ensure_entitled(participant):
    """Re-check the seat holder on every poll and answer (cached 10 s). Gone means the same 404 as an unknown class."""
    s = participant.session
    key = f"live:ent:{s.pk}:{participant.user_id}"
    if cache.get(key):
        return
    from .views import entitled

    if not (s.presenter_id == participant.user_id or entitled(participant.user, s.deck)):
        raise LiveError("not_found", 404)
    cache.set(key, True, ENTITLED_TTL)


def state_for_audience(participant, since=None):
    ensure_entitled(participant)
    s = participant.session
    now = timezone.now()
    if not participant.last_seen or now - participant.last_seen > SEEN_EVERY:
        LiveParticipant.objects.filter(pk=participant.pk).update(last_seen=now)
    if since is not None and since == s.version:
        # Nothing changed: no card count, no deck read. One query (the seat) for the whole poll.
        return {"id": s.pk, "status": s.status, "index": s.current_index, "version": s.version,
                "poll_ms": POLL_MS, "changed": False}
    shared = _shared_audience(s)
    out = {**_base(s, shared["total"]), "changed": True, "number": participant.number, "title": shared["title"],
           "title_ar": shared["title_ar"], "card": shared["card"], "my_choice": None,
           "approved_texts": shared["approved_texts"]}
    if shared["card"] is not None:
        mine = LiveResponse.objects.filter(participant=participant, card_pk=shared["card"]["id"], kind="choice").first()
        out["my_choice"] = mine.choice if mine else None
    return out


def _shared_audience(s):
    """The part of the audience state that is the same for every phone. Cached about 1 s per (session, version)."""
    key = f"live:aud:{s.pk}:{s.version}"
    hit = cache.get(key)
    if hit is not None:
        return hit
    shared = {"total": total_cards(s), "title": s.deck.title, "title_ar": s.deck.title_ar, "card": None, "approved_texts": []}
    if s.status != LiveSession.STATUS_ENDED:
        card = current_card(s)
        if card is not None:
            shared["card"] = public_card(card)  # learner payload: no speaker notes, no answer key
            shared["approved_texts"] = [
                {"id": r.pk, "text": r.text}  # text only: no author
                for r in LiveResponse.objects.filter(session=s, card_pk=card.pk, kind="text", status="approved")[:50]
            ]
    cache.set(key, shared, SHARED_TTL)
    return shared


def state_for_presenter(s):
    total = total_cards(s)
    out = {**_base(s, total), "code": s.code, "deck": s.deck_id, "participants": s.participants.count(),
           "tally": {}, "pending": []}
    card = current_card(s)
    if card is not None:
        out["card_pk"] = card.pk
        rows = (LiveResponse.objects.filter(session=s, card_pk=card.pk, kind="choice")
                .values("choice").annotate(n=Count("id")))
        out["tally"] = {str(r["choice"]): r["n"] for r in rows}
        out["pending"] = [
            {"id": r.pk, "text": r.text, "participant": r.participant.number}
            for r in LiveResponse.objects.filter(session=s, card_pk=card.pk, kind="text", status="pending")
            .select_related("participant")[:100]
        ]
    return out


def respond(participant, kind, card_pk, choice=None, text=None):
    ensure_entitled(participant)
    s = participant.session
    s.refresh_from_db()
    if s.status != LiveSession.STATUS_OPEN:
        raise LiveError("closed", 409, "The presenter is not taking answers now.")
    card = current_card(s)
    if card is None or card.pk != card_pk:
        raise LiveError("stale_card", 409, "That card is no longer on screen.")  # client resyncs
    if kind == LiveResponse.KIND_CHOICE:
        if not isinstance(choice, int) or isinstance(choice, bool) or not 0 <= choice <= MAX_CHOICE:
            raise LiveError("bad_choice")
        defaults = {"session": s, "choice": choice, "status": "approved"}
        for attempt in (1, 2):
            try:
                with transaction.atomic():
                    obj, _ = LiveResponse.objects.update_or_create(
                        participant=participant, card_pk=card.pk, kind="choice", defaults=defaults)
                _room_credit(participant.user, s.pk, card.pk, "choice", points=True)
                return obj
            except IntegrityError:  # a double tap raced on the one-choice constraint: the second try updates the row
                if attempt == 2:
                    raise LiveError("busy", 409, "Please try again.")
    if kind == LiveResponse.KIND_TEXT:
        clean = _CONTROL.sub("", text if isinstance(text, str) else "").strip()
        if not clean or len(clean) > MAX_TEXT:
            raise LiveError("bad_text")
        with transaction.atomic():
            LiveParticipant.objects.select_for_update().get(pk=participant.pk)  # serialise this person's writes
            used = LiveResponse.objects.filter(participant=participant, card_pk=card.pk, kind="text").count()
            if used >= MAX_TEXT_PER_CARD:
                raise LiveError("too_many", 429, "Answer limit reached for this card.")
            obj = LiveResponse.objects.create(
                session=s, participant=participant, card_pk=card.pk, kind="text", text=clean, status="pending"
            )
        _room_credit(participant.user, s.pk, card.pk, "text", points=False)  # text pays only once approved
        return obj
    raise LiveError("bad_kind")


def _room_credit(user, session_pk, card_pk, kind, points):
    """E4: one tracking row for a real answer, and room points when this kind pays at once. Both no-ops while off."""
    from api.gamification import room_points

    if room_points.is_host(user, session_pk):
        return  # a host earns nothing in a room they host
    room_points.track_answer(user, session_pk, card_pk, kind)
    if points:
        room_points.award(user, session_pk, card_pk, kind)


def moderate(session_id, response_id, action, user):
    if action not in ("approve", "hide"):
        raise LiveError("bad_action")
    with transaction.atomic():
        s = LiveSession.objects.select_for_update().get(pk=session_id)
        try:
            r = LiveResponse.objects.get(pk=response_id, session=s, kind="text")
        except LiveResponse.DoesNotExist:
            raise LiveError("not_found", 404)
        r.status = "approved" if action == "approve" else "hidden"
        r.moderated_by, r.moderated_at = user, timezone.now()
        r.save(update_fields=["status", "moderated_by", "moderated_at"])
        if s.status != LiveSession.STATUS_ENDED:  # an ended room has no audience to refresh
            _bump(s)
    if r.status == "approved":
        try:  # a points problem must never break the live room, so the user lookup is inside the guard too
            from api.gamification import room_points

            winner = r.participant.user
            if not room_points.is_host(winner, s.pk):
                room_points.award(winner, s.pk, r.card_pk, "text")
        except Exception as exc:  # noqa: BLE001
            logger.warning("room points not given on approval: reason=%s", type(exc).__name__)
    return r


def group_name(session_id):
    return f"live_session_{session_id}"


def push_payload(s):
    """What a websocket client receives: no names, no content. It then polls once for the real state."""
    return {"type": "live.state", "version": s.version, "index": s.current_index, "status": s.status}


def broadcast(s):
    """Best effort push. Does nothing when channels is not installed or no layer is set."""
    try:
        from asgiref.sync import async_to_sync
        from channels.layers import get_channel_layer
    except ImportError:
        return
    try:
        layer = get_channel_layer()
        if layer is not None:
            async_to_sync(layer.group_send)(group_name(s.pk), push_payload(s))
    except Exception:  # polling still works, so a broken layer must not fail a presenter action
        logger.warning("live broadcast failed for session %s", s.pk, exc_info=True)
