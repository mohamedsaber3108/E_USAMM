"""
Gamification Service
Handles XP, badges, levels, streaks, and challenges
"""

from django.db import transaction
from django.utils import timezone
from datetime import date
import logging

logger = logging.getLogger(__name__)

# Level system configuration
LEVEL_SYSTEM = [
    (1, "Explorer", 0),
    (2, "Learner", 500),
    (3, "Practitioner", 1500),
    (4, "Builder", 3500),
    (5, "Specialist", 7000),
    (6, "Expert", 12000),
    (7, "Mentor", 20000),
    (8, "Master", 32000),
    (9, "Pioneer", 50000),
    (10, "Luminary", 75000),
]

# XP reward configuration
XP_REWARDS = {
    "knowledge_card": 10,
    "practice_card": 12,
    "practice_problem": 15,
    "quiz_first_try": 20,
    "quiz_retry": 10,
    "challenge_card_90": 30,
    "challenge_card_70": 20,
    "challenge_card_50": 10,
    "discussion_card": 15,
    "summary_card": 5,
    "resource_card": 5,
    "module_complete": 75,
    "course_complete": 200,
    "bundle_complete": 500,
    "path_complete": 750,
    "roadmap_milestone": 100,
    "assignment_90": 80,
    "assignment_70": 55,
    "assignment_50": 30,
    "daily_login": 5,
    "streak_7": 50,
    "streak_14": 100,
    "streak_30": 250,
    "streak_60": 500,
    "first_card": 25,
    "first_course_done": 100,
    "first_discussion_post": 20,
    "discussion_answer_accepted": 50,
}


class GamificationService:
    """Service for gamification features"""

    @transaction.atomic
    def award_xp(
        self,
        user,
        source: str,
        amount: int = None,
        source_id: int = None,
        source_type: str = None,
        description: str = "",
    ) -> dict:
        """
        Award XP to user and check for level up.
        Idempotent: duplicate (user, source, source_type, source_id) returns zero XP.

        Returns:
            dict with keys: xp_awarded, new_total, leveled_up, new_level, badges_earned
        """
        from api.gamification.models import XPTransaction
        from api.users.models import UserProfile

        # Get XP amount from config if not specified
        if amount is None:
            amount = XP_REWARDS.get(source, 10)

        # Idempotency check — prevent duplicate XP for same event
        unique_key = {
            "user": user,
            "source": source,
            "source_type": source_type or "",
            "source_id": source_id or 0,
        }
        if XPTransaction.objects.filter(**unique_key).exists():
            profile, _ = UserProfile.objects.get_or_create(user=user)
            level_data = self.get_level_for_xp(profile.total_xp)
            return {
                "xp_awarded": 0,
                "old_total": profile.total_xp,
                "new_total": profile.total_xp,
                "leveled_up": False,
                "old_level": profile.current_level,
                "new_level": profile.current_level,
                "level_name": level_data["name"],
                "badges_earned": [],
                "duplicate": True,
            }

        # Get or create user profile
        profile, created = UserProfile.objects.get_or_create(user=user)

        # Store old level
        old_level = profile.current_level
        old_xp = profile.total_xp

        # Add XP
        profile.total_xp += amount

        # Check for level up
        new_level_data = self.get_level_for_xp(profile.total_xp)
        profile.current_level = new_level_data["level"]
        profile.save()

        # Create transaction record
        XPTransaction.objects.create(
            user=user,
            amount=amount,
            source=source,
            description=description or f"XP from {source}",
            source_type=source_type or "",
            source_id=source_id or 0,
        )

        # Check for badges
        new_badges = self.check_all_badges(user)

        return {
            "xp_awarded": amount,
            "old_total": old_xp,
            "new_total": profile.total_xp,
            "leveled_up": profile.current_level > old_level,
            "old_level": old_level,
            "new_level": profile.current_level,
            "level_name": new_level_data["name"],
            "badges_earned": new_badges,
        }

    def check_all_badges(self, user) -> list:
        """
        Check if user qualifies for any badges
        Returns list of newly earned badges
        """
        from api.gamification.models import Badge, UserBadge

        newly_earned = []
        all_badges = Badge.objects.filter(active=True)

        for badge in all_badges:
            # Skip if already earned
            if UserBadge.objects.filter(user=user, badge=badge).exists():
                continue

            # Check if criteria met
            if self._meets_criteria(user, badge):
                UserBadge.objects.create(user=user, badge=badge)
                newly_earned.append(
                    {
                        "id": badge.id,
                        "title": badge.title,
                        "icon": badge.icon,
                        "xp_reward": badge.xp_reward,
                    }
                )

                # Award badge XP
                if badge.xp_reward > 0:
                    self.award_xp(
                        user,
                        "badge_earned",
                        amount=badge.xp_reward,
                        source_id=badge.id,
                        source_type="badge",
                        description=f"Badge earned: {badge.title}",
                    )

        return newly_earned

    def update_streak(self, user) -> dict:
        """
        Update user's daily login streak
        Returns: dict with current_streak, longest_streak, streak_extended
        """
        from api.users.models import UserProfile

        try:
            profile = user.profile
        except UserProfile.DoesNotExist:
            from api.users.models import UserProfile

            profile = UserProfile.objects.create(user=user)

        today = date.today()

        # Check if already counted today
        if profile.last_activity_date == today:
            return {
                "current_streak": profile.current_streak,
                "longest_streak": profile.longest_streak,
                "streak_extended": False,
                "message": "Already counted for today",
            }

        # Check if streak continues (logged in yesterday)
        yesterday = date.today() - timezone.timedelta(days=1)

        if profile.last_activity_date == yesterday:
            # Streak continues
            profile.current_streak += 1
        elif (
            profile.last_activity_date is None or profile.last_activity_date < yesterday
        ):
            # Streak broken, reset
            profile.current_streak = 1

        # Update longest streak if needed
        if profile.current_streak > profile.longest_streak:
            profile.longest_streak = profile.current_streak

        # Update last activity
        profile.last_activity_date = today
        profile.save()

        # Check for streak milestone badges
        streak_milestones = {
            7: "streak_7",
            14: "streak_14",
            30: "streak_30",
            60: "streak_60",
        }

        if profile.current_streak in streak_milestones:
            self.award_xp(
                user,
                streak_milestones[profile.current_streak],
                description=f"Streak milestone: {profile.current_streak} days",
            )

        return {
            "current_streak": profile.current_streak,
            "longest_streak": profile.longest_streak,
            "streak_extended": True,
            "message": f"Streak: {profile.current_streak} days",
        }

    def get_level_for_xp(self, total_xp: int) -> dict:
        """
        Get level data for given XP amount
        Returns: dict with level, name, min_xp, next_level_xp, progress_pct
        """
        current_level = LEVEL_SYSTEM[0]
        next_level = None

        # Find current level
        for i, (level_num, level_name, min_xp) in enumerate(LEVEL_SYSTEM):
            if total_xp >= min_xp:
                current_level = (level_num, level_name, min_xp)
                if i + 1 < len(LEVEL_SYSTEM):
                    next_level = LEVEL_SYSTEM[i + 1]

        # Calculate progress to next level
        if next_level:
            current_min = current_level[2]
            next_min = next_level[2]
            progress_pct = int(
                ((total_xp - current_min) / (next_min - current_min)) * 100
            )
        else:
            progress_pct = 100  # Max level

        return {
            "level": current_level[0],
            "name": current_level[1],
            "min_xp": current_level[2],
            "next_level_xp": next_level[2] if next_level else None,
            "next_level_name": next_level[1] if next_level else None,
            "progress_pct": min(progress_pct, 100),
        }

    def _meets_criteria(self, user, badge) -> bool:
        """Check if user meets badge criteria"""
        from api.courses.models import CourseEnrollment
        from api.users.models import UserProfile

        criteria_type = badge.criteria_type
        criteria_value = badge.criteria_value

        try:
            if criteria_type == "courses_completed":
                count = CourseEnrollment.objects.filter(
                    user=user, status="completed"
                ).count()
                return count >= criteria_value

            elif criteria_type == "total_xp":
                try:
                    profile = UserProfile.objects.get(user=user)
                    return profile.total_xp >= criteria_value
                except UserProfile.DoesNotExist:
                    return False

            elif criteria_type == "streak_days":
                try:
                    profile = UserProfile.objects.get(user=user)
                    return profile.longest_streak >= criteria_value
                except UserProfile.DoesNotExist:
                    return False

            elif criteria_type == "cards_completed":
                from api.courses.models import CardProgress

                count = CardProgress.objects.filter(
                    enrollment__user=user, is_completed=True
                ).count()
                return count >= criteria_value

            elif criteria_type == "level_reached":
                try:
                    profile = UserProfile.objects.get(user=user)
                    return profile.current_level >= criteria_value
                except UserProfile.DoesNotExist:
                    return False

            return False
        except Exception as e:
            logger.error(f"Badge criteria check failed: {e}")
            return False

    def get_user_stats(self, user) -> dict:
        """Get gamification stats for a user"""
        from api.gamification.models import Badge, UserBadge, XPTransaction

        try:
            profile = user.profile
            total_xp = profile.total_xp
            current_level = profile.current_level
            current_streak = profile.current_streak
            longest_streak = profile.longest_streak
        except:
            total_xp = 0
            current_level = 1
            current_streak = 0
            longest_streak = 0

        badges_earned = UserBadge.objects.filter(user=user).count()
        total_badges = Badge.objects.filter(active=True).count()

        level_data = self.get_level_for_xp(total_xp)

        return {
            "total_xp": total_xp,
            "current_level": current_level,
            "level_name": level_data["name"],
            "next_level_xp": level_data.get("next_level_xp"),
            "progress_to_next_level": level_data["progress_pct"],
            "current_streak": current_streak,
            "longest_streak": longest_streak,
            "badges_earned": badges_earned,
            "total_badges": total_badges,
        }

    def check_badge_eligibility(self, user, badge) -> bool:
        """
        Check if user is eligible for a specific badge.

        Args:
            user: User object
            badge: Badge object or badge_id

        Returns:
            bool: True if user meets criteria and hasn't earned the badge yet
        """
        from api.gamification.models import Badge, UserBadge

        if isinstance(badge, int):
            try:
                badge = Badge.objects.get(id=badge, active=True)
            except Badge.DoesNotExist:
                return False

        # Check if already earned
        if UserBadge.objects.filter(user=user, badge=badge).exists():
            return False

        # Check criteria
        return self._meets_criteria(user, badge)

    def award_badge(self, user, badge, send_notification=True) -> dict:
        """
        Award a badge to a user.

        Args:
            user: User object
            badge: Badge object or badge_id
            send_notification: Whether to send notification email

        Returns:
            dict: Result with badge info and XP awarded
        """
        from api.gamification.models import Badge, UserBadge

        if isinstance(badge, int):
            try:
                badge = Badge.objects.get(id=badge, active=True)
            except Badge.DoesNotExist:
                return {"success": False, "error": "Badge not found"}

        # Check if already earned
        if UserBadge.objects.filter(user=user, badge=badge).exists():
            return {"success": False, "error": "Badge already earned"}

        # Award badge
        user_badge = UserBadge.objects.create(user=user, badge=badge)

        # Award XP
        xp_result = None
        if badge.xp_reward > 0:
            xp_result = self.award_xp(
                user,
                "badge_earned",
                amount=badge.xp_reward,
                source_id=badge.id,
                source_type="badge",
                description=f"Badge earned: {badge.title}",
            )

        # Send notification
        if send_notification:
            try:
                from services.notification_service import NotificationService

                NotificationService.send_achievement_email(user, badge)
            except Exception as e:
                logger.warning(f"Failed to send badge email: {e}")

        return {
            "success": True,
            "badge": {
                "id": badge.id,
                "title": badge.title,
                "icon": badge.icon,
                "xp_reward": badge.xp_reward,
            },
            "xp_awarded": badge.xp_reward if xp_result else 0,
            "earned_at": user_badge.earned_at,
        }

    def get_user_badges(self, user, badge_type=None) -> list:
        """
        Get all badges earned by a user.

        Args:
            user: User object
            badge_type: Filter by badge type (optional)

        Returns:
            list: List of badge dictionaries
        """
        from api.gamification.models import UserBadge

        queryset = UserBadge.objects.filter(user=user).select_related("badge")

        if badge_type:
            queryset = queryset.filter(badge__badge_type=badge_type)

        return [
            {
                "id": ub.badge.id,
                "title": ub.badge.title,
                "title_ar": ub.badge.title_ar,
                "description": ub.badge.description,
                "icon": ub.badge.icon,
                "color_hex": ub.badge.color_hex,
                "badge_type": ub.badge.badge_type,
                "xp_reward": ub.badge.xp_reward,
                "earned_at": ub.earned_at,
            }
            for ub in queryset
        ]

    def process_card_completion(self, user, card, enrollment) -> dict:
        """
        Process gamification for card completion.
        Awards XP, updates streak, checks for badges.

        Args:
            user: User object
            card: Card object
            enrollment: CourseEnrollment object

        Returns:
            dict: Results with XP, streak, and badge info
        """
        from api.courses.models import CardProgress

        # Determine XP based on card type
        card_type_xp_map = {
            "knowledge": XP_REWARDS.get("knowledge_card", 10),
            "practice": XP_REWARDS.get("practice_card", 12),
            "quiz": XP_REWARDS.get("quiz_first_try", 20),
            "challenge": XP_REWARDS.get("challenge_card_90", 30),
            "action": XP_REWARDS.get("discussion_card", 15),
        }

        card_type = getattr(card, "card_type", "knowledge")
        xp_amount = card_type_xp_map.get(card_type, 10)

        # Award XP
        xp_result = self.award_xp(
            user,
            source=f"{card_type}_card",
            amount=xp_amount,
            source_id=card.id,
            source_type="card",
            description=f"Completed card: {card.title}",
        )

        # Update streak
        streak_result = self.update_streak(user)

        # Check for badges
        new_badges = self.check_all_badges(user)

        return {"xp": xp_result, "streak": streak_result, "badges": new_badges}


# Singleton instance
_gamification_service = None


def get_gamification_service() -> GamificationService:
    """Get or create gamification service instance"""
    global _gamification_service
    if _gamification_service is None:
        _gamification_service = GamificationService()
    return _gamification_service
