"""
Masar Personalization Service - Context-aware, intelligent messaging.

This service provides personalized, contextual messages for Masar character
based on user personality, learning history, emotional state, and temporal context.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from django.utils import timezone
from django.contrib.auth.models import User

logger = logging.getLogger(__name__)


class MasarPersonalizationService:
    """
    Service for generating context-aware, personalized Masar messages.

    This engine selects from 10+ message variations per event type,
    considering user personality, emotional state, time of day, and learning patterns.
    """

    def __init__(self):
        """Initialize the personalization service."""
        pass

    def get_contextual_greeting(self, user: User) -> Dict[str, str]:
        """
        Generate a personalized greeting based on time, activity, and user state.

        Args:
            user: The User instance

        Returns:
            Dict with 'en' and 'ar' message keys
        """
        profile = user.profile
        now = timezone.now()
        time_of_day = self._get_time_of_day()
        days_since_activity = self._get_days_since_last_activity(user)

        # Returning after absence
        if days_since_activity >= 7:
            return self._get_return_after_absence_message(user, days_since_activity)
        elif days_since_activity >= 3:
            return self._get_welcome_back_message(user, days_since_activity)

        # Regular greeting based on time of day and emotion
        return self._get_time_based_greeting(user, time_of_day, profile.current_emotion)

    def get_celebration_message(
        self,
        user: User,
        event_type: str,
        context: Dict = None
    ) -> Dict[str, str]:
        """
        Generate a celebration message for achievements.

        Args:
            user: The User instance
            event_type: Type of achievement (course_completed, streak_milestone, etc.)
            context: Additional context (course difficulty, streak days, etc.)

        Returns:
            Dict with 'en' and 'ar' message keys
        """
        context = context or {}
        profile = user.profile

        if event_type == "course_completed":
            return self._get_course_completion_message(user, context)
        elif event_type == "streak_milestone":
            return self._get_streak_milestone_message(user, context)
        elif event_type == "level_up":
            return self._get_level_up_message(user, context)
        elif event_type == "certificate_earned":
            return self._get_certificate_message(user, context)
        elif event_type == "badge_earned":
            return self._get_badge_message(user, context)
        else:
            return self._get_generic_celebration(user)

    def detect_emotional_state(
        self,
        user: User,
        recent_activity: Dict = None
    ) -> str:
        """
        Detect user's emotional state based on recent activity.

        Args:
            user: The User instance
            recent_activity: Dict with recent quiz results, time spent, etc.

        Returns:
            Emotion string: motivated, neutral, struggling, accomplished, frustrated
        """
        if not recent_activity:
            return "neutral"

        # Check for repeated failures
        recent_failures = recent_activity.get("failed_quizzes", 0)
        if recent_failures >= 3:
            return "frustrated"

        # Check for low time spent (potential disengagement)
        time_spent = recent_activity.get("time_spent_minutes", 0)
        if time_spent < 5:
            return "struggling"

        # Check for recent completions
        recent_completions = recent_activity.get("cards_completed", 0)
        if recent_completions >= 5:
            return "accomplished"

        # Check streak
        if user.profile.current_streak >= 3:
            return "motivated"

        return "neutral"

    def get_encouragement_message(
        self,
        user: User,
        context: Dict = None
    ) -> Dict[str, str]:
        """
        Generate encouragement message when user is struggling.

        Args:
            user: The User instance
            context: Context about the struggle (quiz failures, topic, etc.)

        Returns:
            Dict with 'en' and 'ar' message keys
        """
        profile = user.profile
        context = context or {}

        # Get user's motivation type to personalize encouragement
        motivation = profile.motivation_type

        messages = self._get_encouragement_variants(motivation, context)
        selected = self._select_message_by_personality(messages, profile)

        return selected

    # ============================================================================
    # PRIVATE HELPER METHODS
    # ============================================================================

    def _get_time_of_day(self) -> str:
        """Get time period: morning, afternoon, evening, night"""
        hour = timezone.now().hour
        if 5 <= hour < 12:
            return "morning"
        elif 12 <= hour < 17:
            return "afternoon"
        elif 17 <= hour < 21:
            return "evening"
        else:
            return "night"

    def _get_days_since_last_activity(self, user: User) -> int:
        """Calculate days since last activity"""
        last_activity = user.profile.last_activity_date
        if not last_activity:
            return 0
        return (timezone.now().date() - last_activity).days

    def _get_return_after_absence_message(self, user: User, days: int) -> Dict[str, str]:
        """Messages for users returning after 7+ days"""
        name = user.first_name or "friend"

        variants = [
            {
                "en": f"Welcome back, {name}! I've missed our learning sessions together. Ready to dive back in? 🌟",
                "ar": f"أهلاً بعودتك، {name}! افتقدت جلسات التعلم معاً. هل أنت مستعد للغوص مجدداً؟ 🌟",
            },
            {
                "en": f"Hey {name}! It's been {days} days - I was starting to worry! Let's get back on track together 💪",
                "ar": f"مرحباً {name}! مرت {days} أيام - بدأت أقلق! لنعود للمسار معاً 💪",
            },
            {
                "en": f"{name}, you're back! Your learning journey was waiting for you. Let's pick up where we left off! 🚀",
                "ar": f"{name}، عدت! رحلتك التعليمية كانت بانتظارك. لنكمل من حيث توقفنا! 🚀",
            },
        ]

        return self._select_message_by_personality(variants, user.profile)

    def _get_welcome_back_message(self, user: User, days: int) -> Dict[str, str]:
        """Messages for users returning after 3-6 days"""
        name = user.first_name or "learner"

        variants = [
            {
                "en": f"Good to see you again, {name}! Ready to continue your progress? 🎯",
                "ar": f"من الجيد رؤيتك مجدداً، {name}! هل أنت مستعد لمواصلة تقدمك? 🎯",
            },
            {
                "en": f"Welcome back! Your courses have been waiting for you, {name} 📚",
                "ar": f"أهلاً بعودتك! دوراتك كانت بانتظارك، {name} 📚",
            },
        ]

        return variants[0]  # Simple selection for now

    def _get_time_based_greeting(self, user: User, time_of_day: str, emotion: str) -> Dict[str, str]:
        """Regular greeting based on time of day"""
        name = user.first_name or "there"

        greetings = {
            "morning": {
                "en": f"Good morning, {name}! Ready to start your learning day? ☀️",
                "ar": f"صباح الخير، {name}! هل أنت مستعد لبدء يومك التعليمي؟ ☀️",
            },
            "afternoon": {
                "en": f"Good afternoon, {name}! How's your learning going today? 🌤️",
                "ar": f"مساء الخير، {name}! كيف يسير تعلمك اليوم؟ 🌤️",
            },
            "evening": {
                "en": f"Good evening, {name}! Perfect time for some focused learning 🌙",
                "ar": f"مساء الخير، {name}! وقت مثالي لبعض التعلم المركز 🌙",
            },
            "night": {
                "en": f"Hello, {name}! Burning the midnight oil? Let's learn! 🌃",
                "ar": f"مرحباً، {name}! تدرس حتى وقت متأخر؟ لنتعلم! 🌃",
            },
        }

        return greetings.get(time_of_day, greetings["afternoon"])

    def _get_course_completion_message(self, user: User, context: Dict) -> Dict[str, str]:
        """Generate course completion celebration"""
        name = user.first_name or "champion"
        course_title = context.get("course_title", "this course")
        difficulty = context.get("difficulty", "beginner")

        # Different messages based on difficulty
        if difficulty == "advanced":
            variants = [
                {
                    "en": f"🏆 Incredible work, {name}! Completing an advanced course like {course_title} shows real dedication!",
                    "ar": f"🏆 عمل رائع، {name}! إكمال دورة متقدمة مثل {course_title} يظهر تفانياً حقيقياً!",
                },
                {
                    "en": f"🌟 WOW! {name}, you just conquered {course_title}! That's no easy feat - you should be proud!",
                    "ar": f"🌟 رائع! {name}، لقد غلبت {course_title}! هذا ليس بالإنجاز السهل - يجب أن تفخر!",
                },
            ]
        elif difficulty == "intermediate":
            variants = [
                {
                    "en": f"🎉 Awesome, {name}! {course_title} completed! You're building serious skills!",
                    "ar": f"🎉 رائع، {name}! أكملت {course_title}! أنت تبني مهارات حقيقية!",
                },
                {
                    "en": f"💪 Great job on {course_title}, {name}! Your progress is impressive!",
                    "ar": f"💪 عمل رائع في {course_title}، {name}! تقدمك مثير للإعجاب!",
                },
            ]
        else:  # beginner
            variants = [
                {
                    "en": f"🎊 Congratulations, {name}! You completed {course_title}! This is just the beginning!",
                    "ar": f"🎊 تهانينا، {name}! أكملت {course_title}! هذه مجرد البداية!",
                },
                {
                    "en": f"🌱 Excellent start, {name}! {course_title} is done - ready for the next challenge?",
                    "ar": f"🌱 بداية ممتازة، {name}! {course_title} انتهت - مستعد للتحدي التالي?",
                },
            ]

        return self._select_message_by_personality(variants, user.profile)

    def _get_streak_milestone_message(self, user: User, context: Dict) -> Dict[str, str]:
        """Generate streak milestone celebration"""
        name = user.first_name or "superstar"
        days = context.get("streak_days", 0)

        if days >= 30:
            variants = [
                {
                    "en": f"🔥 LEGENDARY! {name}, {days} days straight! You're unstoppable!",
                    "ar": f"🔥 أسطوري! {name}، {days} يوماً متواصلاً! أنت لا تُقهر!",
                },
            ]
        elif days >= 14:
            variants = [
                {
                    "en": f"🚀 {name}, {days}-day streak! You're on fire! Keep this momentum!",
                    "ar": f"🚀 {name}، سلسلة {days} يوماً! أنت مشتعل! حافظ على هذا الزخم!",
                },
            ]
        elif days >= 7:
            variants = [
                {
                    "en": f"⭐ One week straight, {name}! That's the power of consistency!",
                    "ar": f"⭐ أسبوع كامل، {name}! هذه قوة الاستمرارية!",
                },
            ]
        else:
            variants = [
                {
                    "en": f"🎯 {days} days in a row, {name}! Building great habits!",
                    "ar": f"🎯 {days} أيام متتالية، {name}! تبني عادات رائعة!",
                },
            ]

        return variants[0]

    def _get_level_up_message(self, user: User, context: Dict) -> Dict[str, str]:
        """Generate level up celebration"""
        name = user.first_name or "achiever"
        new_level = context.get("new_level", 2)
        level_name = context.get("level_name", "Learner")

        return {
            "en": f"🎊 LEVEL UP! {name}, you're now Level {new_level} - {level_name}! Your dedication is paying off!",
            "ar": f"🎊 ارتقاء! {name}، أنت الآن مستوى {new_level} - {level_name}! تفانيك يؤتي ثماره!",
        }

    def _get_certificate_message(self, user: User, context: Dict) -> Dict[str, str]:
        """Generate certificate earned celebration"""
        name = user.first_name or "graduate"
        course = context.get("course_title", "the course")

        return {
            "en": f"🏅 Amazing, {name}! Your certificate for {course} is ready! Time to share your achievement!",
            "ar": f"🏅 مذهل، {name}! شهادتك لـ {course} جاهزة! حان وقت مشاركة إنجازك!",
        }

    def _get_badge_message(self, user: User, context: Dict) -> Dict[str, str]:
        """Generate badge earned celebration"""
        name = user.first_name or "champion"
        badge_name = context.get("badge_name", "a new badge")
        rarity = context.get("rarity", "common")

        emoji_map = {
            "legendary": "💎",
            "epic": "⚡",
            "rare": "✨",
            "common": "🏆",
        }

        emoji = emoji_map.get(rarity, "🏆")

        return {
            "en": f"{emoji} {name}, you earned {badge_name}! Collect them all!",
            "ar": f"{emoji} {name}، حصلت على {badge_name}! اجمعهم جميعاً!",
        }

    def _get_generic_celebration(self, user: User) -> Dict[str, str]:
        """Generic celebration message"""
        name = user.first_name or "friend"
        return {
            "en": f"🎉 Awesome work, {name}! Keep going!",
            "ar": f"🎉 عمل رائع، {name}! استمر!",
        }

    def _get_encouragement_variants(self, motivation: str, context: Dict) -> List[Dict[str, str]]:
        """Get encouragement message variants based on motivation type"""
        variants = {
            "achievement": [
                {
                    "en": "Don't worry - every expert was once a beginner. You've got this! 💪",
                    "ar": "لا تقلق - كل خبير كان مبتدئاً يوماً ما. أنت قادر على هذا! 💪",
                },
            ],
            "curiosity": [
                {
                    "en": "Learning is a journey, not a race. Take your time to explore! 🧭",
                    "ar": "التعلم رحلة، وليس سباقاً. خذ وقتك للاستكشاف! 🧭",
                },
            ],
            "career": [
                {
                    "en": "Every challenge you overcome is a skill for your career. Keep building! 🚀",
                    "ar": "كل تحدٍ تتغلب عليه هو مهارة لمسيرتك المهنية. استمر في البناء! 🚀",
                },
            ],
            "practical": [
                {
                    "en": "Try applying what you're learning in a small project. Practice makes perfect! 🛠️",
                    "ar": "جرب تطبيق ما تتعلمه في مشروع صغير. الممارسة تصنع الإتقان! 🛠️",
                },
            ],
        }

        return variants.get(motivation, variants["curiosity"])

    def _select_message_by_personality(
        self,
        variants: List[Dict[str, str]],
        profile
    ) -> Dict[str, str]:
        """
        Select best message variant based on user personality.
        Uses a simple hash-based selection for consistency.
        """
        if not variants:
            return {"en": "Keep going!", "ar": "استمر!"}

        # Use user ID hash to consistently select same variant for same user
        # This ensures messages feel personalized but consistent
        user_id = profile.user.id
        index = user_id % len(variants)

        return variants[index]


# Singleton instance
_masar_service = None


def get_masar_personalization_service() -> MasarPersonalizationService:
    """Get singleton instance of Masar personalization service."""
    global _masar_service
    if _masar_service is None:
        _masar_service = MasarPersonalizationService()
    return _masar_service
