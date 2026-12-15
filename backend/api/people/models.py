"""People import tables (P24-A1-T1). Additive: no change to User.

Only the hash and capped parsed rows are kept, never the uploaded file.
"""
from django.conf import settings
from django.db import models


class ImportBatch(models.Model):
    class Status(models.TextChoices):
        PREVIEW = "preview", "Preview"
        COMMITTING = "committing", "Committing"
        COMMITTED = "committed", "Committed"
        UNDONE = "undone", "Undone"
        FAILED = "failed", "Failed"
        EXPIRED = "expired", "Expired"  # left in preview past the TTL; personal data purged

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="people_import_batches"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    source_hash = models.CharField(max_length=64, db_index=True)
    source_kind = models.CharField(max_length=10)
    counts = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PREVIEW)
    undo_deadline = models.DateTimeField(null=True, blank=True)
    error_file = models.CharField(max_length=255, blank=True)
    # PR2 (P24-A1 T4-T11), all additive.
    adapter = models.CharField(max_length=30, default="people")  # key in adapters.REGISTRY
    action = models.CharField(max_length=12, blank=True)  # invite / create / contact
    adults_attested = models.BooleanField(default=False)  # staff said the list is 18+ only
    approval_id = models.PositiveIntegerField(null=True, blank=True)  # ops.ApprovalRequest id
    progress = models.JSONField(default=dict, blank=True)  # {"done": n, "total": m}
    committed_at = models.DateTimeField(null=True, blank=True)
    # Round 2 (judges): when the commit began (rolling daily cap), last sign of life of the job
    # (a stuck batch can be resumed or undone), and when raw cells were purged.
    commit_started_at = models.DateTimeField(null=True, blank=True, db_index=True)
    heartbeat_at = models.DateTimeField(null=True, blank=True)
    purged_at = models.DateTimeField(null=True, blank=True)
    # Who pressed "commit" (the creator `actor` may differ when a super admin runs another person's
    # batch). Grant rights, the "not yourself" rule and the audit actor use this one. Empty before commit.
    committer = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    # Where an adapter puts people, ids only (cohort roster: {"cohort_id": n}). Empty for "people".
    target = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"Import {self.pk} ({self.source_kind}, {self.status})"


class Contact(models.Model):
    """A prospect without an account."""

    email = models.EmailField(blank=True, db_index=True)
    first_name = models.CharField(max_length=150, blank=True)
    last_name = models.CharField(max_length=150, blank=True)
    phone = models.CharField(max_length=16, blank=True, db_index=True)  # E.164
    language = models.CharField(max_length=5, blank=True)
    consent_marketing = models.BooleanField(default=False)
    consent_at = models.DateTimeField(null=True, blank=True)
    source_batch = models.ForeignKey(
        ImportBatch, null=True, blank=True, on_delete=models.SET_NULL, related_name="contacts"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["email"], condition=~models.Q(email=""), name="people_contact_email_uniq"
            ),
        ]

    def __str__(self):
        return self.email or self.phone or f"Contact {self.pk}"


class ImportRow(models.Model):
    batch = models.ForeignKey(ImportBatch, on_delete=models.CASCADE, related_name="rows")
    row_no = models.PositiveIntegerField()
    raw = models.JSONField(default=list, blank=True)  # capped by the parser
    normalized = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=12)  # new / existing / duplicate / invalid
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    contact = models.ForeignKey(Contact, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    reasons = models.JSONField(default=list, blank=True)  # invalid_email, invalid_phone, no_contact
    existing = models.JSONField(default=dict, blank=True)  # {"kind": user|contact, "id": n, "by": email|phone}
    # What the commit did: created_user, invited, created_contact, skipped_existing,
    # skipped_duplicate, error, then after undo: undone or kept_in_use.
    outcome = models.CharField(max_length=24, blank=True)
    error = models.CharField(max_length=40, blank=True)
    acted_at = models.DateTimeField(null=True, blank=True)
    # Ids of what this row created (grant_id, user_package_id), so undo ends exactly those. No personal data.
    result = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ("batch_id", "row_no")
        constraints = [models.UniqueConstraint(fields=["batch", "row_no"], name="people_row_no_uniq")]


class ConsentRecord(models.Model):
    """Who agreed to what, from where. Points at a contact or a user."""

    contact = models.ForeignKey(Contact, null=True, blank=True, on_delete=models.CASCADE, related_name="consents")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE, related_name="people_consents"
    )
    purpose = models.CharField(max_length=40)  # for example marketing_email
    source = models.CharField(max_length=60)
    given_at = models.DateTimeField()
    evidence = models.TextField(blank=True, max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(models.Q(contact__isnull=False) | models.Q(user__isnull=False)),
                name="people_consent_has_subject",
            ),
        ]
