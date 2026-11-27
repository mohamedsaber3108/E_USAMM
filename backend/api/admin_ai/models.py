from django.db import models


class AIProbeDay(models.Model):
    """Real AI probe calls made on one UTC day. Keeps the daily cap across cache flushes."""

    day = models.DateField(unique=True)
    calls = models.PositiveIntegerField(default=0)

    class Meta:
        app_label = "admin_ai"

    def __str__(self):
        return f"{self.day}: {self.calls}"
