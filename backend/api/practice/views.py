"""
Practice API — browse the problem bank, fetch a problem to solve, and submit
an attempt that is evaluated by the shared AI service and rewarded through the
shared gamification service.
"""

import json
import logging
import uuid

from django.conf import settings
from rest_framework.throttling import UserRateThrottle
from rest_framework.generics import ListAPIView, RetrieveAPIView
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework import status
from rest_framework.exceptions import ValidationError

from api.courses.serializers import get_lang
from services import ai_budget, entitlements
from services.ai_service import get_ai_service, TaskType
from services.gamification_service import get_gamification_service

from .models import PracticeProblem, PracticeAttempt
from .serializers import (
    PracticeProblemListSerializer,
    PracticeProblemDetailSerializer,
    PracticeProblemStaffDetailSerializer,
    PracticeAttemptSerializer,
)


def _normalize(text):
    """Case-insensitive compare with all whitespace runs collapsed."""
    return " ".join((text or "").split()).casefold()

logger = logging.getLogger(__name__)

MAX_SUBMISSION_CHARS = 5000


class PracticeSubmitThrottle(UserRateThrottle):
    """Per-user limit on submit, so answers cannot be guessed fast. Rate: settings.PRACTICE_SUBMIT_THROTTLE_RATE."""
    scope = "practice_submit"

    def get_rate(self):
        return getattr(settings, "PRACTICE_SUBMIT_THROTTLE_RATE", "30/min")


class PracticeProblemListView(ListAPIView):
    """GET /api/v1/practice/problems/ — browse active problems, filterable."""

    serializer_class = PracticeProblemListSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        qs = PracticeProblem.objects.filter(is_active=True)
        params = self.request.query_params
        if params.get("difficulty"):
            qs = qs.filter(difficulty=params["difficulty"])
        if params.get("problem_type"):
            qs = qs.filter(problem_type=params["problem_type"])
        if params.get("domain"):
            try:
                domain_id = int(params["domain"])
            except ValueError:
                raise ValidationError({"domain": "domain must be a whole number"})
            qs = qs.filter(domain_id=domain_id)
        if params.get("language"):
            qs = qs.filter(language=params["language"])
        search = params.get("search")
        if search:
            from django.db.models import Q
            qs = qs.filter(
                Q(title__icontains=search)
                | Q(title_ar__icontains=search)
                | Q(prompt__icontains=search)
            )
        return qs.select_related("domain", "course")


class PracticeProblemDetailView(RetrieveAPIView):
    """GET /api/v1/practice/problems/<id>/ — fetch a single problem to solve."""

    serializer_class = PracticeProblemDetailSerializer
    permission_classes = [AllowAny]
    queryset = PracticeProblem.objects.filter(is_active=True).select_related("domain", "course")

    def get_serializer_class(self):
        # Only staff see expected_output; learners never do.
        if getattr(self.request.user, "is_staff", False):
            return PracticeProblemStaffDetailSerializer
        return PracticeProblemDetailSerializer


class PracticeSubmitView(APIView):
    """
    POST /api/v1/practice/problems/<id>/submit/
    Body: { submission: str, output?: str }
    Evaluates the submission with the shared AI service, records a
    PracticeAttempt, and awards XP via the shared gamification service.
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [PracticeSubmitThrottle]

    def post(self, request, problem_id):
        user = request.user
        submission = (request.data.get("submission") or "").strip()
        # Any client-sent "output" or "passed" is ignored: the server never trusts a client result.

        if not submission:
            return Response(
                {"error": "submission is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if len(submission) > MAX_SUBMISSION_CHARS:
            return Response(
                {"error": f"submission is too long (max {MAX_SUBMISSION_CHARS} characters)"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            problem = PracticeProblem.objects.get(id=problem_id, is_active=True)
        except PracticeProblem.DoesNotExist:
            return Response({"error": "Problem not found"}, status=status.HTTP_404_NOT_FOUND)

        # P13B-S2-T04: one entitlement call. Flag entitlements.enforce off (default) does nothing; on, 402 when not granted or the daily limit is used up.
        entitlements.enforce(
            user, "practice.items_per_day", units=1, idempotency_key=f"practice-submit:{uuid.uuid4().hex}"
        )

        is_ar = get_lang(self.context()) == "ar"
        if problem.problem_type == "coding":
            # No sandbox yet and learner code is never run on the server: practice only, no pass, no XP.
            evaluation = {
                "score": 0, "passed": False, "ungraded": True, "practice_only": True,
                "strengths": [], "improvements": [], "next_steps": [],
                "feedback": (
                    "التمارين البرمجية للتدريب فقط ولا تُقيَّم على الخادم الآن."
                    if is_ar
                    else "Coding practice is not graded yet. It is practice only."
                ),
            }
        elif problem.expected_output.strip():
            # A stored final answer exists: compare it on the server.
            ok = _normalize(submission) == _normalize(problem.expected_output)
            evaluation = {
                "score": 100 if ok else 0, "passed": ok,
                "strengths": [], "improvements": [], "next_steps": [],
                "feedback": (
                    ("إجابة صحيحة." if ok else "الإجابة غير صحيحة.")
                    if is_ar
                    else ("Correct answer." if ok else "That answer is not correct.")
                ),
            }
        else:
            evaluation = self._evaluate(problem, submission, is_ar)
        if evaluation is not None:
            evaluation["graded_by"] = "server"
        if evaluation is None:  # no real answer: same typed 503 as the coach, nothing saved
            return Response(
                {"code": "ai_unavailable", "detail": "The AI coach is not available right now. Please try again."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        # EDU-O19-PRACTICE-STD: the server decides "passed" from the problem's pass_score; the AI's
        # own flag is ignored. An answer that could not be evaluated never passes.
        evaluation["passed"] = (not evaluation.get("unevaluated")) and evaluation["score"] >= problem.pass_score

        # XP only on the first pass of a problem: a repeat pass earns nothing.
        already_passed = PracticeAttempt.objects.filter(
            user=user, problem=problem, passed=True
        ).exists()

        attempt = PracticeAttempt.objects.create(
            user=user,
            problem=problem,
            submission=submission,
            output="",
            score=evaluation["score"],
            passed=evaluation["passed"],
            feedback=evaluation["feedback"],
            evaluation=evaluation,
            xp_awarded=0,
        )

        # Award XP only on a passing attempt, scaled to score, capped at the
        # problem's reward. Idempotent per attempt via source_id.
        xp_awarded = 0
        if evaluation["passed"] and not already_passed:
            amount = max(1, round(problem.xp_reward * evaluation["score"] / 100))
            try:
                result = get_gamification_service().award_xp(
                    user=user,
                    source="practice_problem",
                    amount=amount,
                    source_id=attempt.id,
                    source_type="practice_attempt",
                    description=f"Practice: {problem.title}",
                )
                xp_awarded = result.get("xp_awarded", 0)
            except Exception as e:  # never let gamification break the response
                logger.error(f"Practice XP award failed: {e}")

        if xp_awarded:
            attempt.xp_awarded = xp_awarded
            attempt.save(update_fields=["xp_awarded", "updated_at"])

        data = PracticeAttemptSerializer(attempt).data
        return Response(data, status=status.HTTP_201_CREATED)

    # DRF APIView exposes request; wrap for get_lang(context) signature.
    def context(self):
        return {"request": self.request}

    def _evaluate(self, problem, submission, is_ar):
        lang_line = (
            "Respond in Arabic." if is_ar else "Respond in English."
        )
        full_submission = submission

        prompt = f"""Evaluate this learner's practice submission.

Problem: {problem.title}
Type: {problem.problem_type}
Difficulty: {problem.difficulty}
Instructions: {problem.prompt}
Objective: {problem.objective or 'Not stated.'}
Completion criteria: {problem.completion_criteria or 'Not stated.'}
Evaluation guidance: {problem.evaluation_guidance or 'Assess correctness, clarity, and understanding.'}

Learner submission:
{full_submission}

{lang_line}
Return ONLY JSON:
{{
  "score": <0-100>,
  "passed": <true if score >= {problem.pass_score}>,
  "strengths": ["..."],
  "improvements": ["..."],
  "feedback": "constructive paragraph",
  "next_steps": ["..."]
}}
Be fair and encouraging. Judge understanding, not perfection."""

        try:
            ai = get_ai_service()
            with ai_budget.for_user(self.request.user.id):  # T-05c per-user daily cap
                response = ai._call_api(
                    prompt=prompt,
                    task_type=TaskType.EVALUATION,
                    max_tokens=1200,
                    temperature=0.3,
                )
            if not (response or "").strip():  # cap reached, count unknown, or AI down
                return None
            return self._parse(response)
        except Exception as e:
            logger.error(f"Practice evaluation failed: {e}")
            return {
                "score": 50,
                "passed": False,
                "unevaluated": True,
                "strengths": [],
                "improvements": [],
                "feedback": (
                    "تعذّر تقييم إجابتك بالكامل الآن. حاول مرة أخرى."
                    if is_ar
                    else "Your submission could not be fully evaluated right now. Please try again."
                ),
                "next_steps": [],
            }

    @staticmethod
    def _parse(response):
        try:
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                response = response.split("```")[1].split("```")[0]
            start = response.find("{")
            end = response.rfind("}") + 1
            if start >= 0 and end > start:
                data = json.loads(response[start:end])
                if data.get("score") is None:
                    raise ValueError("no score")  # EDU-O19-PRACTICE-STD: no score is not an evaluation
                data["score"] = max(0, min(100, int(data["score"])))
                data.setdefault("passed", data["score"] >= 60)
                data["passed"] = bool(data["passed"])
                data.setdefault("strengths", [])
                data.setdefault("improvements", [])
                data.setdefault("feedback", "")
                data.setdefault("next_steps", [])
                return data
        except (json.JSONDecodeError, ValueError, TypeError):
            pass
        return {
            "score": 50,
            "passed": False,
            "unevaluated": True,
            "strengths": [],
            "improvements": [],
            "feedback": (response or "")[:500],
            "next_steps": [],
        }


class PracticeHistoryView(ListAPIView):
    """GET /api/v1/practice/history/ — the current user's recent attempts."""

    serializer_class = PracticeAttemptSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            PracticeAttempt.objects.filter(user=self.request.user)
            .select_related("problem")[:50]
        )
