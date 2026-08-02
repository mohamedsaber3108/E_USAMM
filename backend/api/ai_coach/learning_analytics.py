"""
Masar Learning Analytics - Track user patterns for smart nudges
"""

from django.db import models
from django.conf import settings
from django.utils import timezone
from datetime import timedelta, datetime
from collections import defaultdict


class UserLearningPattern(models.Model):
    """
    Track when and how users study to provide smart time-based recommendations
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='learning_pattern'
    )

    # Best study times (hour of day: 0-23)
    best_study_hour = models.PositiveSmallIntegerField(null=True, blank=True)
    best_study_day = models.PositiveSmallIntegerField(null=True, blank=True)  # 0=Monday, 6=Sunday

    # Study habits
    average_session_minutes = models.PositiveIntegerField(default=0)
    total_study_minutes = models.PositiveIntegerField(default=0)
    study_sessions_count = models.PositiveIntegerField(default=0)

    # Learning style (detected from behavior)
    LEARNING_STYLES = [
        ('visual', 'Visual Learner'),
        ('kinesthetic', 'Hands-on Learner'),
        ('auditory', 'Auditory Learner'),
        ('reading', 'Reading/Writing Learner'),
        ('unknown', 'Unknown'),
    ]
    learning_style = models.CharField(max_length=20, choices=LEARNING_STYLES, default='unknown')

    # Engagement metrics
    completion_rate = models.FloatField(default=0.0)  # % of started courses completed
    average_quiz_score = models.FloatField(default=0.0)  # Average quiz performance

    # Time distribution (JSON: {hour: count})
    study_time_distribution = models.JSONField(default=dict)

    # Weak areas (JSON: {skill: failure_count})
    weak_skills = models.JSONField(default=dict)

    # Last activity tracking
    last_study_date = models.DateTimeField(null=True, blank=True)
    last_course_id = models.IntegerField(null=True, blank=True)
    consecutive_study_days = models.PositiveIntegerField(default=0)

    # Risk flags
    at_risk_of_dropout = models.BooleanField(default=False)
    burnout_risk = models.BooleanField(default=False)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "User Learning Pattern"
        verbose_name_plural = "User Learning Patterns"

    def __str__(self):
        return f"{self.user.email} - Pattern Analysis"

    def get_best_study_time_message(self, language='en'):
        """Get personalized best study time message"""
        if not self.best_study_hour:
            return None

        hour = self.best_study_hour
        if hour < 12:
            time_name = 'morning' if language == 'en' else 'الصباح'
        elif hour < 17:
            time_name = 'afternoon' if language == 'en' else 'بعد الظهر'
        else:
            time_name = 'evening' if language == 'en' else 'المساء'

        if language == 'en':
            return f"You learn best in the {time_name} - {self.completion_rate:.0f}% of your progress happens around {hour}:00!"
        else:
            return f"أنت تتعلم بشكل أفضل في {time_name} - {self.completion_rate:.0f}% من تقدمك يحدث حوالي الساعة {hour}:00!"

    def calculate_streak_risk(self):
        """Check if user's streak is at risk"""
        if not self.last_study_date:
            return False

        hours_since_study = (timezone.now() - self.last_study_date).total_seconds() / 3600

        # Warn if haven't studied in 20+ hours
        return hours_since_study >= 20


class StudySession(models.Model):
    """
    Track individual study sessions for pattern analysis
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='study_sessions'
    )

    course = models.ForeignKey(
        'courses.Course',
        on_delete=models.CASCADE,
        related_name='study_sessions',
        null=True,
        blank=True
    )

    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    duration_minutes = models.PositiveIntegerField(default=0)

    # Activity during session
    cards_completed = models.PositiveIntegerField(default=0)
    quizzes_attempted = models.PositiveIntegerField(default=0)
    quizzes_passed = models.PositiveIntegerField(default=0)

    # Session quality
    focus_score = models.FloatField(default=0.0)  # 0-100, based on time between actions

    class Meta:
        ordering = ['-started_at']
        verbose_name = "Study Session"
        verbose_name_plural = "Study Sessions"

    def __str__(self):
        return f"{self.user.email} - {self.started_at.strftime('%Y-%m-%d %H:%M')}"

    def end_session(self):
        """Mark session as ended and calculate duration"""
        self.ended_at = timezone.now()
        self.duration_minutes = int((self.ended_at - self.started_at).total_seconds() / 60)
        self.save()

        # Update user pattern
        self._update_user_pattern()

    def _update_user_pattern(self):
        """Update user's learning pattern based on this session"""
        pattern, created = UserLearningPattern.objects.get_or_create(user=self.user)

        # Update totals
        pattern.total_study_minutes += self.duration_minutes
        pattern.study_sessions_count += 1
        pattern.average_session_minutes = pattern.total_study_minutes // pattern.study_sessions_count

        # Update time distribution
        hour = self.started_at.hour
        if not pattern.study_time_distribution:
            pattern.study_time_distribution = {}

        pattern.study_time_distribution[str(hour)] = pattern.study_time_distribution.get(str(hour), 0) + 1

        # Find best study hour
        if pattern.study_time_distribution:
            best_hour = max(pattern.study_time_distribution.items(), key=lambda x: x[1])
            pattern.best_study_hour = int(best_hour[0])

        # Update last study date
        pattern.last_study_date = timezone.now()
        if self.course:
            pattern.last_course_id = self.course.id

        # Calculate consecutive days
        pattern.consecutive_study_days = self._calculate_streak(self.user)

        # Detect burnout risk (studying 5+ hours today)
        today_start = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
        today_sessions = StudySession.objects.filter(
            user=self.user,
            started_at__gte=today_start
        )
        today_minutes = sum(s.duration_minutes for s in today_sessions)
        pattern.burnout_risk = today_minutes > 300  # 5 hours

        pattern.save()

    @staticmethod
    def _calculate_streak(user):
        """Calculate consecutive study days"""
        today = timezone.now().date()
        sessions = StudySession.objects.filter(user=user).order_by('-started_at')

        if not sessions.exists():
            return 0

        streak = 0
        current_date = today

        for session in sessions:
            session_date = session.started_at.date()

            if session_date == current_date:
                streak += 1
                current_date -= timedelta(days=1)
            elif session_date < current_date - timedelta(days=1):
                break

        return streak


class SmartNudge(models.Model):
    """
    AI-generated personalized nudges for users
    """

    NUDGE_TYPES = [
        ('study_reminder', 'Study Reminder'),
        ('streak_risk', 'Streak at Risk'),
        ('exam_prep', 'Exam Preparation'),
        ('course_suggestion', 'Course Suggestion'),
        ('break_reminder', 'Take a Break'),
        ('weak_area', 'Weak Area Focus'),
        ('achievement_close', 'Achievement Nearly Unlocked'),
        ('social_proof', 'Social Proof / FOMO'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='smart_nudges'
    )

    nudge_type = models.CharField(max_length=30, choices=NUDGE_TYPES)

    title = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200)

    message = models.TextField()
    message_ar = models.TextField()

    # Masar character settings
    expression = models.CharField(max_length=20, default='happy')
    pose = models.CharField(max_length=20, default='standing')

    # Action
    cta_label = models.CharField(max_length=100, blank=True)
    cta_label_ar = models.CharField(max_length=100, blank=True)
    cta_url = models.CharField(max_length=200, blank=True)

    # Priority (higher = more important)
    priority = models.PositiveSmallIntegerField(default=50)

    # Context
    related_course_id = models.IntegerField(null=True, blank=True)
    context_data = models.JSONField(default=dict)

    # Status
    is_dismissed = models.BooleanField(default=False)
    is_actioned = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-priority', '-created_at']
        verbose_name = "Smart Nudge"
        verbose_name_plural = "Smart Nudges"

    def __str__(self):
        return f"{self.user.email} - {self.get_nudge_type_display()}"

    def is_active(self):
        """Check if nudge is still active"""
        if self.is_dismissed:
            return False
        if self.expires_at and timezone.now() > self.expires_at:
            return False
        return True
