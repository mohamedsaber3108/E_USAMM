"""
Assessment API Views

Endpoints:
  GET  /courses/{slug}/assessment/       - Get assessment info + questions for enrolled user
  POST /courses/{slug}/assessment/start/ - Start a new attempt
  POST /courses/{slug}/assessment/submit/ - Submit answers
  GET  /courses/{slug}/assessment/results/ - Get attempt history/results
  POST /courses/{slug}/assessment/generate/ - Admin: generate questions from AI
"""

import random
import logging
from decimal import Decimal

from django.utils import timezone
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser

from .models import (
    Course,
    CourseEnrollment,
    CourseAssessment,
    AssessmentQuestion,
    AssessmentAttempt,
)

from . import access_gate

logger = logging.getLogger(__name__)


class AssessmentDetailView(APIView):
    """
    GET /courses/{slug}/assessment/
    Returns assessment config + questions for an enrolled learner.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, slug):
        course = get_object_or_404(Course, slug=slug, status="published")  # was is_published=True: not a field, so every call was a 500
        enrollment = CourseEnrollment.objects.filter(
            user=request.user, course=course
        ).first()

        if not enrollment:
            return Response(
                {"error": "You must be enrolled in this course."},
                status=status.HTTP_403_FORBIDDEN,
            )
        access_gate.require_course_access(request, course)  # flag off: no-op

        assessment = getattr(course, 'assessment', None)
        if not assessment or not assessment.is_active:
            return Response(
                {"error": "No assessment available for this course."},
                status=status.HTTP_404_NOT_FOUND,
            )

        # O19-3.2b: in guided mode the final assessment opens after every card is done.
        from .guided import GUIDED, all_cards_done
        if course.learning_mode == GUIDED and not request.user.is_staff and not all_cards_done(course, enrollment):
            return Response(
                {"error": "Finish every card first.", "code": "cards_first"},
                status=status.HTTP_403_FORBIDDEN,
            )

        lang = request.query_params.get("lang", "en")

        # Check attempts
        attempts = AssessmentAttempt.objects.filter(
            user=request.user, assessment=assessment
        )
        attempts_used = attempts.count()
        has_passed = attempts.filter(passed=True).exists()
        best_score = attempts.order_by('-score').values_list('score', flat=True).first()

        # Get questions (respecting question_count and shuffle)
        questions = assessment.questions.filter(is_active=True, visibility="learner")
        question_list = list(questions.values(
            'id', 'question_type', 'difficulty',
            'question_text', 'question_text_ar',
            'options', 'topic', 'points', 'order'
        ))

        # Strip correct answers from options for the learner
        for q in question_list:
            q["question"] = q.pop("question_text_ar") if lang == "ar" else q.pop("question_text")
            q.pop("question_text" if lang == "ar" else "question_text_ar", None)
            if q.get("options"):
                q["options"] = [
                    {"text": opt.get("text_ar" if lang == "ar" else "text", ""), "index": i}
                    for i, opt in enumerate(q["options"])
                ]

        data = {
            "assessment_id": assessment.id,
            "title": assessment.title_ar if lang == "ar" else assessment.title,
            "description": assessment.description_ar if lang == "ar" else assessment.description,
            "passing_score": assessment.passing_score,
            "max_attempts": assessment.max_attempts,
            "time_limit_minutes": assessment.time_limit_minutes,
            "question_count": assessment.question_count,
            "total_questions_available": questions.count(),
            "attempts_used": attempts_used,
            "attempts_remaining": (
                max(0, assessment.max_attempts - attempts_used)
                if assessment.max_attempts > 0 else None
            ),
            "has_passed": has_passed,
            "best_score": float(best_score) if best_score else None,
            "questions": question_list,
        }

        return Response(data)


class AssessmentStartView(APIView):
    """
    POST /courses/{slug}/assessment/start/
    Start a new assessment attempt. Returns selected questions.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, slug):
        course = get_object_or_404(Course, slug=slug, status="published")  # was is_published=True: not a field, so every call was a 500
        enrollment = CourseEnrollment.objects.filter(
            user=request.user, course=course
        ).first()

        if not enrollment:
            return Response(
                {"error": "You must be enrolled."},
                status=status.HTTP_403_FORBIDDEN,
            )
        access_gate.require_course_access(request, course)  # flag off: no-op

        # O19-3.2b: in guided mode every card must be COMPLETED (progress_percentage counts a
        # revealed knowledge card as done, so it is not enough). Submit needs an attempt from here.
        from .guided import GUIDED, all_cards_done
        if course.learning_mode == GUIDED and not request.user.is_staff and not all_cards_done(course, enrollment):
            return Response(
                {"error": "Finish every card first.", "code": "cards_first"},
                status=status.HTTP_403_FORBIDDEN,
            )

        # Check card completion requirement
        if getattr(course, 'require_card_completion', True):
            progress = enrollment.progress_percentage or 0
            if progress < 100:
                return Response(
                    {"error": "You must complete all course content before taking the assessment.",
                     "progress": progress},
                    status=status.HTTP_403_FORBIDDEN,
                )

        assessment = getattr(course, 'assessment', None)
        if not assessment or not assessment.is_active:
            return Response(
                {"error": "No assessment available."},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Check max attempts
        attempts = AssessmentAttempt.objects.filter(
            user=request.user, assessment=assessment
        )
        attempts_used = attempts.count()

        if assessment.max_attempts > 0 and attempts_used >= assessment.max_attempts:
            return Response(
                {"error": "Maximum attempts reached.",
                 "max_attempts": assessment.max_attempts},
                status=status.HTTP_403_FORBIDDEN,
            )

        # Check for in-progress attempt
        in_progress = attempts.filter(status='in_progress').first()
        if in_progress:
            # Resume existing attempt
            return self._attempt_response(in_progress, assessment, request)

        # Select questions for this attempt
        all_questions = list(
            assessment.questions.filter(is_active=True, visibility="learner").values_list('id', flat=True)
        )
        count = min(assessment.question_count, len(all_questions))
        selected = random.sample(all_questions, count) if assessment.shuffle_questions else all_questions[:count]

        # Create attempt
        attempt = AssessmentAttempt.objects.create(
            user=request.user,
            assessment=assessment,
            attempt_number=attempts_used + 1,
            questions_presented=selected,
            total_questions=count,
            status='in_progress',
        )

        return self._attempt_response(attempt, assessment, request)

    def _attempt_response(self, attempt, assessment, request):
        lang = request.query_params.get("lang", "en")

        questions = AssessmentQuestion.objects.filter(
            id__in=attempt.questions_presented, is_active=True, visibility="learner"
        )

        # Maintain presentation order
        id_to_q = {q.id: q for q in questions}
        ordered_questions = [id_to_q[qid] for qid in attempt.questions_presented if qid in id_to_q]

        question_data = []
        for q in ordered_questions:
            options = q.options or []
            if assessment.shuffle_options:
                indices = list(range(len(options)))
                random.shuffle(indices)
                options = [options[i] for i in indices]
            else:
                indices = list(range(len(options)))

            question_data.append({
                "id": q.id,
                "question_type": q.question_type,
                "question": q.question_text_ar if lang == "ar" else q.question_text,
                "difficulty": q.difficulty,
                "points": q.points,
                "options": [
                    {"text": opt.get("text_ar" if lang == "ar" else "text", ""), "index": idx}
                    for idx, opt in zip(indices, options)
                ],
            })

        return Response({
            "attempt_id": attempt.id,
            "attempt_number": attempt.attempt_number,
            "status": attempt.status,
            "started_at": attempt.started_at.isoformat(),
            "time_limit_minutes": assessment.time_limit_minutes,
            "questions": question_data,
        }, status=status.HTTP_201_CREATED if attempt.status == 'in_progress' else status.HTTP_200_OK)


class AssessmentSubmitView(APIView):
    """
    POST /courses/{slug}/assessment/submit/
    Submit answers for an in-progress attempt.

    Body: {"attempt_id": int, "answers": {"question_id": selected_option_index_or_list}}
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, slug):
        course = get_object_or_404(Course, slug=slug, status="published")  # was is_published=True: not a field, so every call was a 500
        access_gate.require_course_access(request, course)  # flag off: no-op
        attempt_id = request.data.get("attempt_id")
        answers = request.data.get("answers", {})

        if not attempt_id:
            return Response(
                {"error": "attempt_id is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        attempt = get_object_or_404(
            AssessmentAttempt,
            id=attempt_id,
            user=request.user,
            assessment__course=course,
        )

        if attempt.status != 'in_progress':
            return Response(
                {"error": "This attempt has already been submitted."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Check time limit
        assessment = attempt.assessment
        if assessment.time_limit_minutes > 0:
            elapsed = (timezone.now() - attempt.started_at).total_seconds()
            if elapsed > (assessment.time_limit_minutes * 60) + 30:  # 30s grace
                attempt.status = 'expired'
                attempt.submitted_at = timezone.now()
                attempt.time_spent_seconds = int(elapsed)
                attempt.save()
                return Response(
                    {"error": "Time limit exceeded.", "status": "expired"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        # Grade the attempt
        attempt.answers = answers
        attempt.submitted_at = timezone.now()
        attempt.time_spent_seconds = int(
            (attempt.submitted_at - attempt.started_at).total_seconds()
        )

        correct = 0
        total_points = 0
        earned_points = 0
        results = []

        questions = AssessmentQuestion.objects.filter(
            id__in=attempt.questions_presented
        )
        q_map = {str(q.id): q for q in questions}

        lang = request.query_params.get("lang", "en")

        for q_id_str, answer in answers.items():
            q = q_map.get(q_id_str)
            if not q:
                continue

            total_points += q.points
            is_correct = self._check_answer(q, answer)

            if is_correct:
                correct += 1
                earned_points += q.points

            result_item = {
                "question_id": q.id,
                "is_correct": is_correct,
                "points_earned": q.points if is_correct else 0,
            }

            if assessment.show_correct_answers:
                correct_indices = [
                    i for i, opt in enumerate(q.options or [])
                    if opt.get("is_correct")
                ]
                result_item["correct_answer"] = correct_indices
                result_item["explanation"] = (
                    q.explanation_ar if lang == "ar" else q.explanation
                )

            results.append(result_item)

        # Calculate score
        score = Decimal(0)
        if total_points > 0:
            score = Decimal(earned_points * 100) / Decimal(total_points)

        attempt.score = score
        attempt.correct_answers = correct
        attempt.passed = score >= assessment.passing_score

        if attempt.passed:
            attempt.status = 'passed'
            self._handle_pass(request.user, course)
        else:
            attempt.status = 'failed'
            try:
                from api.core.engines.event_bus import EventBus
                EventBus.emit('assessment.failed', event_type='assessment.failed', user=request.user, course=course, score=float(score))
            except Exception:
                pass

        attempt.save()

        # Check remaining attempts
        attempts_used = AssessmentAttempt.objects.filter(
            user=request.user, assessment=assessment
        ).count()

        return Response({
            "attempt_id": attempt.id,
            "status": attempt.status,
            "score": float(score),
            "passing_score": assessment.passing_score,
            "passed": attempt.passed,
            "correct_answers": correct,
            "total_questions": attempt.total_questions,
            "time_spent_seconds": attempt.time_spent_seconds,
            "attempts_used": attempts_used,
            "attempts_remaining": (
                max(0, assessment.max_attempts - attempts_used)
                if assessment.max_attempts > 0 else None
            ),
            "results": results,
        })

    def _check_answer(self, question, answer) -> bool:
        options = question.options or []
        correct_indices = [
            i for i, opt in enumerate(options) if opt.get("is_correct")
        ]

        if question.question_type == 'multi_select':
            if isinstance(answer, list):
                return sorted(answer) == sorted(correct_indices)
            return False
        else:
            if isinstance(answer, list):
                answer = answer[0] if answer else -1
            return answer in correct_indices

    def _handle_pass(self, user, course):
        """Handle assessment pass — complete enrollment + generate certificate."""
        enrollment = CourseEnrollment.objects.filter(user=user, course=course).first()
        if enrollment and enrollment.status != 'completed':
            enrollment.status = 'completed'
            enrollment.completed_at = timezone.now()
            enrollment.progress_percentage = 100
            enrollment.save(update_fields=[
                'status', 'completed_at', 'progress_percentage'
            ])
            logger.info(f"Course completed via assessment: {user.email} - {course.title}")

        try:
            from api.core.engines.event_bus import EventBus
            EventBus.emit('assessment.passed', event_type='assessment.passed', user=user, course=course)
        except Exception:
            pass


class AssessmentResultsView(APIView):
    """
    GET /courses/{slug}/assessment/results/
    Returns all attempts and scores for the current user.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, slug):
        course = get_object_or_404(Course, slug=slug, status="published")  # was is_published=True: not a field, so every call was a 500
        access_gate.require_course_access(request, course)  # flag off: no-op
        assessment = getattr(course, 'assessment', None)

        if not assessment:
            return Response(
                {"error": "No assessment for this course."},
                status=status.HTTP_404_NOT_FOUND,
            )

        attempts = AssessmentAttempt.objects.filter(
            user=request.user, assessment=assessment
        ).order_by('-started_at')

        data = []
        for a in attempts:
            data.append({
                "attempt_id": a.id,
                "attempt_number": a.attempt_number,
                "status": a.status,
                "score": float(a.score) if a.score else None,
                "passed": a.passed,
                "correct_answers": a.correct_answers,
                "total_questions": a.total_questions,
                "time_spent_seconds": a.time_spent_seconds,
                "started_at": a.started_at.isoformat(),
                "submitted_at": a.submitted_at.isoformat() if a.submitted_at else None,
            })

        return Response({
            "course": course.slug,
            "passing_score": assessment.passing_score,
            "max_attempts": assessment.max_attempts,
            "attempts": data,
        })


class AssessmentGenerateView(APIView):
    """
    POST /courses/{slug}/assessment/generate/
    Admin endpoint: generate assessment questions from course content using AI.

    Body: {"question_count": 25}  (optional, default 25)
    """
    permission_classes = [IsAdminUser]

    def post(self, request, slug):
        course = get_object_or_404(Course, slug=slug)
        question_count = request.data.get("question_count", 25)

        try:
            from services.assessment_generator import get_assessment_generator

            generator = get_assessment_generator()
            result = generator.generate_assessment(course, question_count=question_count)
            assessment = generator.save_assessment(course, result["questions"])

            return Response({
                "message": "Assessment generated successfully.",
                "assessment_id": assessment.id,
                "questions_generated": result["total_generated"],
                "questions_saved": assessment.questions.count(),
            }, status=status.HTTP_201_CREATED)

        except ValueError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as e:
            logger.error(f"Assessment generation failed for {slug}: {e}")
            return Response(
                {"error": "Assessment generation failed. Please try again."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
