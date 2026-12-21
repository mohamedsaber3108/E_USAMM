"""C8: mail pause switch (who, when, why) and the daily digest record.

A MailPause row is one stop. scope "global" holds every outbox send; "mailbox" holds the mail of
campaigns that use one GmailAccount (target_id); "campaign" holds one campaign (target_id).
Held mail stays queued. Resume closes the row, it never deletes it.
"""

from django.conf import settings
from django.db import models


class MailPause(models.Model):
    SCOPES = [("global", "Global"), ("mailbox", "Mailbox"), ("campaign", "Campaign")]

    scope = models.CharField(max_length=10, choices=SCOPES, db_default="global", default="global")
    target_id = models.PositiveIntegerField(db_default=0, default=0)  # 0 for global
    active = models.BooleanField(db_default=True, default=True)
    reason = models.CharField(max_length=200, db_default="", default="")
    paused_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    paused_at = models.DateTimeField(auto_now_add=True)
    resumed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    resumed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-paused_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["scope", "target_id"], condition=models.Q(active=True), name="uniq_active_mail_pause"
            )
        ]

    def __str__(self):
        return f"pause {self.scope}:{self.target_id} ({'on' if self.active else 'resumed'})"


class DigestRun(models.Model):
    """One digest per staff user per day. The unique pair makes a re-run send nothing new."""

    day = models.DateField()
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    outbox = models.ForeignKey(
        "notifications.OutboxEmail", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["day", "user"], name="uniq_digest_day_user")]

    def __str__(self):
        return f"digest {self.day} user {self.user_id}"
