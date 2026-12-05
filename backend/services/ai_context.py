"""
AI Context Service - Centralized, secure database access layer for all AI features.

All AI services retrieve context through this service layer.
AI models NEVER get direct database access or credentials.
This service enforces:
- Principle of least privilege (read-only, specific fields only)
- Data sanitization (no sensitive fields exposed)
- Query optimization (select only needed fields, use caching)
- Audit logging
"""

import logging
from typing import Optional, Dict, List, Any
from dataclasses import dataclass, asdict
from django.core.cache import cache
from django.db import models
from services.card_public import strip_server_only
from django.db.models import Q, Avg, Count

logger = logging.getLogger(__name__)

CACHE_TTL_COURSES = 300  # 5 min
CACHE_TTL_USER = 60  # 1 min
CACHE_TTL_COACH_CONTEXT = 300  # 5 min for coach context


# ============================================================================
# STRUCTURED CONTEXT OBJECTS
# ============================================================================

@dataclass
class CourseContext:
    """Minimal course data exposed to AI."""
    id: int
    title: str
    slug: str
    category: str
    difficulty: str
    duration_hours: int
    description_snippet: str  # First 200 chars only
    learning_outcomes: list
    skills_covered: list
    enrollment_count: int
    average_rating: float


@dataclass
class CardContext:
    """Card data exposed to AI."""
    id: int
    card_id: str
    card_type: str
    title: str
    content: str
    details: dict
    points: int
    course_title: str
    course_difficulty: str
    course_category: str


@dataclass
class UserLearningContext:
    """User profile data exposed to AI (sanitized - no email/PII)."""
    user_id: int
    skill_level: str
    completed_courses: int
    current_enrollments: int
    total_xp: int
    current_streak: int
    courses_in_progress: list  # [{title, progress_pct}]
    completed_course_titles: list


@dataclass
class RecommendationContext:
    """Full context for course recommendation AI."""
    user_profile: dict
    quiz_responses: dict
    available_courses: list
    completed_course_ids: list
    enrolled_course_ids: list


# ============================================================================
# AI CONTEXT SERVICE
# ============================================================================

class AIContextService:
    """
    Centralized service for all AI database access.
    No AI model receives raw DB credentials or executes queries directly.
    """

    # ------------------------------------------------------------------
    # COURSE DATA (Read-only, cached)
    # ------------------------------------------------------------------

    @staticmethod
    def get_all_courses_for_recommendation() -> List[Dict]:
        """
        Get all published courses for recommendation AI.
        Cached for 5 minutes. Returns only necessary fields.
        """
        cache_key = "ai_ctx:all_courses"
        cached = cache.get(cache_key)
        if cached:
            return cached

        from api.courses.models import Course

        courses = Course.objects.filter(status="published").select_related("category").only(
            "id", "title", "slug", "difficulty", "duration_hours",
            "description", "learning_outcomes", "skills_covered",
            "enrollment_count", "average_rating", "category__name",
        ).order_by("id")

        result = [
            {
                "id": c.id,
                "title": c.title,
                "slug": c.slug,
                "category": c.category.name if c.category else "",
                "difficulty": c.difficulty,
                "duration_hours": c.duration_hours,
                "description": c.description[:200],
                "learning_outcomes": (c.learning_outcomes or [])[:5],
                "skills_covered": (c.skills_covered or [])[:5],
                "enrollment_count": c.enrollment_count,
                "average_rating": float(c.average_rating or 0),
            }
            for c in courses
        ]

        cache.set(cache_key, result, CACHE_TTL_COURSES)
        logger.debug(f"AI Context: loaded {len(result)} courses for recommendation")
        return result

    @staticmethod
    def get_course_context(course_id: int) -> Optional[Dict]:
        """Get course context for AI sandbox/evaluator."""
        from api.courses.models import Course

        try:
            c = Course.objects.select_related("category").only(
                "id", "title", "difficulty", "description",
                "learning_outcomes", "category__name",
            ).get(id=course_id)

            return {
                "id": c.id,
                "title": c.title,
                "difficulty": c.difficulty,
                "category": c.category.name if c.category else "",
                "description": c.description[:300],
                "learning_outcomes": (c.learning_outcomes or [])[:5],
            }
        except Exception:
            logger.debug("AI Context: lookup failed", exc_info=True)  # EDU-SEC-11: was silent
            return None

    # ------------------------------------------------------------------
    # CARD DATA (Read-only)
    # ------------------------------------------------------------------

    @staticmethod
    def get_card_context(card_id: int) -> Optional[CardContext]:
        """Get card context for AI workspace/evaluator."""
        from api.courses.models import Card

        try:
            card = Card.objects.select_related("course", "course__category").get(id=card_id)
            return CardContext(
                id=card.id,
                card_id=card.card_id,
                card_type=card.card_type,
                title=card.title,
                content=card.content,
                details=strip_server_only(card.details or {}),
                points=card.points,
                course_title=card.course.title,
                course_difficulty=card.course.difficulty,
                course_category=card.course.category.name if card.course.category else "",
            )
        except Exception:
            logger.debug("AI Context: lookup failed", exc_info=True)  # EDU-SEC-11: was silent
            return None

    @staticmethod
    def get_previous_cards(card_id: int, limit: int = 3) -> List[Dict]:
        """Get previous cards in the same course (for context continuity)."""
        from api.courses.models import Card

        try:
            card = Card.objects.get(id=card_id)
            prev_cards = Card.objects.filter(
                course=card.course, order__lt=card.order, is_active=True
            ).order_by("-order")[:limit].values("title", "card_type", "content")
            return list(prev_cards)
        except Exception:
            logger.debug("AI Context: lookup failed", exc_info=True)  # EDU-SEC-11: was silent
            return []

    # ------------------------------------------------------------------
    # USER DATA (Read-only, sanitized - NO PII)
    # ------------------------------------------------------------------

    @staticmethod
    def get_user_learning_context(user_id: int) -> Optional[UserLearningContext]:
        """
        Get user learning profile for AI.
        SANITIZED: No email, name, or personal identifiers exposed.
        """
        from api.courses.models import CourseEnrollment

        try:
            # Enrollments
            enrollments = CourseEnrollment.objects.filter(user_id=user_id).select_related("course")
            completed = enrollments.filter(status="completed")
            active = enrollments.filter(status="active")

            # XP
            xp = 0
            try:
                from api.gamification.models import XPTransaction
                xp = XPTransaction.objects.filter(user_id=user_id).aggregate(
                    total=models.Sum("amount")
                )["total"] or 0
            except Exception:
                logging.getLogger(__name__).debug("ignored error", exc_info=True)  # EDU-SEC-11: was a silent pass

            # Streak
            streak = 0

            # Skill level from onboarding
            skill_level = "beginner"
            try:
                from api.onboarding.models import OnboardingQuiz
                quiz = OnboardingQuiz.objects.get(user_id=user_id, is_completed=True)
                skill_level = quiz.skill_level or "beginner"
            except Exception:
                logging.getLogger(__name__).debug("ignored error", exc_info=True)  # EDU-SEC-11: was a silent pass

            return UserLearningContext(
                user_id=user_id,
                skill_level=skill_level,
                completed_courses=completed.count(),
                current_enrollments=active.count(),
                total_xp=xp,
                current_streak=streak,
                courses_in_progress=[
                    {"title": e.course.title, "progress_pct": float(e.progress_percentage)}
                    for e in active[:5]
                ],
                completed_course_titles=[e.course.title for e in completed[:10]],
            )
        except Exception as e:
            logger.error(f"AI Context: failed to get user context for {user_id}: {e}")
            return None

    @staticmethod
    def get_user_card_history(user_id: int, card_id: int) -> Dict:
        """Get user's previous attempts on a specific card."""
        from api.courses.models import CardProgress, CourseEnrollment, Card

        try:
            card = Card.objects.get(id=card_id)
            enrollment = CourseEnrollment.objects.get(user_id=user_id, course=card.course)
            progress = CardProgress.objects.filter(enrollment=enrollment, card=card).first()

            if progress:
                return {
                    "is_revealed": progress.is_revealed,
                    "is_completed": progress.is_completed,
                    "is_correct": progress.is_correct,
                    "previous_answer": progress.user_answer,
                }
        except Exception:
            logging.getLogger(__name__).debug("ignored error", exc_info=True)  # EDU-SEC-11: was a silent pass

        return {"is_revealed": False, "is_completed": False, "is_correct": None, "previous_answer": None}

    # ------------------------------------------------------------------
    # RECOMMENDATION CONTEXT (Comprehensive)
    # ------------------------------------------------------------------

    @staticmethod
    def get_recommendation_context(user_id: int) -> Optional[RecommendationContext]:
        """
        Build full context for recommendation AI.
        Combines: user profile + quiz + all courses + progress.
        """
        from api.courses.models import CourseEnrollment

        user_ctx = AIContextService.get_user_learning_context(user_id)
        if not user_ctx:
            return None

        # Quiz responses
        quiz_data = {}
        try:
            from api.onboarding.models import OnboardingQuiz
            quiz = OnboardingQuiz.objects.get(user_id=user_id, is_completed=True)
            quiz_data = {
                "skill_level": quiz.skill_level,
                "primary_goal": quiz.primary_goal,
                "domain": quiz.selected_domain,
                "hours_per_week": quiz.hours_per_week,
                "learning_pace": quiz.learning_pace,
                "style": quiz.preferred_style,
                "interests": quiz.specific_interests,
            }
        except Exception:
            logging.getLogger(__name__).debug("ignored error", exc_info=True)  # EDU-SEC-11: was a silent pass

        # Course IDs
        enrollments = CourseEnrollment.objects.filter(user_id=user_id)
        completed_ids = list(enrollments.filter(status="completed").values_list("course_id", flat=True))
        enrolled_ids = list(enrollments.filter(status="active").values_list("course_id", flat=True))

        return RecommendationContext(
            user_profile=asdict(user_ctx),
            quiz_responses=quiz_data,
            available_courses=AIContextService.get_all_courses_for_recommendation(),
            completed_course_ids=completed_ids,
            enrolled_course_ids=enrolled_ids,
        )

    # ------------------------------------------------------------------
    # COACH CONTEXT (For Masar AI Learning Coach)
    # ------------------------------------------------------------------

    @staticmethod
    def get_coach_context(user_id: int) -> Dict:
        """
        Build comprehensive context for Masar AI Learning Coach.
        Includes: full course catalog, user progress, learning paths, enrollments, simulations.
        Cached for 5 minutes.
        """
        cache_key = f"ai_ctx:coach:{user_id}"
        cached = cache.get(cache_key)
        if cached:
            return cached

        context = {
            "course_catalog": AIContextService._get_full_course_catalog(),
            "user_progress": AIContextService._get_user_progress_summary(user_id),
            "learning_paths": AIContextService._get_user_learning_paths(user_id),
            "simulations": AIContextService._get_simulation_context(user_id),
        }

        cache.set(cache_key, context, CACHE_TTL_COACH_CONTEXT)
        logger.debug(f"AI Context: built coach context for user {user_id}")
        return context

    @staticmethod
    def _get_full_course_catalog() -> List[Dict]:
        """
        Get comprehensive course catalog for Masar.
        Includes all fields needed for intelligent recommendations.
        """
        cache_key = "ai_ctx:coach_catalog"
        cached = cache.get(cache_key)
        if cached:
            return cached

        from api.courses.models import Course

        courses = Course.objects.filter(status="published").select_related("category").only(
            "id", "title", "slug", "difficulty", "duration_hours",
            "description", "learning_outcomes", "skills_covered",
            "enrollment_count", "average_rating", "category__name",
            "prerequisites", "tags",
        ).order_by("category__name", "difficulty", "title")

        result = [
            {
                "id": c.id,
                "title": c.title,
                "slug": c.slug,
                "category": c.category.name if c.category else "General",
                "difficulty": c.difficulty,
                "duration_hours": c.duration_hours,
                "description": c.description[:300] if c.description else "",
                "learning_outcomes": c.learning_outcomes[:5] if c.learning_outcomes else [],
                "skills_covered": c.skills_covered[:5] if c.skills_covered else [],
                "prerequisites": c.prerequisites[:3] if c.prerequisites else [],
                "tags": c.tags[:5] if hasattr(c, 'tags') and c.tags else [],
                "enrollment_count": c.enrollment_count,
                "average_rating": float(c.average_rating or 0),
            }
            for c in courses
        ]

        cache.set(cache_key, result, CACHE_TTL_COURSES)
        logger.debug(f"AI Context: loaded {len(result)} courses for coach catalog")
        return result

    @staticmethod
    def _get_user_progress_summary(user_id: int) -> Dict:
        """
        Get user's learning progress summary for Masar context.
        Includes enrollments, completed courses, XP, streaks.
        """
        from api.courses.models import CourseEnrollment

        try:
            enrollments = CourseEnrollment.objects.filter(user_id=user_id).select_related("course")
            completed = enrollments.filter(status="completed")
            active = enrollments.filter(status="active")

            # XP
            total_xp = 0
            try:
                from api.gamification.models import XPTransaction
                total_xp = XPTransaction.objects.filter(user_id=user_id).aggregate(
                    total=models.Sum("amount")
                )["total"] or 0
            except Exception:
                logging.getLogger(__name__).debug("ignored error", exc_info=True)  # EDU-SEC-11: was a silent pass

            # Streak
            current_streak = 0
            try:
                from api.gamification.models import UserStreak
                streak_obj = UserStreak.objects.filter(user_id=user_id).first()
                if streak_obj:
                    current_streak = streak_obj.current_streak
            except Exception:
                logging.getLogger(__name__).debug("ignored error", exc_info=True)  # EDU-SEC-11: was a silent pass

            # Skill level from onboarding
            skill_level = "beginner"
            try:
                from api.onboarding.models import OnboardingQuiz
                quiz = OnboardingQuiz.objects.get(user_id=user_id, is_completed=True)
                skill_level = quiz.skill_level or "beginner"
            except Exception:
                logging.getLogger(__name__).debug("ignored error", exc_info=True)  # EDU-SEC-11: was a silent pass

            return {
                "skill_level": skill_level,
                "total_xp": total_xp,
                "current_streak": current_streak,
                "completed_courses_count": completed.count(),
                "active_enrollments_count": active.count(),
                "courses_in_progress": [
                    {
                        "id": e.course.id,
                        "title": e.course.title,
                        "progress_pct": float(e.progress_percentage),
                        "status": e.status,
                    }
                    for e in active[:5]
                ],
                "completed_course_titles": [e.course.title for e in completed[:10]],
            }
        except Exception as e:
            logger.error(f"AI Context: failed to get user progress for {user_id}: {e}")
            return {
                "skill_level": "beginner",
                "total_xp": 0,
                "current_streak": 0,
                "completed_courses_count": 0,
                "active_enrollments_count": 0,
                "courses_in_progress": [],
                "completed_course_titles": [],
            }

    @staticmethod
    def _get_user_learning_paths(user_id: int) -> List[Dict]:
        """
        Get user's active learning paths for context.
        """
        try:
            from api.onboarding.models import LearningPath

            paths = LearningPath.objects.filter(user_id=user_id, is_active=True).order_by("-created_at")[:3]

            return [
                {
                    "id": p.id,
                    "title": p.title,
                    "title_ar": p.title_ar,
                    "description": p.description[:200] if p.description else "",
                    "progress_percentage": float(p.progress_percentage),
                    "estimated_weeks": p.estimated_weeks,
                    "total_courses": p.total_courses,
                    "total_hours": p.total_hours,
                    "is_accepted": p.is_accepted,
                }
                for p in paths
            ]
        except Exception as e:
            logger.debug(f"AI Context: no learning paths for user {user_id}: {e}")
            return []

    # ------------------------------------------------------------------
    # SIMULATION CONTEXT (For Masar AI Integration)
    # ------------------------------------------------------------------

    @staticmethod
    def _get_simulation_context(user_id: int) -> Dict:
        """
        Get simulation context for Masar AI.
        Includes: available simulations, user's simulation history, skill gaps identified.
        """
        try:
            from api.simulations.models import SimulationTemplate, SimulationSession, SimulationResult

            # Get available simulations (active and featured)
            available_simulations = AIContextService._get_available_simulations()

            # Get user's simulation history
            user_simulations = AIContextService._get_user_simulation_history(user_id)

            # Get skill gaps from simulation results
            skill_gaps = AIContextService._get_simulation_skill_gaps(user_id)

            return {
                "available_simulations": available_simulations,
                "user_simulations": user_simulations,
                "skill_gaps": skill_gaps,
            }
        except Exception as e:
            logger.debug(f"AI Context: simulation context not available for user {user_id}: {e}")
            return {
                "available_simulations": [],
                "user_simulations": [],
                "skill_gaps": [],
            }

    @staticmethod
    def _get_available_simulations() -> List[Dict]:
        """
        Get all available simulations for recommendation.
        Cached for 5 minutes.
        """
        cache_key = "ai_ctx:available_simulations"
        cached = cache.get(cache_key)
        if cached:
            return cached

        try:
            from api.simulations.models import SimulationTemplate

            simulations = SimulationTemplate.objects.filter(
                is_active=True
            ).select_related("domain", "category").only(
                "id", "title", "title_ar", "slug", "description", "description_ar",
                "difficulty", "experience_type", "domain__name", "category__name",
                "estimated_minutes", "xp_reward", "is_featured", "is_capstone",
            ).order_by("-is_featured", "difficulty")[:20]

            result = [
                {
                    "id": s.id,
                    "title": s.title,
                    "title_ar": s.title_ar or "",
                    "slug": s.slug,
                    "description": s.description[:200] if s.description else "",
                    "description_ar": s.description_ar[:200] if s.description_ar else "",
                    "difficulty": s.difficulty,
                    "experience_type": s.experience_type,
                    "domain": s.domain.name if s.domain else "General",
                    "category": s.category.name if s.category else "",
                    "estimated_minutes": s.estimated_minutes,
                    "xp_reward": s.xp_reward,
                    "is_featured": s.is_featured,
                    "is_capstone": s.is_capstone,
                }
                for s in simulations
            ]

            cache.set(cache_key, result, CACHE_TTL_COURSES)
            logger.debug(f"AI Context: loaded {len(result)} available simulations")
            return result
        except Exception as e:
            logger.debug(f"AI Context: could not load simulations: {e}")
            return []

    @staticmethod
    def _get_user_simulation_history(user_id: int) -> List[Dict]:
        """
        Get user's simulation session history.
        """
        try:
            from api.simulations.models import SimulationSession, SimulationResult

            # Get completed sessions with results
            sessions = SimulationSession.objects.filter(
                user_id=user_id,
                status="completed"
            ).select_related("template").order_by("-completed_at")[:10]

            result = []
            for session in sessions:
                try:
                    sim_result = SimulationResult.objects.get(session=session)
                    result.append({
                        "template_id": session.template.id,
                        "template_title": session.template.title,
                        "template_slug": session.template.slug,
                        "final_score": sim_result.final_score,
                        "final_grade": sim_result.final_grade,
                        "strengths": sim_result.strengths[:3] if sim_result.strengths else [],
                        "weaknesses": sim_result.weaknesses[:3] if sim_result.weaknesses else [],
                        "completed_at": session.completed_at.isoformat() if session.completed_at else None,
                        "xp_awarded": sim_result.xp_awarded,
                    })
                except SimulationResult.DoesNotExist:
                    continue

            return result
        except Exception as e:
            logger.debug(f"AI Context: could not load user simulation history: {e}")
            return []

    @staticmethod
    def _get_simulation_skill_gaps(user_id: int) -> List[Dict]:
        """
        Analyze simulation results to identify skill gaps.
        Returns areas where user needs improvement based on simulation performance.
        """
        try:
            from api.simulations.models import SimulationResult

            # Get all user's simulation results
            results = SimulationResult.objects.filter(
                user_id=user_id
            ).select_related("template", "template__domain").order_by("-completed_at")[:5]

            gaps = []
            for result in results:
                # Only identify gaps for scores below 80%
                if result.final_score < 80:
                    # Extract weaknesses from AI analysis
                    for weakness in (result.weaknesses or [])[:3]:
                        gap = {
                            "area": weakness,
                            "source_simulation": result.template.title,
                            "domain": result.template.domain.name if result.template.domain else "General",
                            "score": result.final_score,
                            "recommendation": None,  # Will be filled by AI
                        }
                        # Find matching course recommendation
                        if result.recommendations:
                            for rec in result.recommendations[:1]:
                                gap["recommendation"] = rec
                        gaps.append(gap)

            return gaps[:5]  # Limit to top 5 gaps
        except Exception as e:
            logger.debug(f"AI Context: could not analyze skill gaps: {e}")
            return []

    @staticmethod
    def get_simulations_for_course(course_id: int) -> List[Dict]:
        """
        Get simulations related to a specific course.
        Used for post-course simulation recommendations.
        """
        try:
            from api.simulations.models import SimulationTemplate
            from api.courses.models import Course

            course = Course.objects.get(id=course_id)

            # Find simulations in the same domain/category
            simulations = SimulationTemplate.objects.filter(
                is_active=True,
            ).filter(
                models.Q(domain=course.domain) | models.Q(category=course.category)
            ).only(
                "id", "title", "title_ar", "slug", "difficulty",
                "experience_type", "estimated_minutes", "xp_reward",
            )[:5]

            return [
                {
                    "id": s.id,
                    "title": s.title,
                    "title_ar": s.title_ar or "",
                    "slug": s.slug,
                    "difficulty": s.difficulty,
                    "experience_type": s.experience_type,
                    "estimated_minutes": s.estimated_minutes,
                    "xp_reward": s.xp_reward,
                    "domain_match": s.domain_id == course.domain_id if s.domain_id else False,
                    "category_match": s.category_id == course.category_id if s.category_id else False,
                }
                for s in simulations
            ]
        except Exception as e:
            logger.debug(f"AI Context: could not get simulations for course {course_id}: {e}")
            return []

    # ------------------------------------------------------------------
    # TRANSLATION CONTEXT
    # ------------------------------------------------------------------

    @staticmethod
    def get_translation_context(course_id: int) -> Dict:
        """Get context for translation AI (category, difficulty, glossary)."""
        from api.translation.models import TranslationGlossary

        course_ctx = AIContextService.get_course_context(course_id) or {}
        glossary = list(
            TranslationGlossary.objects.all()[:50].values("term_en", "term_ar")
        )

        return {
            "course_category": course_ctx.get("category", ""),
            "course_difficulty": course_ctx.get("difficulty", ""),
            "glossary": glossary,
        }


# Singleton accessor
_service = AIContextService()


def get_ai_context_service() -> AIContextService:
    return _service
