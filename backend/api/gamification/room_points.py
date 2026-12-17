"""Room points and the live-class tracking feed writes (E4, P21-A6-T1 and T2).

Real events only. Nothing here runs on its own, and nothing is seeded:
- a point row needs a real LiveResponse (a choice) or a text the presenter approved;
- the amount is the xp of an active XPRule for the verb (room.choice, room.text_approved). No rule, no points;
- the XP goes through GamificationService.award_xp, so the normal level and badge code runs once;
- one award per (user, session, card, kind), and at most ROOM_SESSION_CAP points per user per session.
Every function is a no-op while ROOM_POINTS_ENABLED (and live sessions) is off, and never raises into the
live classroom. Logs carry exception type names only: no ids of people, no text.
"""
import logging

from django.db import IntegrityError, transaction
from django.db.models import Sum

logger = logging.getLogger(__name__)

VERB_CHOICE = "room.choice"
VERB_TEXT = "room.text_approved"
VERBS = {"choice": VERB_CHOICE, "text": VERB_TEXT}
ROOM_SESSION_CAP = 200  # points per learner per live session
SOURCE = "room_points"
SOURCE_TYPE = "live_room"

# Feed labels (EN and AR). Keys are LearningEvent.object_type values written below.
FEED_LABELS = {
    "live_room": {"en": "Joined a live class", "ar": "انضممت إلى حصة مباشرة"},
    "live_card": {"en": "Answered a live question", "ar": "أجبت عن سؤال مباشر"},
}
# Exit tickets are not in the feed: no exit-ticket model exists yet. When one is built, add its object type
# here (with EN and AR labels) and write its LearningEvent row where the ticket is submitted.
FEED_OBJECT_TYPES = tuple(FEED_LABELS)
POINTS_DESCRIPTION = {"en": "Live class points", "ar": "نقاط الحصة المباشرة"}


def _on():
    from api.decks.flags import room_points_enabled

    return room_points_enabled()


def is_host(user, session_id):
    """True when this user is the presenter of the live session. Never raises (False on any error)."""
    try:
        from api.decks.models import LiveSession

        return LiveSession.objects.filter(pk=session_id, presenter_id=user.pk).exists()
    except Exception:  # noqa: BLE001
        return False


def award(user, session_id, card_pk, kind):
    """Give room points for one real action. Returns the points given (0 when none)."""
    try:
        if not _on() or kind not in VERBS:
            return 0
        from django.contrib.auth import get_user_model

        from .models import RoomPoint, XPRule

        if is_host(user, session_id):
            return 0  # a host earns nothing in a room they host
        rule = XPRule.lookup(VERBS[kind])
        if rule is None or rule.xp <= 0:
            return 0
        with transaction.atomic():
            # Lock this learner's row first: two awards at once for the same user then run one after the
            # other, so the cap sum below cannot be read twice before either row is written (Postgres row
            # lock; SQLite has no row locks and serialises writes anyway).
            get_user_model().objects.select_for_update().filter(pk=user.pk).first()
            used = (
                RoomPoint.objects.filter(user=user, session_id=session_id)
                .aggregate(total=Sum("points"))["total"]
                or 0
            )
            points = min(rule.xp, ROOM_SESSION_CAP - used)
            if points <= 0:
                return 0
            try:
                with transaction.atomic():
                    row, created = RoomPoint.objects.get_or_create(
                        user=user, session_id=session_id, card_pk=card_pk, kind=kind,
                        defaults={"points": points},
                    )
            except IntegrityError:  # a double tap raced us: the other request pays
                return 0
            if not created:
                return 0
            from services.gamification_service import get_gamification_service

            get_gamification_service().award_xp(
                user, SOURCE, amount=points, source_id=row.pk, source_type=SOURCE_TYPE,
                description=f'{POINTS_DESCRIPTION["en"]} / {POINTS_DESCRIPTION["ar"]}',  # one text field: both languages
            )
            return points
    except Exception as exc:  # noqa: BLE001 - a points problem must not break the class
        logger.warning("room points not given: reason=%s", type(exc).__name__)
        return 0


def track_join(user, session_id):
    """Attendance row for a join that succeeded. Deduplicated per session.

    The learning-event verb list has no "joined" and adding one needs a model migration, so the row uses the
    closest verb ("attempted") with object type live_room. Readers must use the object type (live_room = attended),
    not the verb. The feed shows it as "Joined a live class" (FEED_LABELS).
    """
    _track(user, "attempted", "live_room", session_id, f"room-join:{user.pk}:{session_id}")


def track_answer(user, session_id, card_pk, kind):
    """Participation row (verb answered, object live_card). One row per (session, card, kind)."""
    _track(
        user, "answered", "live_card", card_pk, f"room-ans:{user.pk}:{session_id}:{card_pk}:{kind}",
        context={"card": card_pk, "source": "live_room"},
    )


def _track(user, verb, object_type, object_id, dedupe_key, context=None):
    try:
        if not _on():
            return
        from services.learning_events import emit

        emit(user, verb, object_type, object_id, context=context, dedupe_key=dedupe_key)
    except Exception as exc:  # noqa: BLE001 - emit never raises, this is the belt for the import
        logger.warning("room event not tracked: reason=%s", type(exc).__name__)
