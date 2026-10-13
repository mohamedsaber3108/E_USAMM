"""
Legal / Privacy / Consent data model.

Implements the architecture locked in
AUDIT_2026-09/12_COMMERCE_LEGAL_ARCHITECTURE_LOCK.md (§13, §22) and the
Legal/Privacy/Consent master spec. Everything here is CONFIG-DRIVEN — legal text
lives in the DB (versioned), not hardcoded in React. Jurisdiction / audience /
language are first-class so additional countries and account types can be added
later without schema changes.

Nothing fabricates legal facts: policy bodies ship as drafts explicitly marked
`[REQUIRES LEGAL REVIEW]` until counsel confirms them.
"""

from django.db import models
from django.conf import settings
from django.utils import timezone

from api.core.models import TimeStampedModel


# ── Shared vocabularies ───────────────────────────────────────────────────────

POLICY_TYPES = [
    ("terms", "Terms of Service"),
    ("privacy", "Privacy Policy"),
    ("cookies", "Cookie Policy"),
    ("refund", "Refund & Cancellation Policy"),
    ("payment_terms", "Payment Terms"),
    ("acceptable_use", "Acceptable Use Policy"),
    ("ai_data", "AI & Data Use"),
    ("data_retention", "Data Retention"),
    ("security", "Security & Data Protection"),
    ("third_party", "Third-Party Services"),
    ("intl_transfers", "International Data Transfers"),
    ("business_terms", "Business / Employer Terms"),
    ("government_terms", "Government / Institution Terms"),
]

AUDIENCE_CHOICES = [
    ("all", "All users"),
    ("individual", "Individual"),
    ("business", "Business"),
    ("government", "Government"),
]

# Jurisdiction is a free-ish code (ISO-3166 alpha-2 or 'default'); default rules
# apply when no jurisdiction-specific version exists.
JURISDICTION_DEFAULT = "default"

LANGUAGE_CHOICES = [("en", "English"), ("ar", "Arabic")]

VERSION_STATUS = [
    ("draft", "Draft"),
    ("under_review", "Under Review"),
    ("approved", "Approved (not yet public)"),
    ("published", "Published (public canonical)"),
    ("retired", "Retired"),
    # 'current' retained for backward-compat with any pre-existing rows; treated
    # as published by resolution. New flow uses 'published'.
    ("current", "Current (legacy = published)"),
]

# Statuses that are safe to serve to the public as the canonical policy.
PUBLIC_STATUSES = ("published", "current")


class Policy(TimeStampedModel):
    """A legal document identity (e.g. 'Privacy Policy'). Versions hold the text."""

    policy_type = models.CharField(max_length=40, choices=POLICY_TYPES, unique=True)
    slug = models.SlugField(unique=True)
    # Whether this policy must be explicitly accepted (Terms) vs. acknowledged
    # (Privacy) vs. informational only (Security). Drives signup/checkout UX.
    requires_acceptance = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Policy"
        verbose_name_plural = "Policies"
        ordering = ["policy_type"]

    def __str__(self):
        return self.get_policy_type_display()

    def current_version(self, language="en", jurisdiction=JURISDICTION_DEFAULT,
                        audience="all", include_drafts=False):
        """
        Resolve the best policy version for a context, with graceful fallback.

        Public callers get ONLY published/current versions — draft / under_review
        / approved versions are never served as the public canonical (so
        [REQUIRES LEGAL REVIEW] placeholders can't leak to real users).
        Admin preview passes include_drafts=True to see unpublished drafts.
        """
        if include_drafts:
            qs = self.versions.filter(language=language).exclude(status="retired")
        else:
            qs = self.versions.filter(status__in=PUBLIC_STATUSES, language=language)
        # Prefer exact jurisdiction+audience, then jurisdiction, then default.
        for juris, aud in [
            (jurisdiction, audience),
            (jurisdiction, "all"),
            (JURISDICTION_DEFAULT, audience),
            (JURISDICTION_DEFAULT, "all"),
        ]:
            match = qs.filter(jurisdiction=juris, audience=aud).order_by("-effective_date").first()
            if match:
                return match
        return qs.order_by("-effective_date").first()


class PolicyVersion(TimeStampedModel):
    """
    A specific published (or draft/retired) version of a policy, scoped to a
    language + jurisdiction + audience. Old versions are NEVER overwritten —
    publishing a new 'current' retires the previous one.
    """

    policy = models.ForeignKey(Policy, on_delete=models.CASCADE, related_name="versions")
    language = models.CharField(max_length=5, choices=LANGUAGE_CHOICES, default="en")
    jurisdiction = models.CharField(max_length=10, default=JURISDICTION_DEFAULT)
    audience = models.CharField(max_length=20, choices=AUDIENCE_CHOICES, default="all")

    version = models.CharField(max_length=20, help_text="Semantic version, e.g. 1.0.0")
    title = models.CharField(max_length=200)
    body = models.TextField(help_text="Full policy text (Markdown).")
    summary = models.TextField(blank=True, help_text="Plain-language summary of changes.")

    status = models.CharField(max_length=15, choices=VERSION_STATUS, default="draft")
    effective_date = models.DateField(null=True, blank=True)
    material_change = models.BooleanField(
        default=False, help_text="A material change may require users to re-accept."
    )
    requires_reacceptance = models.BooleanField(default=False)

    # Links the EN and AR releases of the same logical version together so the
    # platform knows they represent one policy release (spec §35).
    release_group = models.CharField(
        max_length=64, blank=True,
        help_text="Shared id linking EN/AR variants of the same release.",
    )

    requires_legal_review = models.BooleanField(
        default=True,
        help_text="True while the text is a placeholder/draft awaiting counsel.",
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="authored_policy_versions",
    )

    class Meta:
        verbose_name = "Policy Version"
        verbose_name_plural = "Policy Versions"
        ordering = ["policy", "language", "-effective_date"]
        unique_together = [["policy", "language", "jurisdiction", "audience", "version"]]
        indexes = [
            models.Index(fields=["policy", "status", "language"]),
        ]

    def __str__(self):
        return f"{self.policy} v{self.version} [{self.language}/{self.jurisdiction}/{self.audience}] ({self.status})"


class UserPolicyAcceptance(TimeStampedModel):
    """Immutable record that a user accepted a specific policy version."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="policy_acceptances",
    )
    policy_version = models.ForeignKey(
        PolicyVersion, on_delete=models.PROTECT, related_name="acceptances",
    )
    accepted_at = models.DateTimeField(default=timezone.now)
    # How it was obtained (e.g. 'signup', 'reacceptance_gate', 'checkout').
    method = models.CharField(max_length=40, default="signup")
    jurisdiction = models.CharField(max_length=10, default=JURISDICTION_DEFAULT)

    class Meta:
        verbose_name = "User Policy Acceptance"
        verbose_name_plural = "User Policy Acceptances"
        ordering = ["-accepted_at"]
        indexes = [models.Index(fields=["user", "policy_version"])]

    def __str__(self):
        return f"{self.user} accepted {self.policy_version} @ {self.accepted_at:%Y-%m-%d}"


# ── Consent (separate from policy acceptance) ─────────────────────────────────

class ConsentPurpose(TimeStampedModel):
    """A distinct, auditable processing purpose a user can consent to / withdraw."""

    code = models.SlugField(unique=True, help_text="e.g. 'marketing_email', 'ai_personalization'")
    name = models.CharField(max_length=120)
    name_ar = models.CharField(max_length=120, blank=True)
    description = models.TextField(blank=True)
    description_ar = models.TextField(blank=True)
    # Optional consent (user may decline) vs required (service cannot function).
    optional = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Consent Purpose"
        verbose_name_plural = "Consent Purposes"
        ordering = ["code"]

    def __str__(self):
        return self.name


class ConsentRecord(TimeStampedModel):
    """Current + historical consent state for a (user, purpose)."""

    STATUS = [("granted", "Granted"), ("withdrawn", "Withdrawn")]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="consent_records",
    )
    purpose = models.ForeignKey(ConsentPurpose, on_delete=models.PROTECT, related_name="records")
    status = models.CharField(max_length=10, choices=STATUS)
    source = models.CharField(max_length=40, default="privacy_center", help_text="UI/source of the action")
    jurisdiction = models.CharField(max_length=10, default=JURISDICTION_DEFAULT)
    # Set when a later record supersedes this one (keeps full history).
    superseded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Consent Record"
        verbose_name_plural = "Consent Records"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "purpose", "superseded_at"])]

    def __str__(self):
        return f"{self.user} {self.status} {self.purpose.code}"


# ── Cookies / tracking ────────────────────────────────────────────────────────

COOKIE_CATEGORY_CODES = [
    ("necessary", "Strictly Necessary"),
    ("preferences", "Preferences / Functional"),
    ("analytics", "Analytics"),
    ("marketing", "Marketing / Advertising"),
]


class CookieCategory(TimeStampedModel):
    """A consent category for trackers. 'necessary' is always on."""

    code = models.CharField(max_length=20, choices=COOKIE_CATEGORY_CODES, unique=True)
    name = models.CharField(max_length=80)
    name_ar = models.CharField(max_length=80, blank=True)
    description = models.TextField(blank=True)
    description_ar = models.TextField(blank=True)
    # Necessary cookies cannot be rejected.
    always_on = models.BooleanField(default=False)
    display_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        verbose_name = "Cookie Category"
        verbose_name_plural = "Cookie Categories"
        ordering = ["display_order", "code"]

    def __str__(self):
        return self.name


class CookieDefinition(TimeStampedModel):
    """A concrete cookie / local-storage key / SDK, mapped to a category."""

    category = models.ForeignKey(CookieCategory, on_delete=models.CASCADE, related_name="cookies")
    name = models.CharField(max_length=120)
    provider = models.CharField(max_length=120, blank=True)
    purpose = models.CharField(max_length=255, blank=True)
    first_party = models.BooleanField(default=True)
    duration = models.CharField(max_length=80, blank=True, help_text="e.g. 'Session', '12 months'")

    class Meta:
        verbose_name = "Cookie Definition"
        verbose_name_plural = "Cookie Definitions"
        ordering = ["category", "name"]

    def __str__(self):
        return f"{self.name} ({self.category.code})"


class CookieConsent(TimeStampedModel):
    """
    A visitor's cookie choices. Works for anonymous visitors (via a client-side
    consent_id stored in a cookie) and authenticated users; on login the
    anonymous record is linked to the user.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True,
        related_name="cookie_consents",
    )
    consent_id = models.CharField(
        max_length=64, db_index=True,
        help_text="Opaque client-generated id for anonymous visitors.",
    )
    # Per-category booleans; 'necessary' is implicitly always true.
    preferences = models.BooleanField(default=False)
    analytics = models.BooleanField(default=False)
    marketing = models.BooleanField(default=False)
    policy_version = models.CharField(max_length=20, blank=True, help_text="Cookie policy version at time of choice")
    jurisdiction = models.CharField(max_length=10, default=JURISDICTION_DEFAULT)

    class Meta:
        verbose_name = "Cookie Consent"
        verbose_name_plural = "Cookie Consents"
        ordering = ["-created_at"]

    def __str__(self):
        who = self.user or self.consent_id
        return f"CookieConsent({who})"


# ── Privacy requests (DSAR-style) ─────────────────────────────────────────────

class PrivacyRequest(TimeStampedModel):
    """An authenticated data-subject request + its workflow state."""

    TYPES = [
        ("access", "Access"),
        ("correction", "Correction"),
        ("deletion", "Deletion"),
        ("export", "Export / Portability"),
        ("withdrawal", "Consent Withdrawal"),
        ("complaint", "Complaint"),
    ]
    STATUS = [
        ("submitted", "Submitted"),
        ("verifying", "Verifying Identity"),
        ("in_progress", "In Progress"),
        ("completed", "Completed"),
        ("rejected", "Rejected"),
        ("cancelled", "Cancelled"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="privacy_requests",
    )
    request_type = models.CharField(max_length=20, choices=TYPES)
    status = models.CharField(max_length=20, choices=STATUS, default="submitted", db_index=True)
    details = models.TextField(blank=True, help_text="User-provided context.")
    jurisdiction = models.CharField(max_length=10, default=JURISDICTION_DEFAULT)
    due_date = models.DateField(null=True, blank=True, help_text="Per configured legal rule.")
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="assigned_privacy_requests",
    )
    resolution_notes = models.TextField(blank=True)

    class Meta:
        verbose_name = "Privacy Request"
        verbose_name_plural = "Privacy Requests"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "status"])]

    def __str__(self):
        return f"{self.get_request_type_display()} by {self.user} ({self.status})"


class PrivacyRequestEvent(TimeStampedModel):
    """Audit trail of state changes/notes on a privacy request."""

    request = models.ForeignKey(PrivacyRequest, on_delete=models.CASCADE, related_name="events")
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
    )
    event = models.CharField(max_length=120)
    note = models.TextField(blank=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.request_id}: {self.event}"


# ── Processor inventory + retention (config/reference, not auto-enforced) ─────

class Processor(TimeStampedModel):
    """A third-party service that may process platform/user data (subprocessor)."""

    name = models.CharField(max_length=120)
    category = models.CharField(max_length=60, help_text="e.g. hosting, email, AI, payments")
    purpose = models.CharField(max_length=255, blank=True)
    data_categories = models.CharField(max_length=255, blank=True)
    processing_regions = models.CharField(max_length=120, blank=True)
    privacy_url = models.URLField(blank=True)
    dpa_status = models.CharField(
        max_length=60, blank=True, default="requires_review",
        help_text="Contract/DPA review status — REQUIRES LEGAL REVIEW by default.",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Processor / Subprocessor"
        verbose_name_plural = "Processors / Subprocessors"
        ordering = ["category", "name"]

    def __str__(self):
        return f"{self.name} ({self.category})"


class DataRetentionRule(TimeStampedModel):
    """Configured retention guidance per data category (reference, not an enforcer)."""

    data_category = models.CharField(max_length=120, unique=True)
    purpose = models.CharField(max_length=255, blank=True)
    default_retention = models.CharField(max_length=120, blank=True, help_text="e.g. '24 months after last activity'")
    legal_exception = models.CharField(max_length=255, blank=True)
    deletion_trigger = models.CharField(max_length=255, blank=True)
    requires_legal_review = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Data Retention Rule"
        verbose_name_plural = "Data Retention Rules"
        ordering = ["data_category"]

    def __str__(self):
        return self.data_category


class LegalAuditLog(TimeStampedModel):
    """Audit trail for legal/privacy admin actions (publish, re-consent, DSAR access…)."""

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="legal_audit_entries",
    )
    action = models.CharField(max_length=120)
    target = models.CharField(max_length=255, blank=True)
    reason = models.TextField(blank=True)
    # Minimal, non-sensitive before/after snapshot (never secrets).
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        verbose_name = "Legal Audit Log"
        verbose_name_plural = "Legal Audit Log"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["action", "-created_at"])]

    def __str__(self):
        return f"{self.action} by {self.actor} @ {self.created_at:%Y-%m-%d %H:%M}"
