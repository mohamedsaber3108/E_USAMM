"""C5a (A4-T1..T3): staff inbox models. Data only.

A thread holds the messages read from one mailbox. A message keeps the stripped reply text
(not the quoted history) and, when the sender address matches exactly one learner, the user link.
The classify and draft fields are written by C5b. Nothing here sends mail.
Learner data: InboxMessage.user is CASCADE and listed in services.learner_data_registry.
"""

from django.conf import settings
from django.db import models


class InboxThread(models.Model):
    mailbox = models.ForeignKey("core.GmailAccount", on_delete=models.CASCADE, related_name="+")
    thread_key = models.CharField(max_length=200)  # provider thread id, or the root Message-ID
    subject = models.CharField(max_length=300, blank=True, default="", db_default="")
    last_message_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-last_message_at", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["mailbox", "thread_key"], name="inbox_thread_unique_key"),
        ]


class InboxMessage(models.Model):
    LINK_CHOICES = [("none", "None"), ("address", "Address"), ("ambiguous", "Ambiguous"), ("unverified", "Unverified")]
    STATUS_CHOICES = [("new", "New"), ("read", "Read"), ("handled", "Handled")]
    REVIEW_CHOICES = [("new", "New"), ("drafted", "Drafted"), ("approved", "Approved"),
                      ("rejected", "Rejected"), ("sent", "Sent")]

    thread = models.ForeignKey(InboxThread, on_delete=models.CASCADE, related_name="messages")
    external_id = models.CharField(max_length=200)  # Message-ID header or provider id; unique per thread's mailbox
    mailbox = models.ForeignKey("core.GmailAccount", on_delete=models.CASCADE, related_name="+")
    sender_email = models.EmailField(max_length=254)
    subject = models.CharField(max_length=300, blank=True, default="", db_default="")
    body_text = models.TextField(blank=True, default="", db_default="")  # reply text only, quotes stripped
    received_at = models.DateTimeField()
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE, related_name="inbox_messages",
    )
    link_state = models.CharField(max_length=10, choices=LINK_CHOICES, default="none", db_default="none")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="new", db_default="new")
    # Written by C5b only.
    category = models.CharField(max_length=20, blank=True, default="", db_default="")
    draft_text = models.TextField(blank=True, default="", db_default="")
    draft_confidence = models.FloatField(null=True, blank=True)
    draft_sources = models.JSONField(default=list, db_default=[], blank=True)
    # Written by C6 only: staff review of the AI draft. `status` above is the read state; this is the review state.
    review_state = models.CharField(max_length=10, choices=REVIEW_CHOICES, default="new", db_default="new")
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    rejected_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
    )
    rejected_at = models.DateTimeField(null=True, blank=True)
    reject_reason = models.CharField(max_length=300, blank=True, default="", db_default="")
    sla_due_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-received_at", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["mailbox", "external_id"], name="inbox_message_unique_ext"),
        ]
        indexes = [models.Index(fields=["status", "-received_at"], name="inbox_msg_status_idx")]
