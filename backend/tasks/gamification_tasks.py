"""
Gamification Background Tasks
Async processing for XP, badges, challenges, and streaks
"""

import logging
from django.utils import timezone
from datetime import timedelta

logger = logging.getLogger(__name__)


def award_course_completion_xp(user_id: int, course_id: int):
    """
    Award XP for completing a course
    """
    from api.users.models import User
    from api.courses.models import Course
    from services.gamification_service import get_gamification_service

    try:
        user = User.objects.get(id=user_id)
        course = Course.objects.get(id=course_id)
        gamif = get_gamification_service()

        # Award course completion XP
        result = gamif.award_xp(
            user,
            "course_complete",
            source_id=course.id,
            source_type="course",
            description=f"Completed course: {course.title}",
        )

        logger.info(f"Awarded course completion XP to user {user_id}")

        return {"success": True, "xp_result": result}

    except Exception as e:
        logger.error(f"Course completion XP award failed: {e}")
        return {"success": False, "error": str(e)}


def check_badge_progress(user_id: int):
    """
    Check and award any badges user has earned
    """
    from api.users.models import User
    from services.gamification_service import get_gamification_service

    try:
        user = User.objects.get(id=user_id)
        gamif = get_gamification_service()

        # Check all badges
        new_badges = gamif.check_all_badges(user)

        logger.info(
            f"Checked badge progress for user {user_id}: {len(new_badges)} new badges"
        )

        return {"success": True, "new_badges": new_badges}

    except Exception as e:
        logger.error(f"Badge progress check failed: {e}")
        return {"success": False, "error": str(e)}


def update_daily_challenges():
    """
    Update daily challenges for all users
    """
    from api.gamification.models import Challenge, UserChallenge
    from django.contrib.auth import get_user_model

    User = get_user_model()

    try:
        today = timezone.now().date()

        # Get active daily challenges
        daily_challenges = Challenge.objects.filter(
            challenge_type="daily",
            active=True,
            starts_at__date__lte=today,
            ends_at__date__gte=today,
        )

        # Mark expired challenges
        UserChallenge.objects.filter(
            status="active", challenge__ends_at__lt=timezone.now()
        ).update(status="expired")

        logger.info(f"Updated {daily_challenges.count()} daily challenges")

        return {"success": True}

    except Exception as e:
        logger.error(f"Daily challenges update failed: {e}")
        return {"success": False, "error": str(e)}


def process_streak_recovery(user_id: int):
    """
    Process streak recovery for inactive users
    """
    from api.users.models import User
    from services.gamification_service import get_gamification_service

    try:
        user = User.objects.get(id=user_id)
        gamif = get_gamification_service()

        # Update streak (will reset if broken)
        result = gamif.update_streak(user)

        logger.info(f"Processed streak recovery for user {user_id}")

        return {"success": True, "streak_result": result}

    except Exception as e:
        logger.error(f"Streak recovery failed: {e}")
        return {"success": False, "error": str(e)}


def update_daily_streak(user_id: int, activity_date=None):
    """
    Update user's daily streak based on learning activity.
    
    This task should be called when a user performs a learning activity
    (completes a card, lesson, or course).
    
    Args:
        user_id: The user's ID
        activity_date: Optional date for the activity (defaults to today)
    
    Returns:
        dict with streak info: current_streak, longest_streak, streak_extended, milestone_reached
    """
    from api.users.models import User
    from api.gamification.models import DailyStreak
    from django.utils import timezone
    
    try:
        user = User.objects.get(id=user_id)
        
        if activity_date is None:
            activity_date = timezone.now().date()
        
        # Get or create streak record
        streak, created = DailyStreak.objects.get_or_create(
            user=user,
            defaults={
                "current_streak": 0,
                "longest_streak": 0,
                "last_activity_date": None,
            }
        )
        
        # Track if this is a milestone
        milestone_reached = None
        old_streak = streak.current_streak
        
        # Update streak using the model's method
        streak_extended = streak.update_streak(activity_date)
        
        # Check for streak milestones
        streak_milestones = [7, 14, 30, 60, 100]
        if streak.current_streak in streak_milestones and old_streak != streak.current_streak:
            milestone_reached = streak.current_streak
            
            # Award XP for milestone
            from services.gamification_service import get_gamification_service
            gamif = get_gamification_service()
            
            milestone_xp = {
                7: 50,
                14: 100,
                30: 250,
                60: 500,
                100: 1000,
            }
            
            gamif.award_xp(
                user,
                source=f"streak_{streak.current_streak}",
                amount=milestone_xp.get(streak.current_streak, 50),
                description=f"Streak milestone: {streak.current_streak} days",
            )
        
        # Also sync with UserProfile for backwards compatibility
        from api.users.models import UserProfile
        try:
            profile = user.profile
            profile.current_streak = streak.current_streak
            profile.longest_streak = streak.longest_streak
            profile.last_activity_date = streak.last_activity_date
            profile.save(update_fields=["current_streak", "longest_streak", "last_activity_date"])
        except UserProfile.DoesNotExist:
            pass
        
        logger.info(
            f"Updated daily streak for user {user_id}: {streak.current_streak} days"
        )
        
        return {
            "success": True,
            "current_streak": streak.current_streak,
            "longest_streak": streak.longest_streak,
            "streak_extended": streak_extended,
            "milestone_reached": milestone_reached,
        }
        
    except Exception as e:
        logger.error(f"Daily streak update failed: {e}")
        return {"success": False, "error": str(e)}


def check_streak_warnings():
    """
    Check all users for streak warnings (about to lose streak).
    Send warning emails to users who haven't been active today
    but were active yesterday.
    
    This should be run as a scheduled task in the evening.
    """
    from api.gamification.models import DailyStreak
    from api.users.models import User
    from django.utils import timezone
    from services.notification_service import NotificationService
    
    try:
        today = timezone.now().date()
        yesterday = today - timezone.timedelta(days=1)
        
        # Find users with active streaks who haven't been active today
        # but were active yesterday (at risk of losing streak)
        at_risk_streaks = DailyStreak.objects.filter(
            last_activity_date=yesterday,
            current_streak__gte=3,  # Only warn for streaks of 3+ days
        ).select_related("user")
        
        warnings_sent = 0
        for streak in at_risk_streaks:
            try:
                NotificationService.send_streak_warning_email(
                    streak.user, 
                    streak.current_streak
                )
                warnings_sent += 1
            except Exception as e:
                logger.warning(
                    f"Failed to send streak warning to user {streak.user.id}: {e}"
                )
        
        logger.info(f"Sent {warnings_sent} streak warning notifications")
        return {"success": True, "warnings_sent": warnings_sent}
        
    except Exception as e:
        logger.error(f"Streak warning check failed: {e}")
        return {"success": False, "error": str(e)}


def award_card_xp(
    user_id: int, card_id: int, card_type: str, is_first_try: bool = True
):
    """
    Award XP for completing a card
    """
    from api.users.models import User
    from api.courses.models import Card
    from services.gamification_service import get_gamification_service

    try:
        user = User.objects.get(id=user_id)
        card = Card.objects.get(id=card_id)
        gamif = get_gamification_service()

        # Determine XP source
        if card_type == "quiz":
            source = "quiz_first_try" if is_first_try else "quiz_retry"
        elif card_type == "knowledge":
            source = "knowledge_card"
        elif card_type == "action":
            source = "practice_card"
        elif card_type == "discussion":
            source = "discussion_card"
        else:
            source = "knowledge_card"

        result = gamif.award_xp(
            user,
            source,
            source_id=card.id,
            source_type="card",
            description=f"Completed {card_type} card: {card.title}",
        )

        logger.info(f"Awarded card XP to user {user_id}")

        return {"success": True, "xp_result": result}

    except Exception as e:
        logger.error(f"Card XP award failed: {e}")
        return {"success": False, "error": str(e)}


def check_challenge_completion(user_id: int, action_type: str):
    """
    Check if user completed any challenges with this action
    """
    from api.users.models import User
    from api.gamification.models import Challenge, UserChallenge
    from services.gamification_service import get_gamification_service

    try:
        user = User.objects.get(id=user_id)
        gamif = get_gamification_service()

        # Get active challenges for this action type
        now = timezone.now()
        active_challenges = Challenge.objects.filter(
            active=True, action_type=action_type, starts_at__lte=now, ends_at__gte=now
        )

        completed = []

        for challenge in active_challenges:
            user_challenge, created = UserChallenge.objects.get_or_create(
                user=user, challenge=challenge, defaults={"status": "active"}
            )

            if user_challenge.status != "active":
                continue

            # Increment progress
            user_challenge.progress += 1

            # Check if completed
            if user_challenge.progress >= challenge.target_count:
                user_challenge.status = "completed"
                user_challenge.completed_at = now

                # Award XP
                gamif.award_xp(
                    user,
                    "challenge_complete",
                    amount=challenge.xp_reward,
                    source_id=challenge.id,
                    source_type="challenge",
                    description=f"Completed challenge: {challenge.title}",
                )

                completed.append(
                    {
                        "challenge_id": challenge.id,
                        "title": challenge.title,
                        "xp_reward": challenge.xp_reward,
                    }
                )

            user_challenge.save()

        logger.info(
            f"Checked challenge completion for user {user_id}: {len(completed)} completed"
        )

        return {"success": True, "completed": completed}

    except Exception as e:
        logger.error(f"Challenge completion check failed: {e}")
        return {"success": False, "error": str(e)}


def get_leaderboard(period: str = "weekly", limit: int = 10):
    """
    Get leaderboard of top users by XP
    """
    from api.users.models import User
    from api.gamification.models import XPTransaction
    from django.db.models import Sum

    try:
        now = timezone.now()

        if period == "daily":
            start_date = now - timedelta(days=1)
        elif period == "weekly":
            start_date = now - timedelta(weeks=1)
        elif period == "monthly":
            start_date = now - timedelta(days=30)
        else:
            start_date = None

        # Get XP totals
        if start_date:
            xp_totals = (
                XPTransaction.objects.filter(created_at__gte=start_date)
                .values("user")
                .annotate(total_xp=Sum("amount"))
                .order_by("-total_xp")[:limit]
            )
        else:
            xp_totals = (
                XPTransaction.objects.values("user")
                .annotate(total_xp=Sum("amount"))
                .order_by("-total_xp")[:limit]
            )

        # Get user details
        leaderboard = []
        for entry in xp_totals:
            try:
                user = User.objects.get(id=entry["user"])
                leaderboard.append(
                    {
                        "user_id": user.id,
                        "username": user.username,
                        "email": user.email,
                        "total_xp": entry["total_xp"],
                    }
                )
            except User.DoesNotExist:
                continue

        return {"success": True, "leaderboard": leaderboard}

    except Exception as e:
        logger.error(f"Leaderboard generation failed: {e}")
        return {"success": False, "error": str(e)}
