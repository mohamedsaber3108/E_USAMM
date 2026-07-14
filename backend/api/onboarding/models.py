"""
Onboarding & AI Course Recommendation Models
"""

from django.db import models
from django.contrib.postgres.fields import ArrayField
from api.core.models import TimeStampedModel
from api.users.models import User
from api.courses.models import Course


class OnboardingQuiz(TimeStampedModel):
    """Stores user's onboarding quiz responses."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="onboarding_quiz")

    # Raw quiz answers stored as JSON
    responses = models.JSONField(
        default=dict,
        help_text="Full quiz responses {question_id: answer}",
    )

    # Derived profile from quiz analysis
    skill_level = models.CharField(
        max_length=20,
        choices=[("beginner", "Beginner"), ("intermediate", "Intermediate"), ("advanced", "Advanced")],
        blank=True,
    )
    experience_type = models.CharField(
        max_length=30,
        choices=[
            ("none", "No Experience"),
            ("self_taught", "Self-Taught"),
            ("academic", "Academic"),
            ("professional", "Professional"),
        ],
        blank=True,
    )
    primary_goal = models.CharField(
        max_length=50,
        choices=[
            ("career_change", "Career Change"),
            ("skill_upgrade", "Skill Upgrade"),
            ("hobby", "Personal Interest"),
            ("certification", "Certification"),
            ("freelancing", "Start Freelancing"),
            ("startup", "Build a Startup"),
        ],
        blank=True,
    )
    hours_per_week = models.PositiveIntegerField(default=5, help_text="Available hours per week")
    learning_pace = models.CharField(
        max_length=20,
        choices=[("self_paced", "Self-Paced"), ("structured", "Structured"), ("intensive", "Intensive")],
        blank=True,
    )
    preferred_style = models.CharField(
        max_length=20,
        choices=[("hands_on", "Hands-on Practice"), ("reading", "Reading"), ("video", "Video"), ("mixed", "Mixed")],
        blank=True,
    )
    selected_domain = models.CharField(max_length=50, blank=True, help_text="User's chosen domain/field")
    specific_interests = models.JSONField(default=list, help_text="Specific topics of interest")

    # Status
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Onboarding Quiz"
        verbose_name_plural = "Onboarding Quizzes"

    def __str__(self):
        return f"{self.user.email} - {self.skill_level or 'incomplete'}"


class LearningPath(TimeStampedModel):
    """AI-generated personalized learning path."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="learning_paths")
    quiz = models.ForeignKey(OnboardingQuiz, on_delete=models.SET_NULL, null=True, blank=True)

    # Path metadata
    title = models.CharField(max_length=200, help_text="e.g., 'Full-Stack Web Developer Path'")
    title_ar = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    description_ar = models.TextField(blank=True)
    goal_summary = models.TextField(help_text="AI-generated goal statement")
    goal_summary_ar = models.TextField(blank=True)

    # Path structure: [{phase, title, courses: [{course_id, order, reason, reason_ar}]}]
    path_data = models.JSONField(
        default=list,
        help_text="Structured path: phases with ordered courses and justifications",
    )

    # Estimates
    estimated_weeks = models.PositiveIntegerField(default=0)
    total_courses = models.PositiveIntegerField(default=0)
    total_hours = models.PositiveIntegerField(default=0)

    # Status
    is_active = models.BooleanField(default=True, help_text="Currently active path for this user")
    is_accepted = models.BooleanField(default=False, help_text="User accepted this path")
    progress_percentage = models.FloatField(default=0)

    # Path type
    path_type = models.CharField(
        max_length=20,
        choices=[
            ("recommended", "AI Recommended"),
            ("fast_track", "Fast Track"),
            ("comprehensive", "Comprehensive"),
        ],
        default="recommended",
    )

    class Meta:
        ordering = ["-is_active", "-created_at"]
        indexes = [
            models.Index(fields=["user", "is_active"]),
        ]

    def __str__(self):
        return f"{self.user.email} - {self.title}"

    def update_progress(self):
        """Recalculate progress based on enrolled/completed courses."""
        from api.courses.models import CourseEnrollment

        if not self.path_data:
            return

        course_ids = []
        for phase in self.path_data:
            for item in phase.get("courses", []):
                course_ids.append(item["course_id"])

        if not course_ids:
            return

        completed = CourseEnrollment.objects.filter(
            user=self.user, course_id__in=course_ids, status="completed"
        ).count()

        self.progress_percentage = (completed / len(course_ids)) * 100
        self.save(update_fields=["progress_percentage"])


class CourseRelationship(models.Model):
    """Defines relationships between courses (prerequisites, alternatives, complementary)."""

    RELATIONSHIP_TYPES = [
        ("prerequisite", "Prerequisite"),
        ("alternative", "Alternative"),
        ("complementary", "Complementary"),
        ("next_step", "Next Step"),
    ]

    source_course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name="outgoing_relationships"
    )
    target_course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name="incoming_relationships"
    )
    relationship_type = models.CharField(max_length=20, choices=RELATIONSHIP_TYPES)
    strength = models.FloatField(default=1.0, help_text="0-1 strength of relationship")

    class Meta:
        unique_together = ["source_course", "target_course", "relationship_type"]

    def __str__(self):
        return f"{self.source_course.title} --[{self.relationship_type}]--> {self.target_course.title}"
