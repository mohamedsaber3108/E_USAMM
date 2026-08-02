"""
Onboarding Quiz API Views

Provides the quiz flow for new users:
1. GET /questions/ - Returns quiz questions
2. POST /submit/ - Submit responses and generate learning path
3. GET /path/ - Get current learning path
4. POST /path/ - Accept/regenerate path
"""

import logging
from django.utils import timezone
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from .models import OnboardingQuiz, LearningPath
from .quiz_data import get_quiz_questions
from .path_generator import generate_learning_path

logger = logging.getLogger(__name__)


class OnboardingQuestionsView(APIView):
    """
    GET /onboarding/questions/
    Returns quiz questions (static or adaptive based on domain).
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        domain = request.query_params.get('domain', None)

        # Get existing responses if any
        quiz, _ = OnboardingQuiz.objects.get_or_create(user=request.user)

        # Get questions (adaptive if domain provided)
        questions = get_quiz_questions(domain=domain)

        return Response({
            'questions': questions,
            'current_responses': quiz.responses if quiz.responses else {},
        })


class OnboardingSubmitView(APIView):
    """
    POST /onboarding/submit/
    Submit quiz responses and generate personalized learning path.

    Body: {"responses": {"question_id": "answer", ...}}
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        responses = request.data.get('responses', {})

        if not responses:
            return Response(
                {'error': 'No responses provided'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            # Save quiz responses
            quiz, _ = OnboardingQuiz.objects.get_or_create(user=request.user)
            quiz.responses = responses
            quiz.is_completed = True
            quiz.completed_at = timezone.now()

            # Extract structured data from responses
            quiz.skill_level = responses.get('skill_level', 'beginner')
            quiz.experience_type = responses.get('experience', 'none')
            quiz.primary_goal = responses.get('goal', 'skill_upgrade')
            quiz.hours_per_week = int(responses.get('hours_per_week', 5))
            quiz.learning_pace = responses.get('learning_pace', 'self_paced')
            quiz.preferred_style = responses.get('learning_style', 'mixed')
            quiz.selected_domain = responses.get('domain_interest', '')
            quiz.specific_interests = responses.get('specific_interests', [])

            quiz.save()

            # Deactivate previous paths
            LearningPath.objects.filter(user=request.user, is_active=True).update(is_active=False)

            # Generate personalized learning path
            path = generate_learning_path(request.user, quiz)

            # Serialize path for response
            path_data = {
                'id': path.id,
                'title': path.title,
                'title_ar': path.title_ar,
                'description': path.description,
                'description_ar': path.description_ar,
                'goal_summary': path.goal_summary,
                'goal_summary_ar': path.goal_summary_ar,
                'estimated_weeks': path.estimated_weeks,
                'total_courses': path.total_courses,
                'total_hours': path.total_hours,
                'progress_percentage': path.progress_percentage,
                'is_accepted': path.is_accepted,
                'phases': path.path_data,
            }

            return Response({'path': path_data}, status=status.HTTP_201_CREATED)

        except Exception as e:
            logger.error(f"Onboarding submission error: {e}")
            return Response(
                {'error': 'Failed to generate learning path. Please try again.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class OnboardingPathView(APIView):
    """
    GET /onboarding/path/ - Get current active path
    POST /onboarding/path/ - Accept or regenerate path

    POST body: {"action": "accept" | "regenerate", "responses": {...}}
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        path = LearningPath.objects.filter(
            user=request.user, is_active=True
        ).first()

        if not path:
            return Response(
                {'error': 'No active learning path found'},
                status=status.HTTP_404_NOT_FOUND
            )

        path_data = {
            'id': path.id,
            'title': path.title,
            'title_ar': path.title_ar,
            'description': path.description,
            'description_ar': path.description_ar,
            'goal_summary': path.goal_summary,
            'goal_summary_ar': path.goal_summary_ar,
            'estimated_weeks': path.estimated_weeks,
            'total_courses': path.total_courses,
            'total_hours': path.total_hours,
            'progress_percentage': path.progress_percentage,
            'is_accepted': path.is_accepted,
            'phases': path.path_data,
        }

        return Response({'path': path_data})

    def post(self, request):
        action = request.data.get('action')

        if action == 'accept':
            path = LearningPath.objects.filter(
                user=request.user, is_active=True
            ).first()

            if not path:
                return Response(
                    {'error': 'No active path to accept'},
                    status=status.HTTP_404_NOT_FOUND
                )

            path.is_accepted = True
            path.save(update_fields=['is_accepted'])

            return Response({'message': 'Path accepted successfully'})

        elif action == 'regenerate':
            responses = request.data.get('responses', {})

            try:
                quiz = OnboardingQuiz.objects.filter(user=request.user).first()
                if not quiz:
                    return Response(
                        {'error': 'No quiz data found'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # Deactivate current path
                LearningPath.objects.filter(user=request.user, is_active=True).update(is_active=False)

                # Generate new path
                path = generate_learning_path(request.user, quiz)

                path_data = {
                    'id': path.id,
                    'title': path.title,
                    'title_ar': path.title_ar,
                    'description': path.description,
                    'description_ar': path.description_ar,
                    'goal_summary': path.goal_summary,
                    'goal_summary_ar': path.goal_summary_ar,
                    'estimated_weeks': path.estimated_weeks,
                    'total_courses': path.total_courses,
                    'total_hours': path.total_hours,
                    'progress_percentage': path.progress_percentage,
                    'is_accepted': path.is_accepted,
                    'phases': path.path_data,
                }

                return Response({'path': path_data}, status=status.HTTP_201_CREATED)

            except Exception as e:
                logger.error(f"Path regeneration error: {e}")
                return Response(
                    {'error': 'Failed to regenerate path'},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )

        return Response(
            {'error': 'Invalid action. Use "accept" or "regenerate"'},
            status=status.HTTP_400_BAD_REQUEST
        )
