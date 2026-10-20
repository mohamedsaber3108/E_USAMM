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
from api.courses.models import Course, CourseEnrollment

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

        # Add user message to session
        user_msg = {
            "role": "user",
            "content": user_message,
            "timestamp": timezone.now().isoformat(),
        }
        session.messages.append(user_msg)

        # Generate the AI response via the real AIService (see _get_ai_response).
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

        # Generate the AI response via the real AIService (see _get_ai_response).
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
        # This is Redis cached with 5-minute TTL via ai_context service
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

        # Create bundle if multiple courses are recommended
        bundle_created = False
        auto_enrolled = []
        bundle_id = None

        try:
            from api.courses.models import CourseBundle

            response_text = result.get("response", "")
            published_courses = Course.objects.filter(status="published").select_related()

            # Find all courses mentioned in the response
            mentioned_courses = []
            for course in published_courses:
                if course.title.lower() in response_text.lower():
                    mentioned_courses.append(course)

            # If 2+ courses are recommended, create a bundle
            if len(mentioned_courses) >= 2:
                # Extract learning goal from context or message
                learning_goal = context.get("career_goal", message[:200])
                skill_level = context.get("skill_level", "")

                # Create bundle title
                lang = request.META.get("HTTP_ACCEPT_LANGUAGE", "en")
                is_arabic = lang.startswith("ar")

                if is_arabic:
                    bundle_title = f"مسار تعليمي مخصص - {mentioned_courses[0].category.name_ar if mentioned_courses[0].category else 'متنوع'}"
                    bundle_desc = f"دورات موصى بها بواسطة مسار لتحقيق هدفك التعليمي"
                else:
                    bundle_title = f"Personalized Learning Path - {mentioned_courses[0].category.name if mentioned_courses[0].category else 'Mixed'}"
                    bundle_desc = f"Courses recommended by Masar to achieve your learning goal"

                # Create the bundle
                bundle = CourseBundle.objects.create(
                    user=request.user,
                    title=bundle_title if not is_arabic else "",
                    title_ar=bundle_title if is_arabic else "",
                    description=bundle_desc if not is_arabic else "",
                    description_ar=bundle_desc if is_arabic else "",
                    skill_level=skill_level,
                    learning_goal=learning_goal,
                    ai_conversation_context={
                        "history": session_history[-3:],  # Last 3 messages
                        "final_message": message,
                        "response": response_text[:500],  # Truncate for storage
                    }
                )

                # Add courses to bundle
                bundle.courses.set(mentioned_courses)

                # Enroll user in all courses
                enrolled_titles = bundle.enroll_user_in_courses()
                auto_enrolled = [{"title": title, "slug": c.slug} for c, title in zip(mentioned_courses, enrolled_titles) if title in enrolled_titles]

                bundle_created = True
                bundle_id = bundle.id

            elif len(mentioned_courses) == 1:
                # Single course - just enroll normally
                course = mentioned_courses[0]
                _, created = CourseEnrollment.objects.get_or_create(
                    user=request.user,
                    course=course,
                    defaults={"status": "active"},
                )
                if created:
                    auto_enrolled.append({"title": course.title, "slug": course.slug})

        except Exception as e:
            logger.warning(f"Bundle creation/enrollment failed: {e}")

        return Response({
            "response": result.get("response", ""),
            "course_request_created": result.get("course_request_created", False),
            "course_request_message": result.get("course_request_message", ""),
            "course_request_message_ar": result.get("course_request_message_ar", ""),
            "closest_matches": result.get("closest_matches", []),
            "auto_enrolled": auto_enrolled,
            "bundle_created": bundle_created,
            "bundle_id": bundle_id,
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
                status="published", category__in=enrolled_categories
            )
            .exclude(id__in=enrolled_ids)
            .annotate(enrollment_count=Count("enrollments"))
            .order_by("-enrollment_count")[:3]
        )

        # If not enough, add other popular courses
        if suggestions.count() < 3:
            other_courses = (
                Course.objects.filter(status="published")
                .exclude(id__in=enrolled_ids)
                .exclude(id__in=[s.id for s in suggestions])
                .annotate(enrollment_count=Count("enrollments"))
                .order_by("-enrollment_count")[: 3 - suggestions.count()]
            )
            suggestions = list(suggestions) + list(other_courses)

        result = [
            {
                "id": course.id,
                "title": course.title,
                "title_ar": course.title_ar,
                "slug": course.slug,
                "category": course.category,
                "thumbnail": course.thumbnail,
                "reason": "Popular in your learning areas",
                "reason_ar": "شائع في مجالات تعلمك",
            }
            for course in suggestions
        ]

        return Response(result)
