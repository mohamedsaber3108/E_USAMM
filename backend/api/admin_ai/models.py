from django.conf import settings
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

    class Meta:
        app_label = "admin_ai"
        ordering = ["key"]

    def __str__(self):
        return f"{self.key} enabled={self.enabled}"
