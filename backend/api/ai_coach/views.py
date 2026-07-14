"""
AI Coach Views - ViewSets for career coaching and tutoring sessions
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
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
from services.ai_service import get_ai_service
from services.ai_context import get_ai_context_service

logger = logging.getLogger(__name__)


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

        # Add user message to session
        user_msg = {
            "role": "user",
            "content": user_message,
            "timestamp": timezone.now().isoformat(),
        }
        session.messages.append(user_msg)

        # Get AI response (placeholder - integrate with actual AI service)
        # TODO: Integrate with services.ai_service for actual AI responses
        ai_response = self._get_ai_response(session, user_message, context)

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
            {"message": ai_response, "session": CoachSessionSerializer(session).data}
        )

    def _get_ai_response(self, session, user_message, context):
        """
        Get AI response for the coach session using AIService.
        Injects full course catalog context and user progress for intelligent recommendations.
        Includes automatic course request detection when no suitable course exists.
        """
        ai_service = get_ai_service()
        ai_context = get_ai_context_service()
        
        # Get comprehensive context for Masar (course catalog, user progress, learning paths)
        try:
            coach_context = ai_context.get_coach_context(session.user_id)
            # Merge with any additional context passed in
            merged_context = {**coach_context, **context} if context else coach_context
        except Exception as e:
            logger.warning(f"Failed to get coach context for user {session.user_id}: {e}")
            merged_context = context or {}
        
        session_history = session.messages[-10:] if session.messages else []
        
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

        from api.courses.models import Course, Card

        try:
            course = Course.objects.get(id=course_id)
        except Course.DoesNotExist:
            return Response(
                {"detail": _("Course not found.")}, status=status.HTTP_404_NOT_FOUND
            )

        session = TutorSession.objects.create(user=request.user, course=course)

        if card_id:
            try:
                session.card = Card.objects.get(id=card_id)
            except Card.DoesNotExist:
                pass

        session.save()

        result_serializer = TutorSessionSerializer(session)
        return Response(result_serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="message")
    def send_message(self, request, pk=None):
        """Send a message in the tutor session"""
        session = self.get_object()

        serializer = TutorMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user_message = serializer.validated_data["message"]
        card_id = serializer.validated_data.get("card_id")

        # Update card if provided
        if card_id:
            from api.courses.models import Card

            try:
                session.card = Card.objects.get(id=card_id)
                session.save()
            except Card.DoesNotExist:
                pass

        # Add user message to session
        user_msg = {
            "role": "user",
            "content": user_message,
            "timestamp": timezone.now().isoformat(),
        }
        session.messages.append(user_msg)

        # Get AI response (placeholder - integrate with actual AI service)
        # TODO: Integrate with services.ai_service for actual AI responses
        ai_response = self._get_ai_response(session, user_message)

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
        """Only return the current user's insights"""
        if getattr(self, "swagger_fake_view", False):
            return AIInsight.objects.none()
        return AIInsight.objects.filter(user=self.request.user, is_dismissed=False)

    def get_serializer_class(self):
        if self.action == "list":
            return AIInsightListSerializer
        return AIInsightSerializer

    def get_queryset(self):
        """Filter insights"""
        queryset = AIInsight.objects.filter(user=self.request.user)

        # Filter by type
        insight_type = self.request.query_params.get("insight_type")
        if insight_type:
            queryset = queryset.filter(insight_type=insight_type)

        # Filter dismissed
        include_dismissed = self.request.query_params.get("include_dismissed", "false")
        if include_dismissed.lower() != "true":
            queryset = queryset.filter(is_dismissed=False)

        return queryset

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
    Injects full course catalog context for intelligent recommendations.
    Includes automatic course request detection when no suitable course exists.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        """Chat with AI coach"""
        message = request.data.get("message", "")
        session_history = request.data.get("history", [])
        context = request.data.get("context", {})

        if not message:
            return Response(
                {"error": "message required"}, status=status.HTTP_400_BAD_REQUEST
            )

        ai_service = get_ai_service()
        ai_context = get_ai_context_service()
        
        # Get comprehensive context for Masar (course catalog, user progress, learning paths)
        try:
            coach_context = ai_context.get_coach_context(request.user.id)
            # Merge with any additional context passed in
            merged_context = {**coach_context, **context} if context else coach_context
        except Exception as e:
            logger.warning(f"Failed to get coach context for user {request.user.id}: {e}")
            merged_context = context or {}
        
        # Use enhanced method with course request detection
        result = ai_service.coach_respond_with_course_detection(
            session_history=session_history,
            user_message=message,
            context=merged_context,
            user=request.user,
        )

        return Response({
            "response": result.get("response", ""),
            "course_request_created": result.get("course_request_created", False),
            "course_request_message": result.get("course_request_message", ""),
            "course_request_message_ar": result.get("course_request_message_ar", ""),
            "closest_matches": result.get("closest_matches", []),
        })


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

        ai_service = get_ai_service()
        result = ai_service.tutor_respond(card_content, question, context)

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
