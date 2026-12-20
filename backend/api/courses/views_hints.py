"""P27-04a: hint endpoint, POST /api/v1/courses/<slug>/journey/card/<id>/hint/.

Check order: auth -> 401, then JOURNEY_V2_ENABLED off -> 404, then HINT_LADDERS_ENABLED off -> 404 (an
anonymous caller never learns a flag state), then course missing or v1 -> 404, enrollment -> 403,
unlock -> 423, no approved hint on the card -> 404.

The server counts the level. The reply holds the next hint text only: never the answer key, never a
later step. Draft or unreviewed steps are never served (see services/hint_ladder.py).
"""

import logging

from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework.settings import api_settings

from api.core.throttles import JourneyHintThrottle

from services import hint_ladder, hint_strategy, journey_service, learning_events
from services.p27_flags import flag_on

from .models import Card, CourseEnrollment
from .views_journey import JourneyBaseView

logger = logging.getLogger(__name__)


class JourneyHintView(JourneyBaseView):
    http_method_names = ["post", "options"]
    throttle_classes = [*api_settings.DEFAULT_THROTTLE_CLASSES, JourneyHintThrottle]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)  # auth first, then JOURNEY_V2_ENABLED
        if not flag_on("HINT_LADDERS_ENABLED"):
            raise Http404

    def post(self, request, slug, card_id):
        from api.learning.models import HintUse

        course, enrollment = self.load(request, slug)
        if enrollment is None:
            return self.not_enrolled()
        card = get_object_or_404(Card, id=card_id, course=course, is_active=True)
        allowed, reason = journey_service.can_access(request.user, card)
        if reason == "inactive":
            raise Http404
        if not allowed:
            return self.locked(reason)
        steps = hint_ladder.ladder(card)
        if not steps:
            raise Http404
        with transaction.atomic():
            # Row lock, same as the attempt view: two parallel hint calls run one after another.
            CourseEnrollment.objects.select_for_update().get(pk=enrollment.pk)
            used = hint_ladder.used_count(request.user, card)
            level = min(used + 1, len(steps))
            served_new = used < len(steps)
            if served_new:
                HintUse.objects.create(user=request.user, card=card, level=level)
        step = steps[level - 1]
        # The learner's arm is assigned here but never put in the reply (P27-15: learners must not see it).
        hint_strategy.variant_for(request.user, "hint_strategy")
        if served_new:
            self._emit(request.user, course, card, level)
        response = Response({
            "card_id": card.id,
            "level": level,
            "of": len(steps),
            "kind": step["kind"],
            "text": step["text"],
            "text_ar": step["text_ar"],
            "text_ar_is_fallback": step["text_ar_is_fallback"],
            "last": level == len(steps),
        })
        response["Cache-Control"] = "no-store"
        return response

    @staticmethod
    def _emit(user, course, card, level):
        try:
            ctx = {"course": course.id, "card": card.id}
            if card.concept_id:
                ctx["concept"] = card.concept_id
            learning_events.emit_many(user, [{
                "verb": "hinted", "object_type": "card", "object_id": card.id,
                "context": ctx, "result": {"hint_level": level},
            }])
        except Exception:  # noqa: BLE001
            logger.warning("hint event failed for card %s", card.id)
