"""
Onboarding API Views
"""

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from django.utils import timezone
from django.db import models

from .models import OnboardingQuiz, LearningPath
from .questions import get_questions_for_user
from .recommendation import generate_learning_path
from api.courses.models import Course


class QuizQuestionsView(APIView):
    """GET /api/v1/onboarding/questions/ - Get adaptive quiz questions."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        # Check if user has partial responses
        quiz, _ = OnboardingQuiz.objects.get_or_create(user=request.user)
        questions = get_questions_for_user(quiz.responses)

        return Response({
            "questions": questions,
            "current_responses": quiz.responses,
            "is_completed": quiz.is_completed,
        })


class QuizSubmitView(APIView):
    """POST /api/v1/onboarding/submit/ - Submit quiz and generate recommendation."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        responses = request.data.get("responses", {})
        if not responses:
            return Response({"error": "No responses provided"}, status=status.HTTP_400_BAD_REQUEST)

        # Save quiz
        quiz, _ = OnboardingQuiz.objects.get_or_create(user=request.user)
        quiz.responses = responses
        quiz.skill_level = self._derive_skill_level(responses)
        quiz.experience_type = responses.get("experience_level", "none")
        quiz.primary_goal = responses.get("primary_goal", "")
        quiz.hours_per_week = int(responses.get("hours_per_week", 5))
        quiz.learning_pace = responses.get("pace", "self_paced")
        quiz.preferred_style = responses.get("learning_style", "mixed")
        quiz.selected_domain = responses.get("domain_interest", "")
        quiz.specific_interests = [s.strip() for s in responses.get("specific_topics", "").split(",") if s.strip()]
        quiz.is_completed = True
        quiz.completed_at = timezone.now()
        quiz.save()

        # Generate learning path
        quiz_data = {
            "skill_level": quiz.skill_level,
            "experience_type": quiz.experience_type,
            "primary_goal": quiz.primary_goal,
            "selected_domain": quiz.selected_domain,
            "hours_per_week": quiz.hours_per_week,
            "learning_pace": quiz.learning_pace,
            "preferred_style": quiz.preferred_style,
            "specific_interests": quiz.specific_interests,
            "domain_answers": {k: v for k, v in responses.items() if k.startswith(("prog_", "data_", "mkt_", "biz_", "design_", "soft_", "freelance_"))},
        }

        path_data = generate_learning_path(quiz_data)

        # Deactivate previous paths
        LearningPath.objects.filter(user=request.user, is_active=True).update(is_active=False)

        # Save path
        total_courses = sum(len(p.get("courses", [])) for p in path_data.get("phases", []))
        total_hours = 0
        course_ids = []
        for phase in path_data.get("phases", []):
            for item in phase.get("courses", []):
                course_ids.append(item["course_id"])

        if course_ids:
            total_hours = Course.objects.filter(id__in=course_ids).aggregate(
                total=models.Sum("duration_hours")
            )["total"] or 0

        learning_path = LearningPath.objects.create(
            user=request.user,
            quiz=quiz,
            title=path_data.get("title", "Your Learning Path"),
            title_ar=path_data.get("title_ar", "مسار التعلم الخاص بك"),
            description=path_data.get("description", ""),
            description_ar=path_data.get("description_ar", ""),
            goal_summary=path_data.get("goal_summary", ""),
            goal_summary_ar=path_data.get("goal_summary_ar", ""),
            path_data=path_data.get("phases", []),
            estimated_weeks=path_data.get("estimated_weeks", total_courses * 2),
            total_courses=total_courses,
            total_hours=total_hours,
            is_active=True,
        )

        return Response({
            "path_id": learning_path.id,
            "path": self._serialize_path(learning_path),
        }, status=status.HTTP_201_CREATED)

    def _derive_skill_level(self, responses):
        exp = responses.get("experience_level", "none")
        if exp == "professional":
            return "advanced"
        elif exp in ("academic", "self_taught"):
            return "intermediate"
        return "beginner"

    def _serialize_path(self, path):
        """Serialize a LearningPath with course details."""
        # Collect all course IDs
        course_ids = []
        for phase in path.path_data:
            for item in phase.get("courses", []):
                course_ids.append(item["course_id"])

        # Fetch courses
        courses_map = {
            c.id: c for c in Course.objects.filter(id__in=course_ids).select_related("category")
        }

        # Build response
        phases = []
        for phase in path.path_data:
            phase_courses = []
            for item in phase.get("courses", []):
                course = courses_map.get(item["course_id"])
                if course:
                    phase_courses.append({
                        "course_id": course.id,
                        "title": course.title,
                        "slug": course.slug,
                        "difficulty": course.difficulty,
                        "duration_hours": course.duration_hours,
                        "category": course.category.name if course.category else "",
                        "thumbnail": course.thumbnail.url if course.thumbnail else None,
                        "reason": item.get("reason", ""),
                        "reason_ar": item.get("reason_ar", ""),
                    })
            phases.append({
                "phase": phase.get("phase", 0),
                "title": phase.get("title", ""),
                "title_ar": phase.get("title_ar", ""),
                "courses": phase_courses,
            })

        return {
            "id": path.id,
            "title": path.title,
            "title_ar": path.title_ar,
            "description": path.description,
            "description_ar": path.description_ar,
            "goal_summary": path.goal_summary,
            "goal_summary_ar": path.goal_summary_ar,
            "estimated_weeks": path.estimated_weeks,
            "total_courses": path.total_courses,
            "total_hours": path.total_hours,
            "progress_percentage": path.progress_percentage,
            "is_accepted": path.is_accepted,
            "phases": phases,
        }


class LearningPathView(APIView):
    """GET /api/v1/onboarding/path/ - Get user's active learning path."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        path = LearningPath.objects.filter(user=request.user, is_active=True).first()
        if not path:
            return Response({"path": None, "has_completed_quiz": OnboardingQuiz.objects.filter(user=request.user, is_completed=True).exists()})

        # Update progress
        path.update_progress()

        submit_view = QuizSubmitView()
        return Response({"path": submit_view._serialize_path(path)})

    def post(self, request):
        """Accept or reject the learning path."""
        action = request.data.get("action")  # "accept" or "regenerate"
        path = LearningPath.objects.filter(user=request.user, is_active=True).first()

        if not path:
            return Response({"error": "No active path"}, status=status.HTTP_404_NOT_FOUND)

        if action == "accept":
            path.is_accepted = True
            path.save(update_fields=["is_accepted"])
            return Response({"status": "accepted"})
        elif action == "regenerate":
            # Re-generate from existing quiz
            quiz = OnboardingQuiz.objects.filter(user=request.user, is_completed=True).first()
            if not quiz:
                return Response({"error": "No quiz found"}, status=status.HTTP_400_BAD_REQUEST)
            # Trigger regeneration via submit view
            request.data["responses"] = quiz.responses
            return QuizSubmitView().post(request)

        return Response({"error": "Invalid action"}, status=status.HTTP_400_BAD_REQUEST)


class OnboardingStatusView(APIView):
    """GET /api/v1/onboarding/status/ - Check if user needs onboarding."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        quiz = OnboardingQuiz.objects.filter(user=request.user).first()
        path = LearningPath.objects.filter(user=request.user, is_active=True).first()

        return Response({
            "needs_onboarding": quiz is None or not quiz.is_completed,
            "has_quiz": quiz is not None and quiz.is_completed,
            "has_path": path is not None,
            "path_accepted": path.is_accepted if path else False,
        })
