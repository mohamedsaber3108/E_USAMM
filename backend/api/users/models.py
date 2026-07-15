from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _
from .managers import UserManager
from .mixins import UserOperationsMixin


class User(AbstractUser, UserOperationsMixin):
    """
    Custom user model that uses email as the username field.
    """

    username = None
    email = models.EmailField(
        _("Email Address"),
        unique=True,
        error_messages={
            "unique": _("A user with this email already exists."),
        },
    )
    first_name = models.CharField(_("First Name"), max_length=30)
    last_name = models.CharField(_("Last Name"), max_length=30)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()


class UserAddress(models.Model):
    """
    Model representing a user's address.
    """

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="addresses",
        verbose_name=_("User"),
        null=True,
        blank=True,
    )
    address_line_1 = models.CharField(_("Address Line 1"), max_length=255)
    address_line_2 = models.CharField(_("Address Line 2"), max_length=255, blank=True)
    city = models.CharField(_("City"), max_length=100)
    state = models.CharField(_("State"), max_length=100)
    country = models.CharField(_("Country"), max_length=100, default="Egypt")

    class Meta:
        verbose_name = _("User Address")
        verbose_name_plural = _("User Addresses")

    def __str__(self):
        return f"{self.user.email} - {self.city}, {self.country}"


class UserProfile(models.Model):
    """Extended user profile with gamification and preferences"""

    # Language choices
    LANGUAGE_CHOICES = [
        ("en", "English"),
        ("ar", "Arabic"),
    ]

    # Learning pace choices
    PACE_CHOICES = [
        ("relaxed", "Relaxed (2-3 hours/week)"),
        ("moderate", "Moderate (5-7 hours/week)"),
        ("intensive", "Intensive (10+ hours/week)"),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")

    # Gamification
    total_xp = models.PositiveIntegerField(default=0)
    current_level = models.PositiveSmallIntegerField(default=1)
    current_streak = models.PositiveSmallIntegerField(default=0)
    longest_streak = models.PositiveSmallIntegerField(default=0)
    last_activity_date = models.DateField(null=True, blank=True)

    # Preferences
    language = models.CharField(max_length=2, choices=LANGUAGE_CHOICES, default="en")
    learning_pace = models.CharField(
        max_length=20, choices=PACE_CHOICES, default="moderate"
    )
    timezone = models.CharField(max_length=50, default="UTC")

    # Notifications
    email_notifications = models.BooleanField(default=True)
    push_notifications = models.BooleanField(default=False)
    weekly_digest = models.BooleanField(default=True)

    # Bio
    bio = models.TextField(blank=True)
    bio_ar = models.TextField(blank=True)
    avatar_url = models.URLField(blank=True)
    linkedin_url = models.URLField(blank=True)
    github_url = models.URLField(blank=True)
    portfolio_url = models.URLField(blank=True)

    # Onboarding
    is_first_login = models.BooleanField(default=True)
    onboarding_completed = models.BooleanField(default=False)
    onboarding_path_choice = models.CharField(
        max_length=20,
        choices=[
            ("self_directed", "Self-Directed"),
            ("masar_guided", "Masar-Guided"),
        ],
        blank=True,
    )

    # Assessment
    assessment_completed = models.BooleanField(default=False)
    assessment_date = models.DateTimeField(null=True, blank=True)
    skill_level = models.CharField(
        max_length=20,
        choices=[
            ("beginner", "Beginner"),
            ("intermediate", "Intermediate"),
            ("advanced", "Advanced"),
        ],
        blank=True,
    )

    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "User Profile"
        verbose_name_plural = "User Profiles"

    def __str__(self):
        return f"Profile: {self.user.email}"

    @property
    def level_name(self):
        """Get level name based on total XP"""
        levels = [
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
        for level, name, xp in reversed(levels):
            if self.total_xp >= xp:
                return name
        return "Explorer"
