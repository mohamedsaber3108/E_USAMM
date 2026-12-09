"""
AI Workspace Views - Chat, Evaluate, Hint endpoints.
"""

import json
import logging
import uuid
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from django.utils import timezone

from api.courses.models import Course, Card, CardAttempt, CardProgress, CourseEnrollment
from .models import WorkspaceSession, CourseTemplate
from .templates import get_template_for_course, build_context_prompt
from services.ai_service import get_ai_service, TaskType
from services.ai_context import get_ai_context_service
from services.card_public import public_details, strip_server_only
from services import ai_budget, entitlements
from api.programs import masar_settings
from api.core.throttles import WorkspaceHintThrottle

logger = logging.getLogger(__name__)

# Hint levels: 1=gentle, 2=moderate, 3=strong. The server decides the level.
HINT_LEVEL_MIN = 1
HINT_LEVEL_MAX = 3
HINT_L2_MIN_ATTEMPTS = 1      # at least one attempt on the card
HINT_L3_MIN_ATTEMPTS = 3
HINT_L2_MIN_SECONDS = 300     # seconds since the first attempt (needs 1+ attempt)
HINT_L3_MIN_SECONDS = 900


def server_hint_level(user, card, session):
    """Level from the learner's attempts on this card and the time since the first one."""
    attempts_qs = CardAttempt.objects.filter(enrollment__user=user, card=card)
    count = max(attempts_qs.count(), session.attempts or 0)
    level = HINT_LEVEL_MIN
    if count >= HINT_L3_MIN_ATTEMPTS:
        level = 3
    elif count >= HINT_L2_MIN_ATTEMPTS:
        level = 2
    first = attempts_qs.order_by("created_at").first()
    if first is not None:
        elapsed = (timezone.now() - first.created_at).total_seconds()
        if elapsed >= HINT_L3_MIN_SECONDS:
            level = 3
        elif elapsed >= HINT_L2_MIN_SECONDS:
            level = max(level, 2)
    return min(level, HINT_LEVEL_MAX)


class WorkspaceChatView(APIView):
    """
    POST /api/v1/workspace/<card_id>/chat/
    Send a message to AI workspace and get contextual response.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request, card_id):
        user = request.user
        message = request.data.get("message", "").strip()
        if not message:
            return Response({"error": "Message required"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            card = Card.objects.select_related("course", "course__category").get(id=card_id)
        except Card.DoesNotExist:
            return Response({"error": "Card not found"}, status=status.HTTP_404_NOT_FOUND)

        # P13B: one entitlement call. Flag entitlements.enforce off (default) does nothing; on, a missing grant or a used-up daily limit raises a 402.
        usage_key = f"ws-chat:{uuid.uuid4().hex}"
        # P22-A4: cohort settings, role "tutor". Does nothing while masar.programs is off.
        ticket = masar_settings.enter(user, "tutor")
        try:
            entitlements.enforce(user, "ai.masar.messages_per_day", units=1, idempotency_key=usage_key)
        except Exception:
            masar_settings.refund(user, ticket)
            raise

        # Get or create workspace session
        session, created = WorkspaceSession.objects.get_or_create(
            user=user,
            card=card,
            defaults={"course": card.course},
        )

        # Add user message
        session.add_message("user", message)

        # Build context-aware prompt
        context = self._build_context(user, card, session)
        system_prompt = context["system_prompt"]

        # Build conversation for AI
        conversation = self._format_conversation(session.messages[-10:])  # Last 10 messages
        full_prompt = f"{conversation}\n\nUser: {message}\n\nAssistant:"

        # Call AI
        ai_service = get_ai_service()
        try:
            with ai_budget.for_user(request.user.id):  # T-05c per-user daily cap
                response = ai_service._call_api(
                    prompt=full_prompt,
                    task_type=TaskType.TUTOR_RESPONSE,
                    max_tokens=1500,
                    temperature=0.7,
                    system_prompt=system_prompt,
                )
        except Exception as e:
            logger.error(f"AI call failed: {e}")
            # Masar flag off: same fallback text (200) as main. Enforcing: no answer, so the unit is given back below.
            response = "" if masar_settings.enforcing(user) else "I'm having trouble connecting right now. Please try again in a moment."

        # No real answer (cap reached, count unknown, or AI down): same typed 503 as the coach.
        if not (response or "").strip():
            entitlements.refund_usage(usage_key)  # no answer given, give the unit back (no-op when nothing was counted)
            masar_settings.refund(user, ticket)
            return Response(
                {"code": "ai_unavailable", "detail": "The AI coach is not available right now. Please try again."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        # Save AI response
        session.add_message("assistant", response)

        return Response({
            "response": response,
            "session_id": session.id,
            "message_count": len(session.messages),
        })

    def _build_context(self, user, card, session):
        """Build context-aware system prompt."""
        template = get_template_for_course(card.course)
        context_prompt = build_context_prompt(user, card, session)

        system_prompt = f"""{template['system_prompt']}

{context_prompt}

Guidelines:
- Be encouraging and supportive. Mistakes are learning opportunities.
- Never give away answers directly. Guide the learner toward understanding.
- Never state the correct option or answer.
- Keep responses concise but helpful (2-4 paragraphs max).
- Use the user's language (respond in Arabic if they write in Arabic).
- Reference specific card content when relevant.
- If the user is stuck, offer graduated hints."""

        return {"system_prompt": system_prompt}

    def _format_conversation(self, messages):
        """Format message history for the AI prompt."""
        lines = []
        for msg in messages[:-1]:  # Exclude the latest user message (already in prompt)
            role = "User" if msg["role"] == "user" else "Assistant"
            lines.append(f"{role}: {msg['content']}")
        return "\n".join(lines) if lines else ""


class WorkspaceEvaluateView(APIView):
    """
    POST /api/v1/workspace/<card_id>/evaluate/
    Submit an answer for AI evaluation with scoring and feedback.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request, card_id):
        user = request.user
        answer = request.data.get("answer", "").strip()
        code = request.data.get("code", "")
        output = request.data.get("output", "")

        if not answer and not code:
            return Response({"error": "Answer or code required"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            card = Card.objects.select_related("course", "course__category").get(id=card_id)
        except Card.DoesNotExist:
            return Response({"error": "Card not found"}, status=status.HTTP_404_NOT_FOUND)

        # Get workspace session
        session, _ = WorkspaceSession.objects.get_or_create(
            user=user, card=card, defaults={"course": card.course}
        )

        # Build evaluation prompt
        template = get_template_for_course(card.course)
        submission = code if code else answer
        if output:
            submission += f"\n\n--- Output ---\n{output}"

        eval_prompt = f"""Evaluate this student submission for the following card:

Card Title: {card.title}
Card Type: {card.card_type}
Card Content/Instructions: {card.content}
Card Details: {json.dumps(card.details, ensure_ascii=False)}
Course: {card.course.title}
Difficulty: {card.course.difficulty}

Student Submission:
{submission}

Previous attempts on this card: {session.attempts}

Provide evaluation as JSON:
{{
    "score": <0-100>,
    "passed": <true/false>,
    "strengths": ["what the student did well"],
    "improvements": ["what could be better"],
    "feedback": "detailed constructive feedback paragraph",
    "next_steps": ["concrete suggestions for improvement"],
    "xp_awarded": <points to award based on quality, max {card.points}>
}}

Evaluation criteria: {json.dumps(template.get('evaluation_criteria', []))}
Be fair but encouraging. Score based on understanding demonstrated, not perfection."""

        ai_service = get_ai_service()
        try:
            with ai_budget.for_user(request.user.id):  # T-05c per-user daily cap
                response = ai_service._call_api(
                    prompt=eval_prompt,
                    task_type=TaskType.EVALUATION,
                    max_tokens=1500,
                    temperature=0.3,
                    system_prompt=template["system_prompt"],
                )
            if not (response or "").strip():  # cap reached, count unknown, or AI down
                return Response(
                    {"code": "ai_unavailable", "detail": "The AI coach is not available right now. Please try again."},
                    status=status.HTTP_503_SERVICE_UNAVAILABLE,
                )
            evaluation = self._parse_evaluation(response, card.points)
        except Exception as e:
            logger.error(f"Evaluation failed: {e}")
            evaluation = {
                "score": 50,
                "passed": True,
                "strengths": ["Submitted an answer"],
                "improvements": ["Could not evaluate fully at this time"],
                "feedback": "Your submission was received. Please try again for detailed feedback.",
                "next_steps": [],
                "xp_awarded": card.points // 2,
            }

        # Update session
        session.attempts += 1
        session.score = evaluation["score"]
        session.feedback_summary = evaluation["feedback"]
        if session.best_score is None or evaluation["score"] > session.best_score:
            session.best_score = evaluation["score"]
        session.save(update_fields=["attempts", "score", "feedback_summary", "best_score", "updated_at"])

        # Update CardProgress if passed
        if evaluation["passed"]:
            self._update_progress(user, card, evaluation)

        # Save in conversation
        session.add_message("user", f"[Submission]: {submission[:500]}")
        session.add_message("assistant", f"[Evaluation]: {evaluation['feedback']}")

        return Response({
            "evaluation": strip_server_only(evaluation),  # AI JSON may echo an answer key
            "attempts": session.attempts,
            "best_score": session.best_score,
        })

    def _parse_evaluation(self, response, max_points):
        """Parse AI evaluation response."""
        try:
            # Try to extract JSON
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                response = response.split("```")[1].split("```")[0]

            start = response.find("{")
            end = response.rfind("}") + 1
            if start >= 0 and end > start:
                data = json.loads(response[start:end])
                # Clamp values
                data["score"] = max(0, min(100, data.get("score", 50)))
                data["xp_awarded"] = max(0, min(max_points, data.get("xp_awarded", 0)))
                data.setdefault("passed", data["score"] >= 40)
                data.setdefault("strengths", [])
                data.setdefault("improvements", [])
                data.setdefault("feedback", "")
                data.setdefault("next_steps", [])
                return data
        except (json.JSONDecodeError, ValueError):
            pass

        return {
            "score": 50,
            "passed": True,
            "strengths": [],
            "improvements": [],
            "feedback": response[:500],
            "next_steps": [],
            "xp_awarded": max_points // 2,
        }

    def _update_progress(self, user, card, evaluation):
        """Update CardProgress and award XP."""
        try:
            enrollment = CourseEnrollment.objects.get(user=user, course=card.course)
            progress, created = CardProgress.objects.get_or_create(
                enrollment=enrollment,
                card=card,
                defaults={"is_revealed": True, "revealed_at": timezone.now()},
            )
            if not progress.is_completed:
                progress.is_completed = True
                progress.completed_at = timezone.now()
                progress.user_answer = {"score": evaluation["score"], "xp": evaluation["xp_awarded"]}
                progress.is_correct = evaluation["score"] >= 70
                progress.save()
                enrollment.update_progress()
        except CourseEnrollment.DoesNotExist:
            pass


class WorkspaceHintView(APIView):
    """
    POST /api/v1/workspace/<card_id>/hint/
    Get a graduated hint without revealing the answer.
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [WorkspaceHintThrottle]  # each hint is a paid AI call

    def post(self, request, card_id):
        user = request.user
        lang = request.query_params.get("lang") or request.headers.get("Accept-Language", "en")[:2]
        is_arabic = lang == "ar"

        try:
            card = Card.objects.select_related("course").get(id=card_id)
        except Card.DoesNotExist:
            return Response({"error": "Card not found"}, status=status.HTTP_404_NOT_FOUND)

        session, _ = WorkspaceSession.objects.get_or_create(
            user=user, card=card, defaults={"course": card.course}
        )

        # The server picks the level. The client may only ask for a lower one.
        hint_level = server_hint_level(user, card, session)
        # P22-A4: cohort tutor strictness caps the level; the request can only ask for lower. No-op while masar.programs is off.
        masar_settings.enter(user, "tutor", count=False)
        hint_level = masar_settings.max_hint_level(user, hint_level)
        requested = request.data.get("level")
        if isinstance(requested, int) and not isinstance(requested, bool) and 1 <= requested < hint_level:
            hint_level = requested
        logger.info(
            "hint level chosen user=%s card=%s requested=%s level=%s",
            user.id, card.id, requested, hint_level,
        )

        hint_instructions = {
            1: "Give a very subtle hint. Ask a guiding question that points the student in the right direction without revealing anything specific.",
            2: "Give a moderate hint. Explain the general approach or concept needed, but don't give the specific answer.",
            3: "Give a strong hint. Break down the problem into steps and explain most of the approach, but leave the final connection for the student to make.",
        }

        # Use Arabic content if available and language is Arabic
        card_content = card.content_ar if is_arabic and card.content_ar else card.content
        card_details = public_details(
            card.card_type, card.details_ar if is_arabic and card.details_ar else card.details
        )

        lang_instruction = "You MUST respond entirely in Arabic (العربية). Keep technical terms in English but explain everything in Arabic." if is_arabic else "Respond in English."

        prompt = f"""Card Title: {card.title}
Card Content: {card_content}
Card Details: {json.dumps(card_details, ensure_ascii=False)}
Card Type: {card.card_type}
Course: {card.course.title}
Student's previous attempts: {session.attempts}

{hint_instructions.get(hint_level, hint_instructions[1])}

{lang_instruction}
Keep the hint concise (2-3 sentences max). Be encouraging."""

        system_prompt = "أنت مدرس مساعد تقدم تلميحات للطلاب. لا تعطِ الإجابة مباشرة أبداً. لا تذكر الخيار الصحيح أو الإجابة الصحيحة أبداً. أجب بالعربية." if is_arabic else "You are a helpful tutor giving hints to students. Never give the answer directly. Never state the correct option or answer."

        ai_service = get_ai_service()
        try:
            with ai_budget.for_user(request.user.id):  # T-05c per-user daily cap
                hint = ai_service._call_api(
                    prompt=prompt,
                    task_type=TaskType.TUTOR_RESPONSE,
                    max_tokens=300,
                    temperature=0.5,
                    system_prompt=system_prompt,
                )
            if not (hint or "").strip():  # cap reached, count unknown, or AI down
                return Response(
                    {"code": "ai_unavailable", "detail": "The AI coach is not available right now. Please try again."},
                    status=status.HTTP_503_SERVICE_UNAVAILABLE,
                )
        except Exception as e:
            hint = "فكّر فيما تطلبه البطاقة منك. راجع المفاهيم الأساسية وحاول تقسيم المشكلة إلى أجزاء أصغر." if is_arabic else "Think about what the card is asking you to demonstrate. Review the key concepts and try breaking the problem into smaller parts."

        session.add_message("system", f"[Hint L{hint_level}]: {hint}")

        return Response({
            "hint": hint,
            "level": hint_level,
            "max_level": 3,
        })


class WorkspaceHistoryView(APIView):
    """
    GET /api/v1/workspace/<card_id>/history/
    Get conversation history for a card.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request, card_id):
        try:
            session = WorkspaceSession.objects.get(user=request.user, card_id=card_id)
            return Response({
                "messages": session.messages,
                "attempts": session.attempts,
                "score": session.score,
                "best_score": session.best_score,
                "feedback_summary": session.feedback_summary,
            })
        except WorkspaceSession.DoesNotExist:
            return Response({
                "messages": [],
                "attempts": 0,
                "score": None,
                "best_score": None,
                "feedback_summary": "",
            })

    def delete(self, request, card_id):
        """Clear conversation history (start fresh)."""
        WorkspaceSession.objects.filter(user=request.user, card_id=card_id).update(
            messages=[], is_active=True
        )
        return Response({"status": "cleared"})
