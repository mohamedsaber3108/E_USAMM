"""P02: Module Mastery Check API under /api/v1/courses/<slug>/journey/modules/<module_id>/mastery-check/.

Check order: auth -> 401, JOURNEY_V2_ENABLED off -> 404, MASTERY_CHECK_ENABLED off -> 404, course missing or v1
-> 404, not enrolled -> 403, module missing -> 404, locked lesson -> 423.
Learner responses never carry answer keys: items go through card_public, results carry only
correct, score and the explanation (as the single-card attempt endpoint does).
"""

import logging

from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.response import Response

from services import card_grading, concept_mastery, journey_service, mastery_check

from .models import Card, CardAttempt, CourseEnrollment, CourseModule, ModuleMasteryCheck
from .views_journey import MAX_ANSWER_BYTES, JourneyBaseView, _too_deep

import json

logger = logging.getLogger(__name__)


class MasteryCheckBase(JourneyBaseView):
    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not mastery_check.enabled():
            raise Http404

    def load_module(self, request, slug, module_id):
        """Return (course, enrollment, module) or an error Response as the first value."""
        course, enrollment = self.load(request, slug)
        if enrollment is None:
            return self.not_enrolled(), None, None
        module = get_object_or_404(CourseModule, id=module_id, course=course, active=True)
        return course, enrollment, module


def _items(check):
    by_id = {c.id: c for c in Card.objects.filter(id__in=check.item_ids).select_related("concept")}
    return [by_id[i] for i in check.item_ids if i in by_id]


def _summary(check, with_items=False):
    data = {
        "check_id": check.id,
        "module_id": check.module_id,
        "status": check.status,
        "score": check.score,
        "threshold": check.threshold,
        "passed": check.status == "passed",
        "remediation": check.remediation or None,
    }
    if with_items:
        data["items"] = [mastery_check.public_item(c) for c in _items(check)]
    return data


def _no_store(response):
    response["Cache-Control"] = "no-store"
    return response


class MasteryCheckView(MasteryCheckBase):
    """GET: where this learner stands on the module check (no items, no answers)."""

    http_method_names = ["get", "head", "options"]

    def get(self, request, slug, module_id):
        course, enrollment, module = self.load_module(request, slug, module_id)
        if enrollment is None:
            return course
        checks = list(enrollment.mastery_checks.filter(module=module))
        last_done = next((c for c in reversed(checks) if c.status != "open"), None)
        open_check = next((c for c in reversed(checks) if c.status == "open"), None)
        return _no_store(Response({
            "module_id": module.id,
            "threshold": mastery_check.threshold_for(module, course),
            "attempts": len(checks),
            "passed": any(c.status == "passed" for c in checks),
            "open_check_id": open_check.id if open_check else None,
            "last": _summary(last_done) if last_done else None,
        }))


class MasteryCheckStartView(MasteryCheckBase):
    """POST: open a check (or return the open one). A retry gets items the learner has not seen."""

    http_method_names = ["post", "options"]

    def post(self, request, slug, module_id):
        course, enrollment, module = self.load_module(request, slug, module_id)
        if enrollment is None:
            return course
        with transaction.atomic():
            enrollment = CourseEnrollment.objects.select_for_update().get(pk=enrollment.pk)
            checks = list(enrollment.mastery_checks.filter(module=module))
            open_check = next((c for c in checks if c.status == "open"), None)
            if open_check is None:
                try:
                    cards = mastery_check.pick_items(
                        mastery_check.module_pool(module), mastery_check._used_counts(enrollment, module)
                    )
                except mastery_check.NotEnoughItems as exc:
                    return Response(
                        {"detail": "This module has no mastery check yet.", "code": exc.code}, status=409
                    )
                for card in cards:
                    allowed, reason = journey_service.can_access(request.user, card)
                    if not allowed:
                        return self.locked(reason)
                open_check = ModuleMasteryCheck.objects.create(
                    enrollment=enrollment, module=module, item_ids=[c.id for c in cards],
                    threshold=mastery_check.threshold_for(module, course),
                )
                checks.append(open_check)
        data = _summary(open_check, with_items=True)
        data["attempt_no"] = len(checks)
        return _no_store(Response(data))


class MasteryCheckSubmitView(MasteryCheckBase):
    """POST {"answers": {"<card id>": answer}}: grade on the server. Once per check."""

    http_method_names = ["post", "options"]

    def post(self, request, slug, module_id, check_id):
        try:
            length = int(request.META.get("CONTENT_LENGTH") or 0)
        except ValueError:
            length = 0
        if length > mastery_check.MAX_BODY_BYTES:
            return Response({"detail": "Request body is too large."}, status=413)
        course, enrollment, module = self.load_module(request, slug, module_id)
        if enrollment is None:
            return course
        try:
            data = request.data
        except RecursionError:
            return Response({"detail": "Body is nested too deeply."}, status=400)
        answers = data.get("answers") if isinstance(data, dict) else None
        if not isinstance(answers, dict):
            return Response({"detail": "Body must be {\"answers\": {card id: answer}}."}, status=400)
        for value in answers.values():
            if _too_deep(value):
                return Response({"detail": "An answer is nested too deeply."}, status=400)
            try:
                size = len(json.dumps(value).encode("utf-8"))
            except (TypeError, ValueError, RecursionError):
                return Response({"detail": "Answers must be JSON."}, status=400)
            if size > MAX_ANSWER_BYTES:
                return Response({"detail": "An answer is too large (limit 16 KB)."}, status=400)

        with transaction.atomic():
            enrollment = CourseEnrollment.objects.select_for_update().get(pk=enrollment.pk)
            check = get_object_or_404(
                ModuleMasteryCheck.objects.select_for_update(), id=check_id, enrollment=enrollment, module=module
            )
            if check.status != "open":
                return Response(
                    {"detail": "This check was already submitted.", "code": "already_submitted"}, status=409
                )
            cards = _items(check)
            if set(answers) - {str(c.id) for c in cards}:
                return Response({"detail": "An answer is for a card that is not in this check."}, status=400)
            try:
                graded = mastery_check.grade_items(cards, answers)
            except card_grading.InvalidAnswer:
                return Response({"detail": "An answer has the wrong shape for its card."}, status=400)
            except Exception:  # never a 500 and never a partial write
                logger.warning("mastery check grade failed for check %s", check.id)
                return Response({"detail": "This check cannot be graded."}, status=400)

            results = []
            for card, result in graded:
                score = 0.0 if result is None else result["score"]
                if result is not None:
                    attempt = CardAttempt.objects.create(
                        enrollment=enrollment, card=card, answer=answers[str(card.id)],
                        is_correct=result["correct"], score=score, result=result,
                    )
                    if card.concept_id:
                        concept_mastery.record_attempt(request.user, card.concept, attempt.id, score)
                results.append({
                    "card_id": card.id,
                    "correct": bool(result and result["correct"]),
                    "score": score,
                    "explanation": None if result is None else result["explanation"],
                })
            total = sum(r["score"] for r in results) / len(results)
            passed = total >= check.threshold
            check.score, check.status, check.submitted_at = total, "passed" if passed else "failed", timezone.now()
            if not passed:
                group = mastery_check.weakest_group(graded, request.user)
                check.weakest_concept_id = group[1] if group[0] == "c" else None
                plan = mastery_check.plan_remediation(
                    module, group, set(check.item_ids), mastery_check._used_counts(enrollment, module)
                )
                plan["weakest"] = {"type": "concept" if group[0] == "c" else "lesson", "id": group[1]}
                check.remediation = plan
            check.save()
        data = _summary(check)
        data["items"] = results
        return _no_store(Response(data))
