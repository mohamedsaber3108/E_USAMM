"""
AI Background Tasks
Async processing for assessment, evaluation, and quiz generation
"""

import logging
from django.utils import timezone

logger = logging.getLogger(__name__)


def process_assessment(user_id: int, answers: dict, assessment_id: int):
    """
    Process user assessment with AI
    - Analyze answers
    - Generate learning path
    - Update user profile
    - Notify user
    """
    from api.users.models import User
    from services.ai_service import get_ai_service
    from services.gamification_service import get_gamification_service
    from services.notification_service import send_notification_email

    try:
        user = User.objects.get(id=user_id)
        ai = get_ai_service()
        gamif = get_gamification_service()

        # 1. AI analyzes answers
        analysis = ai.analyze_assessment(answers)

        # 2. Update user profile with assessment results
        try:
            profile = user.profile
            profile.assessment_completed = True
            profile.assessment_date = timezone.now()
            profile.skill_level = analysis.get("skill_level", "intermediate")
            profile.save()
        except Exception as e:
            logger.warning(f"Could not update profile: {e}")

        # 3. Award XP for completing assessment
        gamif.award_xp(user, "assessment_complete", amount=50)

        logger.info(f"Assessment processed for user {user_id}")

        return {
            "success": True,
            "skill_level": analysis.get("skill_level"),
            "strengths": analysis.get("strengths", []),
            "gaps": analysis.get("gaps", []),
        }

    except Exception as e:
        logger.error(f"Assessment processing failed: {e}")
        return {"success": False, "error": str(e)}


def generate_learning_path(user_id: int, career_goal_id: int):
    """
    Generate AI-powered learning path for user
    """
    from api.users.models import User
    from api.careers.models import CareerGoal
    from services.ai_service import get_ai_service
    from services.path_service import get_path_service

    try:
        user = User.objects.get(id=user_id)
        career_goal = CareerGoal.objects.get(id=career_goal_id)

        ai = get_ai_service()
        path_service = get_path_service()

        # Get user profile for context
        try:
            profile = user.profile
            skill_level = profile.skill_level or "beginner"
            time_commitment = getattr(profile, "time_commitment", 5)
        except:
            skill_level = "beginner"
            time_commitment = 5

        # AI recommends path
        path_data = ai.recommend_path(
            user_profile={"time_commitment": time_commitment},
            career_goal=career_goal.title,
            skill_level=skill_level,
        )

        # Create path
        path = path_service.create_ai_path(user, path_data, career_goal)

        logger.info(f"Learning path generated for user {user_id}")

        return {"success": True, "path": path}

    except Exception as e:
        logger.error(f"Path generation failed: {e}")
        return {"success": False, "error": str(e)}


def evaluate_assignment(user_id: int, assignment_id: int, submission_text: str):
    """
    Evaluate assignment submission using AI
    """
    from api.users.models import User
    from services.ai_service import get_ai_service
    from services.gamification_service import get_gamification_service

    try:
        user = User.objects.get(id=user_id)
        ai = get_ai_service()
        gamif = get_gamification_service()

        # Get assignment details (placeholder)
        assignment_instructions = "Complete the assignment"
        rubric = {
            "criteria": [
                {"name": "Understanding", "weight": 40},
                {"name": "Application", "weight": 30},
                {"name": "Communication", "weight": 30},
            ]
        }

        # Evaluate
        result = ai.evaluate_submission(
            assignment_instructions, submission_text, rubric
        )

        # Award XP based on score
        if result.get("score", 0) >= 90:
            gamif.award_xp(user, "assignment_90", source_id=assignment_id)
        elif result.get("score", 0) >= 70:
            gamif.award_xp(user, "assignment_70", source_id=assignment_id)
        elif result.get("score", 0) >= 50:
            gamif.award_xp(user, "assignment_50", source_id=assignment_id)

        logger.info(f"Assignment evaluated for user {user_id}")

        return {"success": True, "result": result}

    except Exception as e:
        logger.error(f"Assignment evaluation failed: {e}")
        return {"success": False, "error": str(e)}


def generate_quiz_variants(card_id: int, count: int = 3):
    """
    Generate quiz question variants
    """
    from api.courses.models import Card
    from services.ai_service import get_ai_service

    try:
        card = Card.objects.get(id=card_id)
        ai = get_ai_service()

        original_question = card.content
        options = card.details.get("options", [])

        variants = ai.generate_quiz_variants(original_question, options, count)

        logger.info(f"Generated {len(variants)} quiz variants for card {card_id}")

        return {"success": True, "variants": variants}

    except Exception as e:
        logger.error(f"Quiz variant generation failed: {e}")
        return {"success": False, "error": str(e)}
