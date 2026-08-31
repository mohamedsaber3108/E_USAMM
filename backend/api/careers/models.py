from django.db import models
from django.conf import settings


class CareerGoal(models.Model):
    """Career goals users can select (e.g., 'Become a Full-Stack Developer')"""

    title = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True)
    slug = models.SlugField(unique=True)
    description = models.TextField()
    description_ar = models.TextField(blank=True)
    icon = models.CharField(max_length=50, blank=True)
    color_hex = models.CharField(max_length=7, default="#3B82F6")

    # Metadata
    avg_timeline_months = models.PositiveSmallIntegerField(default=12)
    difficulty_level = models.CharField(
        max_length=20,
        choices=[
            ("beginner", "Beginner"),
            ("intermediate", "Intermediate"),
            ("advanced", "Advanced"),
        ],
        default="intermediate",
    )

    # Stats
    user_count = models.PositiveIntegerField(
        default=0, help_text="Number of users pursuing this goal"
    )

    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["title"]
        verbose_name = "Career Goal"
        verbose_name_plural = "Career Goals"

    def __str__(self):
        return self.title


class Roadmap(models.Model):
    """Complete learning roadmap for a career goal"""

    career_goal = models.OneToOneField(
        CareerGoal, on_delete=models.CASCADE, related_name="roadmap"
    )

    title = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True)
    description = models.TextField()
    description_ar = models.TextField(blank=True)

    total_estimated_hours = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Roadmap"
        verbose_name_plural = "Roadmaps"

    def __str__(self):
        return f"Roadmap: {self.career_goal.title}"


class RoadmapStage(models.Model):
    """Stage within a roadmap (e.g., 'Foundations', 'Intermediate', 'Advanced')"""

    roadmap = models.ForeignKey(
        Roadmap, on_delete=models.CASCADE, related_name="stages"
    )

    title = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    description_ar = models.TextField(blank=True)

    position = models.PositiveSmallIntegerField()
    estimated_weeks = models.PositiveSmallIntegerField(default=4)

    class Meta:
        ordering = ["roadmap", "position"]
        unique_together = ["roadmap", "position"]
        verbose_name = "Roadmap Stage"
        verbose_name_plural = "Roadmap Stages"

    def __str__(self):
        return f"{self.roadmap.career_goal.title} - Stage {self.position}: {self.title}"


class RoadmapMilestone(models.Model):
    """Specific milestone within a roadmap stage"""

    stage = models.ForeignKey(
        RoadmapStage, on_delete=models.CASCADE, related_name="milestones"
    )

    title = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    description_ar = models.TextField(blank=True)

    position = models.PositiveSmallIntegerField()

    # Linked resources
    course = models.ForeignKey(
        "courses.Course",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="roadmap_milestones",
    )

    # Phase 1: Dynamic Simulation Integration
    simulation = models.ForeignKey(
        "simulations.SimulationTemplate",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="roadmap_milestones",
        help_text="Required simulation for this milestone"
    )

    milestone_type = models.CharField(
        max_length=20,
        default='course',
        choices=[
            ('course', 'Complete Course'),
            ('simulation', 'Complete Simulation'),
            ('both', 'Course + Simulation'),
        ],
        help_text="What's required to complete this milestone"
    )

    xp_reward = models.PositiveIntegerField(default=100)

    class Meta:
        ordering = ["stage", "position"]
        verbose_name = "Roadmap Milestone"
        verbose_name_plural = "Roadmap Milestones"

    def __str__(self):
        return f"{self.stage.title} - {self.title}"


class UserCareerGoal(models.Model):
    """User's selected career goal with progress tracking"""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="career_goals"
    )
    career_goal = models.ForeignKey(
        CareerGoal, on_delete=models.CASCADE, related_name="user_selections"
    )

    # Progress tracking
    current_stage = models.ForeignKey(
        RoadmapStage,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="current_users",
    )
    completed_milestones = models.ManyToManyField(
        RoadmapMilestone, blank=True, related_name="completed_by_users"
    )

    # Timestamps
    started_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "User Career Goal"
        verbose_name_plural = "User Career Goals"
        unique_together = ["user", "career_goal"]

    def __str__(self):
        return f"{self.user.email} → {self.career_goal.title}"

    @property
    def progress_percentage(self):
        """Calculate completion percentage"""
        roadmap = self.career_goal.roadmap
        total_milestones = RoadmapMilestone.objects.filter(
            stage__roadmap=roadmap
        ).count()
        if total_milestones == 0:
            return 0
        completed = self.completed_milestones.count()
        return int((completed / total_milestones) * 100)


class UserSkillProfile(models.Model):
    """Skills a user has acquired through completed courses, used for career matching."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="skill_profile",
    )
    skills = models.JSONField(
        default=list, help_text="List of skill strings from completed courses"
    )
    verified_skills = models.JSONField(
        default=list,
        help_text="List of {course, certificate_id, verified_at} dicts",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "User Skill Profile"
        verbose_name_plural = "User Skill Profiles"

    def __str__(self):
        return f"{self.user.email} — {len(self.skills)} skills"


class JobPosting(models.Model):
    """Job postings for career matching and skill gap analysis."""

    title = models.CharField(max_length=200)
    company = models.CharField(max_length=200)
    required_skills = models.JSONField(
        default=list, help_text="List of required skill strings"
    )
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Job Posting"
        verbose_name_plural = "Job Postings"

    def __str__(self):
        return f"{self.title} at {self.company}"
