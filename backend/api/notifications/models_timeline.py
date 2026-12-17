"""C3 (A1-T9): one learner's communication timeline. Data only, no bodies.

An entry says "this happened" with a short summary (the mail subject) and a pointer to the source
row (source_type + source_id). It never holds a mail body. Written by notifications/timeline.py.
Learner data: user is CASCADE and the model is listed in services.learner_data_registry.
Inbox entries follow INBOX_RETENTION_DAYS (timeline.purge_inbox_entries).
"""

from django.conf import settings
from django.db import models


class TimelineEntry(models.Model):
    KINDS = [("mail_sent", "Mail sent"), ("mail_held", "Mail held by a pause"), ("inbox_message", "Message received")]
    SOURCES = [("outbox", "Outbox"), ("inbox", "Inbox")]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="timeline_entries")
    kind = models.CharField(max_length=20, choices=KINDS)
    source_type = models.CharField(max_length=10, choices=SOURCES)
    source_id = models.PositiveBigIntegerField()
    summary = models.CharField(max_length=300, blank=True, default="", db_default="")  # subject only
    category = models.CharField(max_length=60, blank=True, default="", db_default="")
    occurred_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-occurred_at", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["kind", "source_type", "source_id"], name="uniq_timeline_source"),
        ]
        indexes = [
            models.Index(fields=["user", "created_at"], name="timeline_user_created_idx"),
            models.Index(fields=["user", "-occurred_at"], name="timeline_user_occurred_idx"),
        ]

    def __str__(self):
        return f"timeline {self.kind} user {self.user_id}"
