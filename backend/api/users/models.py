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
    # EDU-SEC-10: tokens from a sign-in before this time are refused ("sign out everywhere").
    sessions_valid_after = models.DateTimeField(
        _("Sessions valid after"), null=True, blank=True,
        help_text=_("Set by 'sign out everywhere' or an admin session revoke."),
    )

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

    # Learning style choices
    LEARNING_STYLE_CHOICES = [
        ("visual", "Visual"),
        ("auditory", "Auditory"),
        ("reading", "Reading/Writing"),
        ("kinesthetic", "Kinesthetic/Hands-on"),
        ("mixed", "Mixed"),
    ]

    # Motivation type choices
    MOTIVATION_CHOICES = [
        ("achievement", "Achievement-driven"),
        ("curiosity", "Curiosity-driven"),
        ("career", "Career-focused"),
        ("social", "Social learner"),
        ("practical", "Practical/Project-based"),
    ]

    # Difficulty preference choices
    DIFFICULTY_CHOICES = [
        ("easy", "Prefer easier content"),
        ("moderate", "Balanced difficulty"),
        ("challenging", "Prefer challenging content"),
    ]

    # Emotional state choices
    EMOTION_CHOICES = [
        ("motivated", "Motivated"),
        ("neutral", "Neutral"),
        ("struggling", "Struggling"),
        ("accomplished", "Accomplished"),
        ("frustrated", "Frustrated"),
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
    # True once the user (or an owner command) chose a language. Until then `language`
    # is only the default "en" and must not override the browser's choice.
    language_set = models.BooleanField(default=False, db_default=False)
    timezone = models.CharField(max_length=50, default="UTC")

    # Notifications
    email_notifications = models.BooleanField(default=True)
    push_notifications = models.BooleanField(default=False)
    weekly_digest = models.BooleanField(default=True)

    # Privacy: hide this learner from other learners' leaderboards
    leaderboard_opt_out = models.BooleanField(default=False)

    # 18+ only (owner ruling 2026-12-06): when the user confirmed they are 18+.
    # Null for accounts created before the gate. No birth date is stored.
    age_confirmed_at = models.DateTimeField(null=True, blank=True)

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

    # Masar Personalization
    learning_style = models.CharField(
        max_length=20,
        choices=LEARNING_STYLE_CHOICES,
        default="mixed",
        help_text="User's preferred learning style",
    )
    motivation_type = models.CharField(
        max_length=20,
        choices=MOTIVATION_CHOICES,
        default="curiosity",
        help_text="Primary motivation for learning",
    )
    preferred_difficulty = models.CharField(
        max_length=20,
        choices=DIFFICULTY_CHOICES,
        default="moderate",
        help_text="Preferred content difficulty level",
    )
    current_emotion = models.CharField(
        max_length=20,
        choices=EMOTION_CHOICES,
        default="neutral",
        help_text="Current emotional state (updated dynamically)",
    )
    struggle_topics = models.JSONField(
        default=list,
        blank=True,
        help_text="Topics the user is struggling with",
    )
    last_login_reminder = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Last time we reminded user about inactivity",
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


class StaffMFAState(models.Model):
    """When a staff user last passed a second factor (used for step-up)."""

    user = models.OneToOneField(
        "users.User", on_delete=models.CASCADE, related_name="mfa_state")
    last_verified_at = models.DateTimeField(null=True, blank=True)
    # Brute-force lock (stored in the database, not only in cache).
    failed_count = models.PositiveSmallIntegerField(default=0)
    failed_window_start = models.DateTimeField(null=True, blank=True)
    locked_until = models.DateTimeField(null=True, blank=True)
    # P18-S2-T04: TOTP key sealed with services.secret_box. Empty until T05 writes it.
    encrypted_totp_key = models.TextField(blank=True, default="")
    # Key of a device that is not confirmed yet (first enrolment or a replacement).
    encrypted_pending_key = models.TextField(blank=True, default="")
    # last_verified_at is no longer read: step-up is per session (StaffStepUp).


class StaffStepUp(models.Model):
    """When one sign-in session of a staff user last passed a second factor."""

    user = models.ForeignKey(
        "users.User", on_delete=models.CASCADE, related_name="mfa_step_ups")
    session_key = models.CharField(max_length=64, blank=True, default="")
    verified_at = models.DateTimeField()

    class Meta:
        constraints = [models.UniqueConstraint(
            fields=["user", "session_key"], name="uniq_staff_stepup_user_session")]


class StaffSession(models.Model):
    """P06-S2-T13: one staff sign-in session, for the admin session list.

    Written by the JWT authentication class while ADMIN_SESSION_LIST is on. No token or
    secret is stored: session_key is the token's random `sid` claim (see core/tokens.py).
    Setting revoked_at ends the session at once (core/authentication.py checks it).
    """

    user = models.ForeignKey(
        "users.User", on_delete=models.CASCADE, related_name="staff_sessions")
    session_key = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField()
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=300, blank=True, default="")
    revoked_at = models.DateTimeField(null=True, blank=True)
    revoked_by = models.ForeignKey(
        "users.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        constraints = [models.UniqueConstraint(
            fields=["user", "session_key"], name="uniq_staff_session_user_key")]
        indexes = [models.Index(fields=["-last_seen_at"], name="staffsession_last_seen")]


class StaffRecoveryCode(models.Model):
    """One-time recovery code. Only an HMAC of the code is stored."""

    user = models.ForeignKey(
        "users.User", on_delete=models.CASCADE, related_name="mfa_recovery_codes")
    code_hash = models.CharField(max_length=64, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    used_at = models.DateTimeField(null=True, blank=True)


class UserTag(models.Model):
    """P24-A2: a label staff put on learners. Own table so segments can query it later."""

    name = models.CharField(max_length=40)
    # Lower-cased name: the case-insensitive uniqueness key.
    name_key = models.CharField(max_length=40, unique=True, editable=False)
    color = models.CharField(max_length=7, blank=True, default="")
    created_by = models.ForeignKey(
        "users.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name_key"]

    def save(self, *args, **kwargs):
        self.name = (self.name or "").strip()
        self.name_key = self.name.lower()
        super().save(*args, **kwargs)


class UserTagLink(models.Model):
    user = models.ForeignKey("users.User", on_delete=models.CASCADE, related_name="tag_links")
    tag = models.ForeignKey(UserTag, on_delete=models.CASCADE, related_name="links")
    added_by = models.ForeignKey(
        "users.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "tag"], name="uniq_user_tag_link")]


class BulkRun(models.Model):
    """One executed bulk action. Counts and ids only (no names, emails or phones).

    Used for the 24 hour approval rule (splitting a big list into small ones does not skip
    approval) and for the invite caps shared with the people import.
    """

    actor = models.ForeignKey(
        "users.User", null=True, on_delete=models.SET_NULL, related_name="+")
    action = models.CharField(max_length=20)
    requested = models.PositiveIntegerField(default=0)
    affected = models.PositiveIntegerField(default=0)
    approval_id = models.PositiveIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
