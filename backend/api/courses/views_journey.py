"""P01 task 9: journey API under /api/v1/courses/<slug>/journey/.

Check order: auth -> 401 (anonymous never learns the flag state), then flag off -> 404,
then course missing or v1 -> 404, then enrollment -> 403, then unlock -> 423.
Existing endpoints are not touched.
"""

import json
import logging

from django.conf import settings
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.settings import api_settings
from rest_framework.views import APIView

from api.core.throttles import JourneyAttemptThrottle
from services import (
    card_grading, card_variants, concept_mastery, hint_ladder, hint_shadow, hint_weights, journey_service,
    learn_mastery_ux, learning_events,
)
from services.card_public import active_experience, public_card
from services.p27_flags import flag_on, hint_weights_mode

from .models import Card, CardAttempt, CardBeatProgress, CardProgress, Course, CourseEnrollment

logger = logging.getLogger(__name__)

MAX_ANSWER_BYTES = 16 * 1024
MAX_BODY_BYTES = 20 * 1024  # answer cap plus room for the other fields
MAX_ANSWER_DEPTH = 20


def _quiz_variant(card):
    """Resolved quiz variant name; unknown names count as mcq so the old 0-3 check holds."""
    try:
        return card_variants.resolve_variant("quiz", card.variant)
    except ValueError:
        return "mcq"


def _too_deep(value, limit=MAX_ANSWER_DEPTH):
    """True when lists/dicts nest deeper than limit. Iterative, so it cannot overflow the stack."""
    stack = [(value, 1)]
    while stack:
        item, depth = stack.pop()
        if isinstance(item, (list, dict)):
            if depth > limit:
                return True
            children = item.values() if isinstance(item, dict) else item
            stack.extend((child, depth + 1) for child in children)
    return False


class JourneyBaseView(APIView):
    permission_classes = [IsAuthenticated]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)  # auth first: anonymous gets 401
        if not getattr(settings, "JOURNEY_V2_ENABLED", False):
            raise Http404

    def load(self, request, slug):
        """Return (course, enrollment) or raise Http404. Caller maps a missing enrollment to 403."""
        course = get_object_or_404(Course, slug=slug)
        if not journey_service.is_v2(course):
            raise Http404
        enrollment = CourseEnrollment.objects.filter(user=request.user, course=course).first()
        if enrollment is not None:
            from . import access_gate

            access_gate.require_course_access(request, course)  # flag off: no-op
        return course, enrollment

    @staticmethod
    def not_enrolled():
        return Response(
            {"detail": "You must be enrolled to use this course.", "code": "not_enrolled"},
            status=status.HTTP_403_FORBIDDEN,
        )

    @staticmethod
    def locked(reason):
        return Response(
            {"detail": "This lesson is locked.", "code": "lesson_locked", "reason": reason},
            status=status.HTTP_423_LOCKED,
        )


class JourneyOutlineView(JourneyBaseView):
    http_method_names = ["get", "head", "options"]

    def get(self, request, slug):
        course, enrollment = self.load(request, slug)
        if enrollment is None:
            return self.not_enrolled()
        data = journey_service.outline(course, request.user)
        data["mastery_ux"] = learn_mastery_ux.enabled()  # P02 S2: the player shows the extra UI only when true
        data["optional_card_ids"] = learn_mastery_ux.optional_card_ids(request.user, course)  # T08
        data["hint_ladders"] = flag_on("HINT_LADDERS_ENABLED")  # P27-04b: the player draws the hint UI only when true
        # P27-04b fix-1: true only when hints really change credit (flag on AND HINT_WEIGHTS_MODE live).
        data["hints_affect_credit"] = flag_on("HINT_LADDERS_ENABLED") and hint_weights_mode() == "live"
        return Response(data)


class JourneyMapView(JourneyBaseView):
    """P17 T8: card map for the Explore view. Flags only, never card bodies or answers."""

    http_method_names = ["get", "head", "options"]

    def get(self, request, slug):
        course, enrollment = self.load(request, slug)
        if enrollment is None:
            return self.not_enrolled()
        response = Response(journey_service.card_map(course, request.user))
        response["Cache-Control"] = "no-store"
        return response


class JourneyNextView(JourneyBaseView):
    http_method_names = ["get", "head", "options"]

    def get(self, request, slug):
        course, enrollment = self.load(request, slug)
        if enrollment is None:
            return self.not_enrolled()
        card = journey_service.next_card(course, request.user)
        return Response(
            {"card": None if card is None else {
                "id": card.id, "card_id": card.card_id, "title": card.title,
                "card_type": card.card_type, "phase": card.phase, "lesson_id": card.lesson_id,
            }}
        )


class JourneyCardView(JourneyBaseView):
    """Learner-safe card body: answer keys and grader data are removed."""

    def get(self, request, slug, card_id):
        course, enrollment = self.load(request, slug)
        if enrollment is None:
            return self.not_enrolled()
        card = get_object_or_404(Card, id=card_id, course=course, is_active=True)
        allowed, reason = journey_service.can_access(request.user, card)
        if reason == "inactive":
            raise Http404
        if not allowed:
            return self.locked(reason)
        data = dict(public_card(card))
        if flag_on("HINT_LADDERS_ENABLED"):
            # P27-04b fix-1: steps this learner already opened (server count), so a reload shows them again.
            steps = hint_ladder.ladder(card)
            used = min(hint_ladder.used_count(request.user, card), len(steps))
            data["hints_served"] = [
                {"card_id": card.id, "level": i + 1, "of": len(steps), "last": i + 1 == len(steps), **step}
                for i, step in enumerate(steps[:used])
            ]
        response = Response(data)
        response["Cache-Control"] = "no-store"
        return response


def _beat_count(experience):
    beats = experience.spec.get("beats") if isinstance(experience.spec, dict) else None
    return len(beats) if isinstance(beats, list) else 0


class JourneyBeatCompleteView(JourneyBaseView):
    """P17 T7: mark one beat of a scene card done. Same check order as the attempt view.

    Extra step: EXPERIENCE_ENGINE_ENABLED off is a 404 (after auth). Idempotent: a repeat call keeps the
    first row. It never completes the card: only the attempt view does that.
    """

    MAX_BODY_BYTES = CardBeatProgress.MAX_INTERACTIONS_BYTES

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not getattr(settings, "EXPERIENCE_ENGINE_ENABLED", False):
            raise Http404

    def post(self, request, slug, card_id, beat_index):
        try:
            length = int(request.META.get("CONTENT_LENGTH") or 0)
        except ValueError:
            length = 0
        if length > self.MAX_BODY_BYTES:
            return Response({"detail": "Request body is too large."}, status=413)
        course, enrollment = self.load(request, slug)
        if enrollment is None:
            return self.not_enrolled()
        card = get_object_or_404(Card, id=card_id, course=course, is_active=True)
        allowed, reason = journey_service.can_access(request.user, card)
        if reason == "inactive":
            raise Http404
        if not allowed:
            return self.locked(reason)
        experience = active_experience(card)
        if experience is None:
            raise Http404
        total = _beat_count(experience)
        if not 0 <= beat_index < total:
            return Response({"detail": f"beat must be 0 to {total - 1}."}, status=400)
        try:
            data = request.data
        except RecursionError:
            return Response({"detail": "Body is nested too deeply."}, status=400)
        if not isinstance(data, dict):
            return Response({"detail": "Body must be a JSON object."}, status=400)
        interactions = data.get("interactions", {})
        if not isinstance(interactions, dict) or _too_deep(interactions):
            return Response({"detail": "interactions must be a small JSON object."}, status=400)
        try:
            size = len(json.dumps(interactions).encode("utf-8"))
        except (TypeError, ValueError, RecursionError):
            return Response({"detail": "interactions must be JSON."}, status=400)
        if size > CardBeatProgress.MAX_INTERACTIONS_BYTES:
            return Response({"detail": "interactions is too large (limit 4 KB)."}, status=400)
        CardBeatProgress.objects.get_or_create(
            enrollment=enrollment, card=card, beat_index=beat_index, defaults={"interactions": interactions}
        )
        done = sorted(
            CardBeatProgress.objects.filter(enrollment=enrollment, card=card, beat_index__lt=total)
            .values_list("beat_index", flat=True)
        )
        return Response({
            "card_id": card.id,
            "beat_index": beat_index,
            "completed_beats": done,
            "total_beats": total,
            "all_beats_done": len(done) == total,
        })


class JourneyAttemptView(JourneyBaseView):
    throttle_classes = [*api_settings.DEFAULT_THROTTLE_CLASSES, JourneyAttemptThrottle]

    @staticmethod
    def _emit_events(user, course, card, attempt, score, is_correct, hint, time_spent, done):
        """Learning events (P03 T2): ids and numbers only, never the answer. Never raises."""
        try:
            ctx = {"course": course.id, "card": card.id}
            if card.lesson_id:
                ctx["lesson"] = card.lesson_id
            if card.concept_id:
                ctx["concept"] = card.concept_id
            res = {"hint_level": hint, "duration_sec": time_spent}
            if score is not None:
                res["score"] = score
            if is_correct is not None:
                res["success"] = bool(is_correct)
            events = [{
                "verb": "attempted" if score is None else "answered",
                "object_type": "card", "object_id": card.id,
                "context": ctx, "result": res,
            }]
            for kind, obj_id in done:
                events.append({
                    "verb": "completed", "object_type": kind, "object_id": obj_id,
                    "context": {"course": course.id},
                    "dedupe_key": f"done:{user.pk}:{kind}:{obj_id}",
                })
            learning_events.emit_many(user, events)
        except Exception:  # noqa: BLE001
            logger.warning("learning event build failed for card %s", card.id)

    def post(self, request, slug, card_id):
        # Check the declared size before DRF parses the body.
        try:
            length = int(request.META.get("CONTENT_LENGTH") or 0)
        except ValueError:
            length = 0
        if length > MAX_BODY_BYTES:
            return Response({"detail": "Request body is too large."}, status=413)
        course, enrollment = self.load(request, slug)
        if enrollment is None:
            return self.not_enrolled()
        card = get_object_or_404(Card, id=card_id, course=course, is_active=True)
        allowed, reason = journey_service.can_access(request.user, card)
        if reason == "inactive":
            raise Http404
        if not allowed:
            return self.locked(reason)
        # P17 T7: a card with a published scene is answered only after every beat is done.
        experience = active_experience(card)
        if experience is not None:
            total = _beat_count(experience)
            done_beats = CardBeatProgress.objects.filter(
                enrollment=enrollment, card=card, beat_index__lt=total
            ).count()
            if done_beats < total:
                return Response(
                    {"detail": "Finish the scene before answering.", "code": "beats_incomplete"}, status=400
                )

        try:
            data = request.data
        except RecursionError:  # deeply nested JSON blows the parser stack
            return Response({"detail": "Body is nested too deeply."}, status=400)
        if not isinstance(data, dict):
            return Response({"detail": "Body must be a JSON object."}, status=400)
        answer = data.get("answer")
        time_spent = data.get("time_spent_sec", 0)
        hint = data.get("hint_level_used", 0)
        for value, high in ((time_spent, 86400), (hint, 5)):
            if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= high:
                return Response({"detail": "Invalid time_spent_sec or hint_level_used."}, status=400)
        confidence = data.get("confidence")  # optional 1-4 tap (ADR-P02-002)
        if confidence is not None and (
            isinstance(confidence, bool) or not isinstance(confidence, int) or not 1 <= confidence <= 4
        ):
            return Response({"detail": "confidence must be 1 to 4."}, status=400)
        if _too_deep(answer):
            return Response({"detail": "answer is nested too deeply."}, status=400)
        try:
            size = len(json.dumps(answer).encode("utf-8"))
        except (TypeError, ValueError, RecursionError):
            return Response({"detail": "answer must be JSON."}, status=400)
        if size > MAX_ANSWER_BYTES:
            return Response({"detail": "answer is too large (limit 16 KB)."}, status=400)
        if card.card_type == "quiz" and _quiz_variant(card) == "mcq" and (
            isinstance(answer, bool) or not isinstance(answer, int) or not 0 <= answer <= 3
        ):
            return Response({"detail": "Quiz cards require an option number (0-3)."}, status=400)
        if card.card_type == "action" and (not answer or (isinstance(answer, str) and not answer.strip())):
            return Response({"detail": "Action cards require a submission."}, status=400)

        # Correctness comes only from the server grader; client-sent values are ignored.
        is_correct, feedback, score, result, result_ar = None, None, None, None, None
        if card.card_type == "quiz":
            try:
                result = card_grading.grade(card.details or {}, card.variant, answer)
            except card_grading.InvalidAnswer:
                return Response({"detail": "Answer has the wrong shape for this card."}, status=400)
            except card_grading.InvalidCardDetails:
                if _quiz_variant(card) != "mcq":
                    return Response({"detail": "This card cannot be graded."}, status=400)
                result = None  # only an old mcq card with just correctAnswer keeps the legacy check below
            except Exception:  # never a 500 and never a partial write
                logger.warning("journey grade failed for card %s", card.id)
                return Response({"detail": "This card cannot be graded."}, status=400)
            if result is not None:
                is_correct, score = result["correct"], result["score"]
                feedback = result["explanation"] or ""
                if card.details_ar:
                    try:  # Arabic texts only; correctness always comes from the main details
                        result_ar = card_grading.grade(card.details_ar, card.variant, answer)
                    except Exception:
                        logger.warning("journey arabic grade failed for card %s", card.id)
                        result_ar = None
            else:
                correct = (card.details or {}).get("correctAnswer")
                if correct is not None:
                    is_correct = answer == correct
                    feedback = (card.details or {}).get("explanation", "")
                    score = 1.0 if is_correct else 0.0

        with transaction.atomic():
            # Row lock: parallel attempts by one learner run one after another, so counts stay right.
            enrollment = CourseEnrollment.objects.select_for_update().get(pk=enrollment.pk)
            now = timezone.now()
            hint_weight, weights_mode = 1.0, "off"
            if flag_on("HINT_LADDERS_ENABLED"):
                # P27-04a: the server counts hints. The client value is ignored completely.
                hint, worked = hint_ladder.level_and_worked(request.user, card)
                hint_weight, weights_mode = hint_weights.weight_for(hint, worked), hint_weights_mode()
            attempt = CardAttempt.objects.create(
                enrollment=enrollment, card=card, answer=answer, is_correct=is_correct,
                score=score, time_spent_sec=time_spent, hint_level_used=hint, result=result,
            )
            mastery_delta = None  # no concept or not graded: no update
            if card.concept_id and score is not None:
                mastery_delta = concept_mastery.record_attempt(
                    request.user, card.concept, attempt.id, score, confidence,
                    weight=hint_weight if weights_mode == "live" else 1.0,
                )
                if weights_mode == "shadow":  # real p_mastery above is unchanged; weighted value goes aside
                    hint_shadow.write_shadow(request.user, card.concept, attempt.id, hint_weight)
            progress, _ = CardProgress.objects.get_or_create(enrollment=enrollment, card=card)
            if progress.first_attempt_correct is None:
                progress.first_attempt_correct = is_correct
            if not progress.is_revealed:
                progress.is_revealed, progress.revealed_at = True, now
            progress.is_completed, progress.completed_at = True, now
            progress.user_answer, progress.is_correct = answer, is_correct
            progress.attempts += 1
            progress.time_spent_sec += time_spent
            progress.last_attempt_at = now
            progress.save()
            enrollment.update_progress()  # saves only the fields it changes (update_fields)
            done = []
            lesson_state = (
                journey_service.recompute(request.user, card.lesson, newly_completed=done)
                if card.lesson_id else None
            )

        self._emit_events(request.user, course, card, attempt, score, is_correct, hint, time_spent, done)
        nxt = journey_service.next_card(course, request.user)
        next_step = None if result is None else dict(result["next_step"])
        review_id = None
        if is_correct is False:  # P02 S2 T06: link back to the teaching card (flag off: None)
            review_id = learn_mastery_ux.review_card_id(card)
            if next_step is not None and review_id is not None:
                next_step["target_id"] = review_id
        return Response({
            "card_id": card.id,
            "is_correct": is_correct,
            "score": score,
            "feedback": feedback,
            "attempts": progress.attempts,
            "lesson": None if lesson_state is None else {
                "id": card.lesson_id, "status": lesson_state["status"], "mastery": lesson_state["mastery"],
            },
            "next_card_id": nxt.id if nxt else None,
            "per_option_feedback": None if result is None else result["per_option_feedback"],
            "next_step": next_step,
            "review_card_id": review_id,
            "explanation": None if result is None else result["explanation"],
            "per_option_feedback_ar": None if result_ar is None else result_ar["per_option_feedback"],
            "explanation_ar": None if result_ar is None else result_ar["explanation"],
            "mastery_delta": mastery_delta,
        })
