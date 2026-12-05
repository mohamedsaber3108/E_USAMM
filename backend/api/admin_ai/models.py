from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class AIProbeDay(models.Model):
    """Real AI probe calls made on one UTC day. Keeps the daily cap across cache flushes."""

    day = models.DateField(unique=True)
    calls = models.PositiveIntegerField(default=0)

    class Meta:
        app_label = "admin_ai"

    def __str__(self):
        return f"{self.day}: {self.calls}"


class AIUsageDay(models.Model):
    """Real AI model calls on one UTC day. user_id 0 = all users; other rows are per user (T-05c)."""

    day = models.DateField()
    user_id = models.PositiveBigIntegerField(default=0)
    calls = models.PositiveIntegerField(default=0)

    class Meta:
        app_label = "admin_ai"
        constraints = [models.UniqueConstraint(fields=["day", "user_id"], name="ai_usage_day_user_uniq")]

    def __str__(self):
        return f"{self.day} user {self.user_id}: {self.calls}"


class BackupRecord(models.Model):
    """T-11a: one backup or one restore test, entered by a superuser. Holds no secrets."""

    KIND_BACKUP = "backup"
    KIND_RESTORE_TEST = "restore_test"
    KIND_CHOICES = [(KIND_BACKUP, "Backup"), (KIND_RESTORE_TEST, "Restore test")]

    kind = models.CharField(max_length=20, choices=KIND_CHOICES)
    happened_at = models.DateTimeField()
    ok = models.BooleanField(default=True)
    note = models.CharField(
        max_length=200, blank=True, help_text="Short plain note. Never put passwords, keys or paths to secrets here."
    )
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = "admin_ai"
        ordering = ["-happened_at"]
        indexes = [models.Index(fields=["kind", "-happened_at"], name="admin_ai_backup_kind_at")]

    def __str__(self):
        return f"{self.kind} {self.happened_at:%Y-%m-%d} ok={self.ok}"


class FeatureFlag(models.Model):
    """T-11c: on or off for one module, set by a superuser with a reason. Missing row = default."""

    key = models.CharField(max_length=50, unique=True)
    enabled = models.BooleanField(default=True)
    reason = models.CharField(max_length=200, blank=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    updated_at = models.DateTimeField(auto_now=True)
    # P06 task 5: additive rollout controls. Defaults keep old rows behaving as before.
    description = models.CharField(max_length=300, blank=True, default="")
    rollout_pct = models.PositiveSmallIntegerField(
        default=100, validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    environment = models.CharField(max_length=30, blank=True, default="")  # blank = all
    expires_at = models.DateTimeField(null=True, blank=True)
    kill_switch = models.BooleanField(default=False)
    # Only rows with client_visible=True are sent to the browser (GET /api/v1/flags/).
    client_visible = models.BooleanField(default=False)

    class Meta:
        app_label = "admin_ai"
        ordering = ["key"]

    def __str__(self):
        return f"{self.key} enabled={self.enabled}"


class UserNote(models.Model):
    """EDU-ADM-22: a staff note on a learner's account. Append-only (no edit, no delete)."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="admin_notes")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+",
    )
    text = models.CharField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "-created_at"])]

    def __str__(self):
        return f"note {self.pk} on user {self.user_id}"


class FeatureGrantQuerySet(models.QuerySet):
    def active(self, now=None):
        """Not revoked and not expired at `now` (checked at call time, never cached)."""
        from django.utils import timezone

        return self.filter(revoked_at__isnull=True, expires_at__gt=now or timezone.now())


def user_has_grant(user, key, now=None):
    """The one check a feature must call when grants are enforced (EDU-ADM-22 part 2).

    It re-reads the database and re-checks expiry on every call, so an expired or revoked
    grant stops working at once.
    """
    if not getattr(user, "is_authenticated", False) or not getattr(user, "is_active", False):
        return False  # anonymous or suspended: no grant counts
    return FeatureGrant.objects.filter(user=user, key=key).active(now).exists()


class FeatureGrant(models.Model):
    """EDU-ADM-22: a time-limited grant of one module (flags.MODULES key) to one user, with a reason.

    A grant never changes is_staff, is_superuser or groups. Like the module switches (T-11c),
    no feature reads grants yet: they are recorded and shown under "why access".
    """

    MAX_DAYS = 90
    # Rule: at most one active grant per user and module. A second one is refused (409);
    # to change the end date, revoke the active grant and grant again.

    objects = FeatureGrantQuerySet.as_manager()

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="feature_grants")
    key = models.CharField(max_length=50)
    reason = models.CharField(max_length=300)
    expires_at = models.DateTimeField()
    granted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    revoked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "expires_at"])]

    def is_active(self, now=None):
        from django.utils import timezone

        now = now or timezone.now()
        return self.revoked_at is None and self.expires_at > now

    def __str__(self):
        return f"grant {self.key} to user {self.user_id}"


class ServerError(models.Model):
    """P09 A3 (ADR-P09-006): one group of unhandled server errors.

    Holds the route, status, exception class name and a hash of the traceback
    frames. Never holds request bodies, headers, cookies, query strings, user
    ids or exception messages (messages can contain personal data).
    """

    fingerprint = models.CharField(max_length=64, unique=True)
    route = models.CharField(max_length=255)
    method = models.CharField(max_length=10)
    status_code = models.PositiveSmallIntegerField(default=500)
    exception_type = models.CharField(max_length=120)
    traceback_hash = models.CharField(max_length=64)
    count = models.PositiveIntegerField(default=1)
    first_seen = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField()

    class Meta:
        app_label = "admin_ai"
        ordering = ["-last_seen"]

    def __str__(self):
        return f"{self.exception_type} {self.route} x{self.count}"
