from django.conf import settings
from django.db import models
import secrets
import string


class TimeStampedModel(models.Model):
    """
    Abstract model that adds created_at and updated_at fields
    """

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class GmailAccount(TimeStampedModel):
    """
    Model for managing multiple Gmail OAuth2 accounts.
    Supports account rotation for sending emails.
    """

    name = models.CharField(
        max_length=100,
        help_text="Friendly name for this email account"
    )
    email = models.EmailField(
        unique=True,
        help_text="Gmail address for sending emails"
    )
    credentials_file = models.CharField(
        max_length=255,
        default="gmail_credentials.json",
        help_text="Path to OAuth2 credentials JSON file"
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this account is active for sending"
    )
    is_primary = models.BooleanField(
        default=False,
        help_text="Primary account used by default"
    )
    daily_send_limit = models.PositiveIntegerField(
        default=500,
        help_text="Maximum emails per day (Gmail limit)"
    )
    sent_today = models.PositiveIntegerField(
        default=0,
        help_text="Number of emails sent today"
    )
    last_sent_date = models.DateField(
        null=True,
        blank=True,
        help_text="Date of last email sent (for reset)"
    )
    last_used = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When this account was last used"
    )
    notes = models.TextField(
        blank=True,
        help_text="Admin notes for this account"
    )

    # P20-A2-T2: provider-agnostic mailbox. All additive. `email` is the from address.
    PROVIDER_CHOICES = [
        ("gmail_oauth", "Gmail OAuth"),
        ("gmail_service_account", "Gmail service account"),
        ("smtp", "SMTP"),
        ("ses", "Amazon SES"),
    ]
    provider = models.CharField(max_length=30, choices=PROVIDER_CHOICES, default="gmail_oauth")
    display_name = models.CharField(max_length=100, blank=True, default="")
    reply_to = models.EmailField(blank=True, default="")
    signature_en = models.TextField(blank=True, default="")
    signature_ar = models.TextField(blank=True, default="")
    capabilities = models.JSONField(default=dict, blank=True, help_text="e.g. send, read, ai_reply")
    hourly_send_limit = models.PositiveIntegerField(null=True, blank=True)
    # Health. Written by later PRs; never holds a secret.
    health = models.JSONField(default=dict, blank=True)
    last_error = models.CharField(max_length=300, blank=True, default="")
    paused_until = models.DateTimeField(null=True, blank=True)
    # Placeholders for P24-A3 (pool, roles, schedule). No logic reads them yet.
    pool = models.CharField(max_length=50, blank=True, default="")
    roles = models.JSONField(default=list, blank=True)
    scope = models.JSONField(default=dict, blank=True)
    schedule = models.JSONField(default=dict, blank=True)
    warmup = models.JSONField(default=dict, blank=True)
    # Secret: encrypted with services.secret_box. Write-only. Never in any API or log.
    secret_ciphertext = models.TextField(blank=True, default="")
    secret_fingerprint = models.CharField(max_length=40, blank=True, default="")

    class Meta:
        ordering = ["-is_primary", "-is_active", "name"]
        verbose_name = "Gmail Account"
        verbose_name_plural = "Gmail Accounts"

    def __str__(self):
        status = "✓" if self.is_active else "✗"
        primary = " (Primary)" if self.is_primary else ""
        return f"{status} {self.name} <{self.email}>{primary}"

    MAX_SECRET_LEN = 20000

    @property
    def has_secret(self) -> bool:
        return bool(self.secret_ciphertext)

    def set_secret(self, plain):
        """Encrypt `plain` into secret_ciphertext and set the fingerprint. Does not save.

        Raises ValidationError for an empty or oversized value, and
        secret_box.SecretBoxUnavailable when the master key is missing or bad.
        Encryption runs first, so a failure leaves the fields unchanged.
        """
        from django.core.exceptions import ValidationError

        from services import secret_box

        if not isinstance(plain, str) or not plain.strip():
            raise ValidationError("secret is required.")
        if len(plain) > self.MAX_SECRET_LEN:
            raise ValidationError("secret is too long.")
        token = secret_box.encrypt(plain)
        fp = secret_box.fingerprint(plain)
        self.secret_ciphertext = token
        self.secret_fingerprint = fp

    def get_secret(self):
        """Plain secret for an adapter, or None when the row has no ciphertext (file-token fallback)."""
        if not self.secret_ciphertext:
            return None
        from services import secret_box

        return secret_box.decrypt(self.secret_ciphertext)

    def can_send(self) -> bool:
        if not self.is_active:
            return False
        from django.utils import timezone
        today = timezone.now().date()
        if self.last_sent_date != today:
            self.sent_today = 0
            self.last_sent_date = today
            self.save(update_fields=["sent_today", "last_sent_date"])
        return self.sent_today < self.daily_send_limit

    def increment_sent(self):
        from django.utils import timezone
        now = timezone.now()
        today = now.date()
        if self.last_sent_date != today:
            self.sent_today = 1
            self.last_sent_date = today
        else:
            self.sent_today += 1
        self.last_used = now
        self.save(update_fields=["sent_today", "last_sent_date", "last_used"])

    @classmethod
    def get_available_account(cls):
        from django.utils import timezone
        accounts = cls.objects.filter(is_active=True)
        available = [acc for acc in accounts if acc.can_send()]
        if not available:
            return None
        primary = next((a for a in available if a.is_primary), None)
        if primary and primary.can_send():
            return primary
        return min(available, key=lambda x: x.last_used or x.created_at)

    @classmethod
    def reset_daily_counters(cls):
        from django.utils import timezone
        today = timezone.now().date()
        cls.objects.filter(last_sent_date__lt=today).update(sent_today=0, last_sent_date=today)


# ============================================================================
# PLATFORM SETTINGS & AI CONFIGURATION
# ============================================================================


class PlatformSettings(TimeStampedModel):
    """Singleton model for platform-wide configuration. Only one row exists."""

    class Meta:
        verbose_name = "Platform Settings"
        verbose_name_plural = "Platform Settings"

    # AI Configuration — defaults match ModelRouter tier assignments (Phase 4.2)
    # These are overrideable per-deployment; ModelRouter is the runtime authority
    ai_primary_model = models.CharField(
        max_length=100, default="amazon.nova-pro-v1:0",
        help_text="Primary model ID for general AI tasks (frontier tier)"
    )
    ai_recommendation_model = models.CharField(
        max_length=100, default="amazon.nova-lite-v1:0",
        help_text="Model for course recommendations (standard tier)"
    )
    ai_translation_model = models.CharField(
        max_length=100, default="amazon.nova-pro-v1:0",
        help_text="Model for translation pipeline (frontier tier)"
    )
    ai_evaluation_model = models.CharField(
        max_length=100, default="amazon.nova-lite-v1:0",
        help_text="Model for quiz/discussion evaluation (standard tier)"
    )
    ai_temperature = models.FloatField(default=0.7, help_text="Default temperature (0.0-1.0)")
    ai_max_tokens = models.IntegerField(default=2000, help_text="Default max tokens per response")
    ai_daily_token_budget = models.IntegerField(default=1000000, help_text="Max tokens/day (0=unlimited)")
    ai_rate_limit_rpm = models.IntegerField(default=60, help_text="Requests per minute limit")
    # P18 T13 kill switches. On by default, so nothing changes until staff switch something off.
    ai_enabled = models.BooleanField(default=True, help_text="Global AI switch. Off: no AI model call is made")
    ai_disabled_tasks = models.JSONField(
        default=list, blank=True, help_text="AI task keys switched off (TaskType values)"
    )

    # Translation Settings
    translation_auto_enabled = models.BooleanField(default=True, help_text="Auto-translate on save")
    translation_source_language = models.CharField(
        max_length=5, default="en", choices=[("en", "English"), ("ar", "Arabic")]
    )
    translation_require_review = models.BooleanField(default=False, help_text="Require human review")

    # Notification Settings
    notifications_email_enabled = models.BooleanField(default=True)
    notifications_digest_enabled = models.BooleanField(default=True)
    notifications_digest_time = models.TimeField(default="09:00", help_text="Daily digest time (UTC)")
    notifications_weekly_day = models.IntegerField(
        default=0,
        choices=[(i, d) for i, d in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])],
    )

    # Platform Branding
    platform_name = models.CharField(max_length=100, default="E-USAM")
    platform_tagline = models.CharField(max_length=200, default="Your Learning Journey Starts Here")
    maintenance_mode = models.BooleanField(default=False)
    maintenance_message = models.TextField(blank=True, default="We're upgrading. Back soon!")

    # Gamification Settings
    xp_per_card_reveal = models.IntegerField(default=10)
    xp_per_quiz_correct = models.IntegerField(default=25)
    xp_per_course_complete = models.IntegerField(default=100)
    xp_per_streak_day = models.IntegerField(default=5)
    streak_freeze_enabled = models.BooleanField(default=True)
    streak_freeze_max = models.IntegerField(default=2, help_text="Max freezes per month")

    # Feature Flags
    feature_leaderboard_enabled = models.BooleanField(default=True)
    feature_discussions_enabled = models.BooleanField(default=True)
    feature_certificates_enabled = models.BooleanField(default=True)
    feature_ai_sandbox_enabled = models.BooleanField(default=True)
    feature_ai_recommendations_enabled = models.BooleanField(default=True)
    feature_code_sandbox_enabled = models.BooleanField(default=True)
    feature_user_registration_enabled = models.BooleanField(default=True)
    feature_reviews_enabled = models.BooleanField(default=True)

    # Security
    session_timeout_minutes = models.IntegerField(default=1440, help_text="Session timeout in minutes")
    min_password_length = models.IntegerField(default=8)
    require_email_verification = models.BooleanField(default=True)

    # Course Generation Settings
    COURSE_GENERATION_MODE_CHOICES = [
        ("manual", "Manual - Admin approves and triggers generation"),
        ("automatic", "Automatic - Auto-approve based on demand/priority"),
    ]
    course_generation_mode = models.CharField(
        max_length=20,
        choices=COURSE_GENERATION_MODE_CHOICES,
        default="manual",
        help_text="How course generation is triggered"
    )
    auto_generate_threshold = models.PositiveIntegerField(
        default=3,
        help_text="Auto-approve when demand_count reaches this threshold"
    )
    auto_publish = models.BooleanField(
        default=False,
        help_text="If True, publish courses automatically after generation"
    )
    max_concurrent_generations = models.PositiveIntegerField(
        default=3,
        help_text="Maximum concurrent course generation tasks"
    )

    # Course Expansion Settings (Phase 4)
    auto_expansion_enabled = models.BooleanField(
        default=False,
        help_text="Enable automatic course expansion (daily new course generation)"
    )
    weekly_course_target = models.PositiveIntegerField(
        default=50,
        help_text="Target number of new courses per week"
    )
    expansion_industries = models.JSONField(
        default=list,
        blank=True,
        help_text="List of industries to rotate through for expansion"
    )
    expansion_difficulties = models.JSONField(
        default=list,
        blank=True,
        help_text='Distribution e.g. [{"level":"beginner","pct":30},{"level":"intermediate","pct":50},{"level":"advanced","pct":20}]'
    )

    # Email Automation Settings (Phase 8)
    email_automation_enabled = models.BooleanField(
        default=True,
        help_text="Master switch for all automated emails"
    )
    digest_frequency = models.CharField(
        max_length=10,
        choices=[("daily", "Daily"), ("weekly", "Weekly"), ("biweekly", "Biweekly")],
        default="weekly",
        help_text="How often to send digest emails"
    )
    reengagement_days_threshold = models.PositiveIntegerField(
        default=7,
        help_text="Days of inactivity before sending re-engagement email"
    )
    streak_warning_hours_before = models.PositiveIntegerField(
        default=6,
        help_text="Hours before streak breaks to send warning email"
    )

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self):
        return "Platform Settings"


class AIPromptTemplate(TimeStampedModel):
    """Admin-editable AI prompts — no code deploy needed to update."""

    class Meta:
        verbose_name = "AI Prompt Template"
        unique_together = ["feature", "variant"]

    FEATURE_CHOICES = [
        ("sandbox_assistant", "Sandbox Assistant"),
        ("quiz_evaluator", "Quiz Evaluator"),
        ("discussion_grader", "Discussion Grader"),
        ("course_recommendation", "Course Recommendation"),
        ("translation", "Translation"),
        ("hint_generator", "Hint Generator"),
        ("code_review", "Code Review"),
    ]

    feature = models.CharField(max_length=50, choices=FEATURE_CHOICES)
    variant = models.CharField(max_length=50, default="default", help_text="e.g., 'technical', 'business'")
    name = models.CharField(max_length=100)
    system_prompt = models.TextField(help_text="System prompt sent to AI")
    user_prompt_template = models.TextField(
        blank=True, help_text="Template with {content}, {user_context}, {card_details}"
    )
    temperature = models.FloatField(null=True, blank=True)
    max_tokens = models.IntegerField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    version = models.IntegerField(default=1)
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"{self.get_feature_display()} — {self.variant} (v{self.version})"


class AIUsageLog(TimeStampedModel):
    """Track AI API usage for monitoring and cost control."""

    class Meta:
        verbose_name = "AI Usage Log"
        indexes = [
            models.Index(fields=["-created_at"]),
            models.Index(fields=["feature", "-created_at"]),
        ]

    feature = models.CharField(max_length=50)
    model_id = models.CharField(max_length=100)
    input_tokens = models.IntegerField(default=0)
    output_tokens = models.IntegerField(default=0)
    total_tokens = models.IntegerField(default=0)
    latency_ms = models.IntegerField(default=0)
    user = models.ForeignKey("users.User", on_delete=models.SET_NULL, null=True, blank=True)
    success = models.BooleanField(default=True)
    error_message = models.TextField(blank=True)
    # P19-A3-T6 (additive, all NULL on old rows). Plain ids, not foreign keys, so a
    # deleted program keeps its cost history and core does not depend on programs.
    program_id = models.PositiveIntegerField(null=True, blank=True, db_index=True)
    cohort_id = models.PositiveIntegerField(null=True, blank=True)
    cost_usd = models.DecimalField(
        max_digits=12, decimal_places=6, null=True, blank=True, verbose_name="Estimated cost (USD)",
        help_text=(
            "ESTIMATE from list prices per 1k tokens, not the AWS bill. Empty when the model has no price. "
            "تقدير من أسعار القائمة لكل ألف رمز، وليس فاتورة AWS. فارغ إذا لم يكن للنموذج سعر."
        ),
    )

    def __str__(self):
        return f"{self.feature} | {self.total_tokens} tokens | {self.created_at:%Y-%m-%d %H:%M}"


class AuditLogImmutableError(Exception):
    """Raised when code tries to change or remove an audit row."""


class InsertOnlyQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise AuditLogImmutableError("Audit rows cannot be updated.")

    def bulk_update(self, objs, fields, batch_size=None):
        raise AuditLogImmutableError("Audit rows cannot be updated.")

    def delete(self):
        raise AuditLogImmutableError("Audit rows cannot be deleted.")


class AdminAuditLog(TimeStampedModel):
    """Track all admin actions for accountability. Insert-only."""

    objects = InsertOnlyQuerySet.as_manager()

    class Meta:
        verbose_name = "Admin Audit Log"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["-created_at"]),
            models.Index(fields=["user", "-created_at"]),
        ]

    user = models.ForeignKey("users.User", on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=50)  # create, update, delete, bulk_action
    model_name = models.CharField(max_length=100)
    object_id = models.CharField(max_length=100, blank=True)
    object_repr = models.CharField(max_length=200, blank=True)
    changes = models.JSONField(default=dict, blank=True, help_text="Fields changed")
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    # P06 additive columns, all optional.
    reason = models.TextField(null=True, blank=True)
    correlation_id = models.CharField(max_length=64, null=True, blank=True)
    user_agent = models.CharField(max_length=300, null=True, blank=True)
    approval_id = models.CharField(max_length=64, null=True, blank=True)

    def __str__(self):
        return f"{self.user} | {self.action} {self.model_name} | {self.created_at:%H:%M}"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise AuditLogImmutableError("Audit rows cannot be updated.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise AuditLogImmutableError("Audit rows cannot be deleted.")


class SyntheticCheckRunQuerySet(models.QuerySet):
    # shortcut: rows can be deleted so a later retention task (ADR-P12-003) can prune; updates are blocked.
    def update(self, **kwargs):
        raise AuditLogImmutableError("Synthetic check rows cannot be updated.")

    def bulk_update(self, objs, fields, batch_size=None):
        raise AuditLogImmutableError("Synthetic check rows cannot be updated.")


class SyntheticCheckRun(models.Model):
    """One result of one synthetic HTTP check. Append only. No user data, no query string."""

    DETAIL_MAX = 200

    objects = SyntheticCheckRunQuerySet.as_manager()

    check_name = models.CharField(max_length=60)
    ok = models.BooleanField()
    http_status = models.PositiveSmallIntegerField(null=True, blank=True)
    duration_ms = models.PositiveIntegerField(default=0)
    detail = models.CharField(max_length=DETAIL_MAX, blank=True, default="")
    release_sha = models.CharField(max_length=40, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["check_name", "-created_at"]),
            models.Index(fields=["-created_at"]),
        ]

    def __str__(self):
        return f"{self.check_name} | {'ok' if self.ok else 'FAIL'} | {self.created_at:%Y-%m-%d %H:%M}"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise AuditLogImmutableError("Synthetic check rows cannot be updated.")
        self.detail = (self.detail or "")[: self.DETAIL_MAX]
        super().save(*args, **kwargs)


class CspReport(models.Model):
    """One browser Content-Security-Policy violation report (P09-S2-T18). No IP, no user agent,
    no query string, no script sample: only which rule was hit, by which host, on which page path."""

    directive = models.CharField(max_length=80, blank=True, default="")
    blocked = models.CharField(max_length=200, blank=True, default="")  # scheme://host, or a keyword such as inline
    document_path = models.CharField(max_length=200, blank=True, default="")
    disposition = models.CharField(max_length=20, blank=True, default="report")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["-created_at"])]

    def __str__(self):
        return f"{self.directive} | {self.blocked} | {self.document_path}"


# P07-S2-T07: the landing page sections. The keys are the blocks that Landing.tsx already draws.
# DEFAULT_ORDER is also the fallback order the page uses when this table is empty or the API is down.
LANDING_SECTION_KEYS = ["hero", "stats", "how_it_works", "features", "bundles", "card_types", "testimonials", "final_cta"]


class LandingSection(models.Model):
    """One landing page section: where it sits, whether it shows, and when. Titles are bilingual.
    A section shows when enabled and now is inside [publish_at, unpublish_at)."""

    key = models.CharField(max_length=30, unique=True, choices=[(k, k) for k in LANDING_SECTION_KEYS])
    position = models.PositiveIntegerField(default=0, help_text="Lower comes first.")
    enabled = models.BooleanField(default=True)
    publish_at = models.DateTimeField(null=True, blank=True)
    unpublish_at = models.DateTimeField(null=True, blank=True)
    title_en = models.CharField(max_length=200, blank=True, default="")
    title_ar = models.CharField(max_length=200, blank=True, default="")
    cta_url = models.CharField(max_length=500, blank=True, default="")  # checked by link_governance
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["position", "key"]

    def __str__(self):
        return self.key

    def clean(self):
        from django.core.exceptions import ValidationError

        from .link_governance import validate_public_link

        try:
            validate_public_link(self.cta_url)
        except ValidationError as exc:
            raise ValidationError({"cta_url": exc.messages})
        if self.publish_at and self.unpublish_at and self.unpublish_at <= self.publish_at:
            raise ValidationError({"unpublish_at": "Must be after publish_at."})

    def is_visible(self, now):
        if not self.enabled:
            return False
        if self.publish_at and now < self.publish_at:
            return False
        return not (self.unpublish_at and now >= self.unpublish_at)

    def snapshot(self):
        return {
            "key": self.key, "position": self.position, "enabled": self.enabled,
            "publish_at": self.publish_at.isoformat() if self.publish_at else None,
            "unpublish_at": self.unpublish_at.isoformat() if self.unpublish_at else None,
            "title_en": self.title_en, "title_ar": self.title_ar, "cta_url": self.cta_url,
        }

    def save(self, *args, **kwargs):
        self.full_clean(exclude=["updated_at"], validate_unique=False)  # the link rules apply on every write path
        super().save(*args, **kwargs)
        actor = self.__dict__.pop("_actor", None)  # one save only; set by the admin (save_model); None for code or seed writes
        LandingSectionRevision.objects.create(
            section=self, data=self.snapshot(), changed_by=actor if getattr(actor, "pk", None) else None
        )


class LandingSectionRevision(models.Model):
    """History: one row per save of a LandingSection, newest first."""

    section = models.ForeignKey(LandingSection, on_delete=models.CASCADE, related_name="revisions")
    data = models.JSONField()
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
