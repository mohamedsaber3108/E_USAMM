"""
AI Coach Views - ViewSets for career coaching and tutoring sessions
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
import contextlib
import logging

from .models import CoachSession, TutorSession, AIInsight
from .serializers import (
    CoachSessionSerializer,
    CoachSessionListSerializer,
    CoachSessionCreateSerializer,
    CoachMessageSerializer,
    TutorSessionSerializer,
    TutorSessionListSerializer,
    TutorSessionCreateSerializer,
    TutorMessageSerializer,
    AIInsightSerializer,
    AIInsightListSerializer,
)
import uuid

from services import ai_budget, entitlements
from services.ai_service import COACH_FALLBACK_TEXT, get_ai_service
from services.ai_context import get_ai_context_service
from api.courses.models import Course, CourseEnrollment
from api.programs import masar_settings
from api.programs import flags as program_flags
from api.programs import masar_log
from api.programs import program_context
from services import ai_switches, ai_usage_log
from services import masar_pedagogy, p27_flags

logger = logging.getLogger(__name__)

# T-05d: the Masar chat page keeps its history on the server in one CoachSession per user.
MASAR_CHAT_TITLE = "masar-chat"
MASAR_CHAT_MAX_MESSAGES = 50  # stored cap
MASAR_CHAT_PROMPT_MESSAGES = 10  # sent to the AI
# Fixed texts the AI layer returns instead of a model answer (budget used up, AI switched off).
_NOT_AN_ANSWER = (ai_budget.BUDGET_REACHED_TEXT, ai_switches.SWITCHED_OFF_TEXT)


class CoachSessionViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing AI Career Coach sessions.
    """

    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Only return the current user's coach sessions"""
        if getattr(self, "swagger_fake_view", False):
            return CoachSession.objects.none()
        return CoachSession.objects.filter(user=self.request.user)

    def get_serializer_class(self):
        if self.action == "list":
            return CoachSessionListSerializer
        if self.action == "create":
            return CoachSessionCreateSerializer
        return CoachSessionSerializer

    def create(self, request, *args, **kwargs):
        """Create a new coach session"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        session = CoachSession.objects.create(
            user=request.user,
            session_type=serializer.validated_data.get("session_type", "general"),
            title=serializer.validated_data.get("title", ""),
        )

        # Link career goal if provided
        career_goal_id = serializer.validated_data.get("career_goal_id")
        if career_goal_id:
            from api.careers.models import CareerGoal

            try:
                session.career_goal = CareerGoal.objects.get(id=career_goal_id)
            except CareerGoal.DoesNotExist:
                pass

        # Link course if provided
        course_id = serializer.validated_data.get("course_id")
        if course_id:
            from api.courses.models import Course

            try:
                session.course = Course.objects.get(id=course_id)
            except Course.DoesNotExist:
                pass

        session.save()

        # Emit session started event
        try:
            from api.core.engines.event_bus import EventBus
            EventBus.emit('coach.session_started', event_type='coach.session_started', user=request.user, session=session, session_type=session.session_type)
        except Exception:
            pass

        result_serializer = CoachSessionSerializer(session)
        return Response(result_serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="message")
    def send_message(self, request, pk=None):
        """Send a message in the coach session"""
        session = self.get_object()

        serializer = CoachMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user_message = serializer.validated_data["message"]
        context = serializer.validated_data.get("context", {})

        # P22-A4: cohort settings, role "coach". Does nothing while masar.programs is off.
        ticket = masar_settings.enter(request.user, "coach")

        # Add user message to session
        user_msg = {
            "role": "user",
            "content": user_message,
            "timestamp": timezone.now().isoformat(),
        }
        session.messages.append(user_msg)

        # Generate the AI response via the real AIService (see _get_ai_response).
        try:
            with ai_budget.for_user(request.user.id):  # T-05c per-user daily cap
                ai_response = self._get_ai_response(session, user_message, context)
        except Exception:
            masar_settings.refund(request.user, ticket)  # AI call raised: give the unit back
            raise

        # No real answer (cap reached, count unknown, or AI down): same typed 503 as the chat view.
        if not (ai_response or "").strip() or ai_response.startswith(COACH_FALLBACK_TEXT):
            logger.warning("coach session: AI returned no answer (user_id=%s)", request.user.id)
            masar_settings.refund(request.user, ticket)
            return Response(
                {"code": "ai_unavailable", "detail": "The AI coach is not available right now. Please try again."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        # Add AI response to session
        ai_msg = {
            "role": "assistant",
            "content": ai_response,
            "timestamp": timezone.now().isoformat(),
        }
        session.messages.append(ai_msg)

        session.message_count = len(session.messages)
        session.save()

        # Emit feedback given event
        try:
            from api.core.engines.event_bus import EventBus
            EventBus.emit('coach.feedback_given', event_type='coach.feedback_given', user=request.user, session=session, message=user_message, response=ai_response)
        except Exception:
            pass

        return Response(
            {"message": ai_response, "session": CoachSessionSerializer(session).data}
        )

    def _get_ai_response(self, session, user_message, context):
        """
        Get AI response for the coach session using AIService.
        
        Context Injection Flow:
        1. Fetch course catalog via ai_context (Redis cached, 5 min TTL)
        2. Include user's enrollments and progress
        3. Include user's active learning paths
        4. Pass to AIService.coach_respond_with_course_detection()
        
        The AI receives full context to make intelligent E-USAM-only recommendations.
        """
        ai_service = get_ai_service()
        ai_context = get_ai_context_service()
        
        # Get comprehensive context for Masar (course catalog, user progress, learning paths)
        # This is Redis cached with 5-minute TTL via ai_context service
        try:
            coach_context = ai_context.get_coach_context(session.user_id)
            # Merge with any additional context passed in
            merged_context = {**coach_context, **context} if context else coach_context
        except Exception as e:
            logger.warning(f"Failed to get coach context for user {session.user_id}: {e}")
            merged_context = context or {}
        
        session_history = session.messages[-10:] if session.messages else []

        # Inject Arabic dialect policy for Arabic-language users
        user_lang = getattr(getattr(session.user, 'profile', None), 'language', 'en')
        if user_lang == 'ar':
            try:
                from services.dialect_policy import get_register_instruction
                dialect_instruction = get_register_instruction('coach_respond')
                merged_context['dialect_instruction'] = dialect_instruction
            except Exception:
                pass

        # Use enhanced method with course request detection
        result = ai_service.coach_respond_with_course_detection(
            session_history=session_history,
            user_message=user_message,
            context=merged_context,
            user=session.user,
        )
        
        return result.get("response", "")

    @action(detail=False, methods=["get"], url_path="active")
    def get_active(self, request):
        """Get user's active coach sessions"""
        active = self.get_queryset().filter(active=True)
        serializer = CoachSessionListSerializer(active, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["post"], url_path="close")
    def close_session(self, request, pk=None):
        """Close a coach session"""
        session = self.get_object()
        session.active = False
        session.save()
        return Response({"detail": _("Session closed.")})


class TutorSessionViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing AI Tutor sessions.
    """

    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Only return the current user's tutor sessions"""
        if getattr(self, "swagger_fake_view", False):
            return TutorSession.objects.none()
        return TutorSession.objects.filter(user=self.request.user)

    def get_serializer_class(self):
        if self.action == "list":
            return TutorSessionListSerializer
        if self.action == "create":
            return TutorSessionCreateSerializer
        return TutorSessionSerializer

    def create(self, request, *args, **kwargs):
        """Create a new tutor session"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        course_id = serializer.validated_data["course_id"]
        card_id = serializer.validated_data.get("card_id")

        from api.courses.models import Course

        try:
            course = Course.objects.get(id=course_id)
        except Course.DoesNotExist:
            return Response(
                {"detail": _("Course not found.")}, status=status.HTTP_404_NOT_FOUND
            )

        from api.courses import access_gate

        access_gate.require_course_access(request, course)  # RQ-104b; flag off: no-op

        session = TutorSession.objects.create(user=request.user, course=course)

        from api.courses.guided import tutor_card
        session.card = tutor_card(request.user, course, card_id)

        session.save()

        result_serializer = TutorSessionSerializer(session)
        return Response(result_serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="message")
    def send_message(self, request, pk=None):
        """Send a message in the tutor session"""
        session = self.get_object()
        from api.courses import access_gate

        # RQ-104b: answers about a gated course's content need access. Flag off: no-op.
        access_gate.require_course_access(request, session.course)

        serializer = TutorMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user_message = serializer.validated_data["message"]
        card_id = serializer.validated_data.get("card_id")

        # P22-A4: cohort settings, role "tutor". Does nothing while masar.programs is off.
        ticket = masar_settings.enter(request.user, "tutor")
        # P13B-S2-T02: same seam as chat. Flag off does nothing.
        try:
            entitlements.enforce(
                request.user, "ai.masar.messages_per_day", units=1, idempotency_key=f"tutor-msg:{uuid.uuid4().hex}"
            )
        except Exception:
            masar_settings.refund(request.user, ticket)
            raise

        # Update card if provided
        if card_id:
            from api.courses.guided import tutor_card

            card = tutor_card(request.user, session.course, card_id)
            if card is not None:
                session.card = card
                session.save()

        # Add user message to session
        user_msg = {
            "role": "user",
            "content": user_message,
            "timestamp": timezone.now().isoformat(),
        }
        session.messages.append(user_msg)

        # Generate the AI response via the real AIService (see _get_ai_response).
        try:
            ai_response = self._get_ai_response(session, user_message)
        except Exception:
            masar_settings.refund(request.user, ticket)  # AI call raised: give the unit back
            raise

        # Add AI response to session
        ai_msg = {
            "role": "assistant",
            "content": ai_response,
            "timestamp": timezone.now().isoformat(),
        }
        session.messages.append(ai_msg)

        session.message_count = len(session.messages)
        session.save()

        return Response(
            {"message": ai_response, "session": TutorSessionSerializer(session).data}
        )

    def _get_ai_response(self, session, user_message):
        """Get AI response for the tutor session using AIService"""
        ai_service = get_ai_service()
        card_content = ""
        if session.card and hasattr(session.card, "content"):
            card_content = session.card.content
        return ai_service.tutor_respond(card_content, user_message)

    @action(detail=False, methods=["get"], url_path="active")
    def get_active(self, request):
        """Get user's active tutor sessions"""
        active = self.get_queryset().filter(active=True)
        serializer = TutorSessionListSerializer(active, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["post"], url_path="close")
    def close_session(self, request, pk=None):
        """Close a tutor session"""
        session = self.get_object()
        session.active = False
        session.save()
        return Response({"detail": _("Session closed.")})


class AIInsightViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for viewing AI-generated insights.
    """

    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return AIInsight.objects.none()

        queryset = AIInsight.objects.filter(user=self.request.user)

        insight_type = self.request.query_params.get("insight_type")
        if insight_type:
            queryset = queryset.filter(insight_type=insight_type)

        include_dismissed = self.request.query_params.get("include_dismissed", "false")
        if include_dismissed.lower() != "true":
            queryset = queryset.filter(is_dismissed=False)

        return queryset

    def get_serializer_class(self):
        if self.action == "list":
            return AIInsightListSerializer
        return AIInsightSerializer

    @action(detail=True, methods=["post"], url_path="dismiss")
    def dismiss(self, request, pk=None):
        """Dismiss an insight"""
        insight = self.get_object()
        insight.is_dismissed = True
        insight.save()
        return Response({"detail": _("Insight dismissed.")})

    @action(detail=True, methods=["post"], url_path="action")
    def mark_actioned(self, request, pk=None):
        """Mark an insight as actioned"""
        insight = self.get_object()
        insight.is_actioned = True
        insight.save()
        return Response({"detail": _("Insight marked as actioned.")})

    @action(detail=False, methods=["get"], url_path="recommendations")
    def get_recommendations(self, request):
        """Get user's recommendations"""
        recommendations = self.get_queryset().filter(insight_type="recommendation")
        serializer = self.get_serializer(recommendations, many=True)
        return Response(serializer.data)


# New AI Feature Endpoints


class AssessmentAnalysisView(APIView):
    """
    API endpoint for analyzing diagnostic assessment results.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        """Analyze diagnostic assessment"""
        user_answers = request.data.get("answers", [])

        if not user_answers:
            return Response(
                {"error": "answers required"}, status=status.HTTP_400_BAD_REQUEST
            )

        ai_service = get_ai_service()
        result = ai_service.analyze_assessment(user_answers)

        return Response(result)


class PathRecommendationView(APIView):
    """
    API endpoint for getting personalized learning path recommendations.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        """Get learning path recommendations"""
        user_profile = request.data.get("profile", {})
        career_goal = request.data.get("career_goal", "")
        skill_level = request.data.get("skill_level", "intermediate")

        ai_service = get_ai_service()
        result = ai_service.recommend_path(user_profile, career_goal, skill_level)

        return Response(result)


class CoachChatView(APIView):
    """
    API endpoint for direct chat with AI coach (stateless).
    
    Context Injection Flow:
    1. Fetch course catalog via ai_context (Redis cached, 5 min TTL)
    2. Include user's enrollments and progress
    3. Include user's active learning paths
    4. Pass to AIService.coach_respond_with_course_detection()
    
    The AI receives full context to make intelligent E-USAM-only recommendations.
    Includes automatic course request detection when no suitable course exists.
    """

    permission_classes = [IsAuthenticated]

    @staticmethod
    def _unavailable():
        return Response(
            {"code": "ai_unavailable", "detail": "The AI coach is not available right now. Please try again."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    @staticmethod
    def _chat_session(user):
        """The user's own stored Masar chat (one per user)."""
        session = (
            CoachSession.objects.filter(user=user, title=MASAR_CHAT_TITLE)
            .order_by("-id")
            .first()
        )
        return session or CoachSession.objects.create(
            user=user, session_type="general", title=MASAR_CHAT_TITLE
        )

    def get(self, request):
        """Return the stored chat of the current user."""
        session = CoachSession.objects.filter(
            user=request.user, title=MASAR_CHAT_TITLE
        ).order_by("-id").first()
        return Response({"messages": session.messages if session else []})

    def delete(self, request):
        """New chat / delete my history: remove the stored chat of the current user."""
        CoachSession.objects.filter(user=request.user, title=MASAR_CHAT_TITLE).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    def post(self, request):
        """Chat with AI coach"""
        message = request.data.get("message", "")
        context = request.data.get("context", {})

        if not isinstance(message, str) or not message.strip():
            return Response(
                {"error": "message required"}, status=status.HTTP_400_BAD_REQUEST
            )
        message = message.strip()[:2000]

        # P22-A2-T3: the plan needs the coach role to be on for the cohort. Checked first, so a refusal counts nothing.
        want_plan = request.data.get("plan") is True and program_flags.masar_context_enabled()
        if want_plan:
            masar_settings.enter(request.user, "coach", count=False)

        # P13B-S2-T02: one entitlement call. Flag entitlements.enforce off (default) does nothing; on, 402 when not granted or used up.
        usage_key = f"coach-chat:{uuid.uuid4().hex}"
        # P22-A4: cohort settings (server side only). Nothing applies, and nothing is counted, while masar.programs is off.
        ticket = masar_settings.enter(request.user, "guide")
        try:
            entitlements.enforce(request.user, "ai.masar.messages_per_day", units=1, idempotency_key=usage_key)
        except Exception:
            masar_settings.refund(request.user, ticket)
            raise

        # History comes from the server only. A "history" sent by the client is ignored.
        chat = self._chat_session(request.user)
        session_history = [
            {"role": m.get("role"), "content": m.get("content", "")}
            for m in chat.messages[-MASAR_CHAT_PROMPT_MESSAGES:]
        ]

        ai_service = get_ai_service()
        ai_context = get_ai_context_service()
        
        # Get comprehensive context for Masar (course catalog, user progress, learning paths)
        # This is Redis cached with 5-minute TTL via ai_context service
        try:
            coach_context = ai_context.get_coach_context(request.user.id)
            # Merge with any additional context passed in
            merged_context = {**coach_context, **context} if context else coach_context
        except Exception as e:
            logger.warning(f"Failed to get coach context for user {request.user.id}: {e}")
            merged_context = context or {}

        # P27-06: when the main chat is opened for a course card, the card id is only
        # a server-side lookup hint. The client cannot claim that an attempt happened.
        raw_card_id = context.get("card_id") if isinstance(context, dict) else None
        pedagogy_attempted = None
        if p27_flags.flag_on("MASAR_TUTOR_PEDAGOGY_ENABLED") and raw_card_id is not None:
            pedagogy_attempted = masar_pedagogy.has_attempt(request.user, raw_card_id)

        # P22-A1: program context comes from the server only. A client key of that name is always dropped.
        # The card id is also removed before the model call; it is only a server-side lookup hint.
        merged_context = {
            k: v for k, v in merged_context.items()
            if k not in {"program_prompt", "card_id"}
        } if isinstance(merged_context, dict) else {}
        # It travels as its own argument, so no request data can reach the system prompt through `context`.
        program_prompt = None
        meta = {}  # role, program_id, cohort_id of the answer, for usage logging (P22-A3-T3)
        if program_flags.masar_context_enabled():
            # The program the chat is about is only a hint to pick among the learner's OWN cohorts.
            hint = request.data.get("program_id")
            if hint is None and isinstance(context, dict):
                hint = context.get("program_id")
            try:
                program_prompt = program_context.prompt_for(request.user, program_id=hint, meta=meta)
            except Exception:
                logger.warning("coach chat: program context failed (user_id=%s)", request.user.id, exc_info=False)
                program_prompt = None
                meta = {}
            if want_plan:
                try:
                    plan = program_context.coach_plan_prompt(request.user, program_id=hint)
                except Exception:
                    logger.warning("coach chat: plan failed (user_id=%s)", request.user.id, exc_info=False)
                    plan = None
                if plan:
                    program_prompt = f"{program_prompt}\n\n{plan}" if program_prompt else plan

        # Calls made for a program answer are logged against the program, cohort and role.
        usage_scope = (
            ai_usage_log.program_scope(meta.get("program_id"), meta.get("cohort_id"), meta.get("role"))
            if program_prompt and meta.get("cohort_id")
            else contextlib.nullcontext()
        )
        started_at = timezone.now()

        # Use enhanced method with course request detection
        try:
            with usage_scope, ai_budget.for_user(request.user.id):  # T-05c per-user daily cap
                result = ai_service.coach_respond_with_course_detection(
                    session_history=session_history,
                    user_message=message,
                    context=merged_context,
                    user=request.user,
                    program_prompt=program_prompt,
                    **({"pedagogy_attempted": pedagogy_attempted} if pedagogy_attempted is not None else {}),
                )
        except Exception:
            # Log the type only: no stack trace to the client, no message text in the log.
            logger.warning("coach chat: AI call raised (user_id=%s)", request.user.id, exc_info=False)
            entitlements.refund_usage(usage_key)  # no answer given, give the unit back
            masar_settings.refund(request.user, ticket)
            return self._unavailable()

        reply = (result.get("response") or "").strip()
        if not reply or reply.startswith(COACH_FALLBACK_TEXT):
            logger.warning("coach chat: AI returned no answer (user_id=%s)", request.user.id)
            entitlements.refund_usage(usage_key)
            masar_settings.refund(request.user, ticket)
            return self._unavailable()

        # P22-A3-T1/T3: keep only citations that were really offered, then log the program answer.
        sources = None
        if program_prompt and meta.get("cohort_id") and reply not in _NOT_AN_ANSWER:
            reply, sources = program_context.verify_citations(reply, program_prompt)
            masar_log.log_call(
                request.user, "coach_chat", meta.get("role"), meta.get("program_id"), meta.get("cohort_id"),
                sources, started_at,
            )

        bundle_created = False
        auto_enrolled = []
        bundle_id = None

        suggested_courses = []
        try:
            # Masar only SUGGESTS courses. It must never enrol the learner or create a bundle
            # as a side effect of chatting: that bypassed checkout/consent for paid courses
            # (audit EDU-002). Enrolment happens only when the learner clicks Enrol.
            response_text = result.get("response", "")
            lowered = response_text.lower()
            published_courses = Course.objects.filter(status="published", is_internal=False)
            for course in published_courses:
                # Match the English or the Arabic title. Empty and very short titles
                # (under 4 characters) are skipped: they match inside unrelated words.
                matched = None
                for candidate in (course.title, course.title_ar):
                    candidate = (candidate or "").strip()
                    if len(candidate) >= 4 and candidate.lower() in lowered:
                        matched = candidate
                        break
                if matched:
                    # reason = the part of Masar's reply that names the course (shown on the card).
                    pos = lowered.find(matched.lower())
                    start = max(response_text.rfind(".", 0, pos), response_text.rfind("\n", 0, pos)) + 1
                    ends = [i for i in (response_text.find(".", pos), response_text.find("\n", pos)) if i != -1]
                    end = min(ends) + 1 if ends else len(response_text)
                    reason = response_text[start:end].strip()[:200]
                    suggested_courses.append({"title": matched, "slug": course.slug, "reason": reason})
                if len(suggested_courses) >= 5:
                    break
            if suggested_courses:
                # Count only: slugs and number, no message text, no user data.
                logger.info(
                    "masar_suggestions_shown slugs=%s count=%d",
                    ",".join(c["slug"] for c in suggested_courses),
                    len(suggested_courses),
                )
        except Exception as e:
            logger.warning(f"Masar course suggestion lookup failed: {e}")

        # T-05d: save only after a real answer (the 503 paths above return before this point).
        # The row is locked and read again, so two messages sent at once both get saved.
        now = timezone.now().isoformat()
        with transaction.atomic():
            locked = CoachSession.objects.select_for_update().get(pk=chat.pk)
            locked.messages = (
                list(locked.messages)
                + [
                    {"role": "user", "content": message, "timestamp": now},
                    {
                        "role": "assistant",
                        "content": reply,
                        "timestamp": now,
                        "suggested_courses": suggested_courses,
                    },
                ]
            )[-MASAR_CHAT_MAX_MESSAGES:]
            locked.message_count = len(locked.messages)
            locked.save(update_fields=["messages", "message_count", "updated_at"])

        body = {
            "response": reply,  # the same text that is stored
            "course_request_created": result.get("course_request_created", False),
            "course_request_message": result.get("course_request_message", ""),
            "course_request_message_ar": result.get("course_request_message_ar", ""),
            "closest_matches": result.get("closest_matches", []),
            "suggested_courses": suggested_courses,
            # Kept for API compatibility; always empty since EDU-002.
            "auto_enrolled": auto_enrolled,
            "bundle_created": bundle_created,
            "bundle_id": bundle_id,
        }
        if sources is not None:  # only when the program context was used; flag off keeps the old body
            body["sources"] = sources  # [] means the answer cites no program source
        return Response(body)


class MasarSuggestionClickView(APIView):
    """POST {slug}: log that a learner clicked a Masar course card. Logs slug and user id only."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        slug = str(request.data.get("slug", ""))[:200]
        if not slug or not Course.objects.filter(slug=slug, status="published").exists():
            return Response({"detail": "Unknown course."}, status=status.HTTP_400_BAD_REQUEST)
        logger.info("masar_suggestion_clicked slug=%s user_id=%s", slug, request.user.id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class TutorHelpView(APIView):
    """
    API endpoint for getting help from AI tutor (stateless).
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        """Get help from AI tutor"""
        question = request.data.get("question", "")
        card_content = request.data.get("card_content", "")
        context = request.data.get("context", {})

        if not question:
            return Response(
                {"error": "question required"}, status=status.HTTP_400_BAD_REQUEST
            )

        # P22-A2-T2: a hint on an assignment. Flag off (default): assignment_id is ignored, as today.
        # The release check is server side and runs first, so a refused hint counts nothing.
        hint_prompt = None
        if program_flags.masar_context_enabled() and request.data.get("assignment_id") is not None:
            assignment_id = program_context.parse_item_id(request.data.get("assignment_id"))
            if assignment_id is None:
                return Response(
                    {"error": "assignment_id must be a positive integer"}, status=status.HTTP_400_BAD_REQUEST
                )
            try:
                hint_prompt = program_context.tutor_hint_prompt(request.user, assignment_id)
            except program_context.HintRefused as refusal:
                return Response(
                    {"code": refusal.code, "detail": refusal.detail_en, "detail_en": refusal.detail_en,
                     "detail_ar": refusal.detail_ar},
                    status=status.HTTP_403_FORBIDDEN,
                )

        # P22-A4: cohort settings, role "tutor". Does nothing while masar.programs is off.
        ticket = masar_settings.enter(request.user, "tutor")
        # P13B-S2-T02: same seam as chat. Flag off does nothing.
        try:
            entitlements.enforce(
                request.user, "ai.masar.messages_per_day", units=1, idempotency_key=f"tutor-help:{uuid.uuid4().hex}"
            )
        except Exception:
            masar_settings.refund(request.user, ticket)
            raise

        # P27-06: scripted prompt. Auth ran first (IsAuthenticated). Flag off adds no kwarg, so the call is as before.
        # "attempted" is a server fact (CardAttempt row); a client flag or draft is never read.
        extra = {}
        if p27_flags.flag_on("MASAR_TUTOR_PEDAGOGY_ENABLED"):
            raw_card_id = request.data.get("card_id")
            extra["pedagogy_attempted"] = masar_pedagogy.has_attempt(request.user, raw_card_id)

        ai_service = get_ai_service()
        try:
            if hint_prompt:
                with ai_budget.for_user(request.user.id):  # T-05c per-user daily cap
                    result = ai_service.tutor_respond(
                        card_content, question, context, program_prompt=hint_prompt, **extra
                    )
            else:
                result = ai_service.tutor_respond(card_content, question, context, **extra)
        except Exception:
            masar_settings.refund(request.user, ticket)  # AI call raised: give the unit back
            raise

        return Response({"response": result})


class SubmissionEvaluationView(APIView):
    """
    API endpoint for evaluating assignment submissions.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        """Evaluate assignment submission"""
        instructions = request.data.get("instructions", "")
        submission = request.data.get("submission", "")
        rubric = request.data.get("rubric", {})

        if not submission:
            return Response(
                {"error": "submission required"}, status=status.HTTP_400_BAD_REQUEST
            )

        ai_service = get_ai_service()
        result = ai_service.evaluate_submission(instructions, submission, rubric)

        return Response(result)


class MasarSuggestionsView(APIView):
    """Get personalized course suggestions from Masar AI"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Get 3 recommended courses based on user's progress"""
        from api.courses.models import Course, CourseEnrollment as Enrollment
        from django.db.models import Count

        user = request.user

        # Get user's enrolled course categories
        enrolled_categories = (
            Enrollment.objects.filter(user=user)
            .values_list("course__category", flat=True)
            .distinct()
        )

        # Get courses user hasn't enrolled in
        enrolled_ids = Enrollment.objects.filter(user=user).values_list(
            "course_id", flat=True
        )

        # Find popular courses in similar categories
        suggestions = (
            Course.objects.filter(
                status="published", is_internal=False, category__in=enrolled_categories
            )
            .exclude(id__in=enrolled_ids)
            .annotate(enrolled_total=Count("enrollments"))
            .order_by("-enrolled_total")[:3]
        )

        # If not enough, add other popular courses
        if suggestions.count() < 3:
            other_courses = (
                Course.objects.filter(status="published", is_internal=False)
                .exclude(id__in=enrolled_ids)
                .exclude(id__in=[s.id for s in suggestions])
                .annotate(enrolled_total=Count("enrollments"))
                .order_by("-enrolled_total")[: 3 - suggestions.count()]
            )
            suggestions = list(suggestions) + list(other_courses)

        result = [
            {
                "id": course.id,
                "title": course.title,
                "title_ar": course.title_ar,
                "slug": course.slug,
                "category": course.category.name if course.category else "",
                "thumbnail": course.thumbnail.url if course.thumbnail else None,
                "reason": "Popular in your learning areas",
                "reason_ar": "شائع في مجالات تعلمك",
            }
            for course in suggestions
        ]

        return Response(result)
