"""
Gamification Service for E-USAM backend.

This module provides gamification functionality including points calculation,
level progression, badge management, streak bonuses, and leaderboard tracking.
It implements a points-based progression system to motivate learners.

Key Features:
    - Points calculation for cards, courses, and streaks
    - Level progression system with increasing thresholds
    - Speed bonuses for fast course completion
    - Streak maintenance rewards

Example:
    >>> from services.gamification_service import get_gamification_service
    >>> service = get_gamification_service()
    >>> points = service.calculate_card_points('quiz', is_correct=True)
    >>> level = service.get_level_for_points(500)
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


class GamificationService:
    """
    Service for managing gamification features.

    Handles points calculation, level progression, and achievement-related
    gamification mechanics. Uses a tiered level system with increasing
    point requirements.

    Attributes:
        points_per_card: Base points awarded per card completion.
        points_per_course_completion: Base points for course completion.
        points_per_streak_day: Points awarded per day of streak.

    Example:
        >>> service = GamificationService()
        >>> level = service.get_level_for_points(1500)
        >>> print(level)  # 6
    """

    def __init__(self):
        """
        Initialize the gamification service with default point values.

        Sets up base point values for various activities.
        """
        self.points_per_card = 10
        self.points_per_course_completion = 100
        self.points_per_streak_day = 5

    def calculate_card_points(self, card_type: str, is_correct: bool = True) -> int:
        """
        Calculate points for completing a card.

        Different card types award different point values. Quiz cards
        award half points for incorrect answers.

        Args:
            card_type: The type of card ('knowledge', 'quiz', 'action',
                'discussion', 'power').
            is_correct: Whether the answer was correct (for quiz cards).
                Defaults to True.

        Returns:
            int: The number of points earned.

        Example:
            >>> service = GamificationService()
            >>> service.calculate_card_points('quiz', is_correct=True)
            15
            >>> service.calculate_card_points('quiz', is_correct=False)
            7
        """
        base_points = {
            "knowledge": 10,
            "quiz": 15,
            "action": 20,
            "discussion": 15,
            "power": 25,
        }
        points = base_points.get(card_type, 10)
        if card_type == "quiz" and not is_correct:
            points = points // 2  # Half points for incorrect quiz
        return points

    def calculate_course_completion_bonus(
        self, total_points: int, completion_time_days: int
    ) -> int:
        """
        Calculate bonus points for course completion.

        Awards a base completion bonus plus additional speed bonuses
        for completing courses quickly.

        Args:
            total_points: The total points earned during the course.
            completion_time_days: Number of days taken to complete the course.

        Returns:
            int: The bonus points to award.

        Example:
            >>> service = GamificationService()
            >>> service.calculate_course_completion_bonus(500, 5)  # Fast completion
            150
            >>> service.calculate_course_completion_bonus(500, 20)  # Normal completion
            100
        """
        bonus = self.points_per_course_completion
        # Speed bonus for completing under 7 days
        if completion_time_days <= 7:
            bonus += 50
        elif completion_time_days <= 14:
            bonus += 25
        return bonus

    def calculate_streak_bonus(self, streak_days: int) -> int:
        """
        Calculate bonus points for maintaining a learning streak.

        Awards increasing bonuses for longer streaks with milestone
        rewards at 7, 14, and 30 days.

        Args:
            streak_days: The current streak length in days.

        Returns:
            int: The streak bonus points.

        Example:
            >>> service = GamificationService()
            >>> service.calculate_streak_bonus(7)
            25
            >>> service.calculate_streak_bonus(30)
            100
        """
        if streak_days >= 30:
            return 100
        elif streak_days >= 14:
            return 50
        elif streak_days >= 7:
            return 25
        return streak_days * self.points_per_streak_day

    def get_level_for_points(self, total_points: int) -> int:
        """
        Calculate user level based on total points.

        Uses a tiered progression system where each level requires
        more points than the previous one.

        Level thresholds:
            - Level 1: 0-100 points
            - Level 2: 101-300 points
            - Level 3: 301-600 points
            - Level 4: 601-1000 points
            - Level 5: 1001-1500 points
            - Level 6+: Each level requires 500 more points

        Args:
            total_points: The user's total accumulated points.

        Returns:
            int: The calculated level (minimum 1).

        Example:
            >>> service = GamificationService()
            >>> service.get_level_for_points(50)
            1
            >>> service.get_level_for_points(500)
            4
        """
        if total_points < 100:
            return 1
        elif total_points < 300:
            return 2
        elif total_points < 600:
            return 3
        elif total_points < 1000:
            return 4
        elif total_points < 1500:
            return 5
        else:
            # Each additional level requires 500 more points
            return 5 + (total_points - 1500) // 500

    def get_points_for_next_level(self, current_level: int) -> int:
        """
        Get the total points needed for the next level.

        Args:
            current_level: The user's current level.

        Returns:
            int: The total points required to reach the next level.

        Example:
            >>> service = GamificationService()
            >>> service.get_points_for_next_level(1)
            100
            >>> service.get_points_for_next_level(5)
            1500
        """
        level_thresholds = [0, 100, 300, 600, 1000, 1500]
        if current_level < len(level_thresholds):
            return level_thresholds[current_level]
        return 1500 + (current_level - 5) * 500


# Singleton instance
_gamification_service_instance: Optional[GamificationService] = None


def get_gamification_service() -> GamificationService:
    """
    Get the gamification service singleton instance.

    Returns the global GamificationService instance, creating it if
    necessary. Use this function instead of directly instantiating
    GamificationService to ensure consistent state across the application.

    Returns:
        GamificationService: The singleton gamification service instance.

    Example:
        >>> service = get_gamification_service()
        >>> level = service.get_level_for_points(1000)
    """
    global _gamification_service_instance
    if _gamification_service_instance is None:
        _gamification_service_instance = GamificationService()
    return _gamification_service_instance
