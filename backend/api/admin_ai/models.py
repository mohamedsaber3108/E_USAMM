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
