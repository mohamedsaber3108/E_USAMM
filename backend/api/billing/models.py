"""P13B slice 1 T1: feature catalogue and packages.

Nothing reads these tables yet. An active package is frozen: to change it,
create a new version (Package.new_version) and edit the draft copy.
"""

from django.core.exceptions import ValidationError
from django.conf import settings
from django.db import models, transaction
from django.utils import timezone

from api.core.models import TimeStampedModel


class FeatureDefinition(TimeStampedModel):
    TYPES = [
        ("bool", "On or off"),
        ("int", "Whole number limit"),
        ("enum", "One of a list"),
    ]
    PERIODS = [
        ("none", "No period"),
        ("day", "Per day"),
        ("week", "Per week"),
        ("month", "Per month"),
        ("lifetime", "Lifetime"),
    ]
    COMBINE = [
        ("max", "Highest value"),
        ("sum", "Add values"),
        ("or", "Any is on"),
        ("override", "Override wins"),
    ]

    key = models.CharField(max_length=100, unique=True)
    name = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    value_type = models.CharField(max_length=10, choices=TYPES, default="bool")
    period = models.CharField(max_length=10, choices=PERIODS, default="none")
    combine = models.CharField(max_length=10, choices=COMBINE, default="max")
    default_value = models.JSONField(default=bool, blank=True)

    class Meta:
        ordering = ["key"]

    def __str__(self):
        return self.key


class Package(TimeStampedModel):
    STATUS = [
        ("draft", "Draft"),
        ("active", "Active"),
        ("archived", "Archived"),
    ]

    code = models.SlugField(max_length=80)
    version = models.PositiveIntegerField(default=1)
    name = models.CharField(max_length=160)
    status = models.CharField(max_length=10, choices=STATUS, default="draft")
    legacy_plan = models.ForeignKey(
        "payments.Plan",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )

    class Meta:
        ordering = ["code", "-version"]
        constraints = [
            models.UniqueConstraint(fields=["code", "version"], name="billing_package_code_version_uniq"),
        ]

    def __str__(self):
        return f"{self.code} v{self.version}"

    @transaction.atomic
    def new_version(self):
        """Copy this package and its features into a new draft with version + 1."""
        latest = Package.objects.filter(code=self.code).order_by("-version").first()
        copy = Package.objects.create(
            code=self.code,
            version=latest.version + 1,
            name=self.name,
            status="draft",
            legacy_plan=self.legacy_plan,
        )
        PackageFeature.objects.bulk_create(
            PackageFeature(package=copy, feature_id=pf.feature_id, value=pf.value)
            for pf in self.features.all()
        )
        return copy


class PackageFeature(TimeStampedModel):
    package = models.ForeignKey(Package, on_delete=models.CASCADE, related_name="features")
    feature = models.ForeignKey(FeatureDefinition, on_delete=models.PROTECT, related_name="package_values")
    value = models.JSONField(default=bool, blank=True)

    class Meta:
        ordering = ["package_id", "feature_id"]
        constraints = [
            models.UniqueConstraint(fields=["package", "feature"], name="billing_packagefeature_uniq"),
        ]

    def __str__(self):
        return f"{self.package} / {self.feature}"

    def _refuse_if_package_active(self):
        # Check the stored package status, not an in-memory copy.
        status = Package.objects.filter(pk=self.package_id).values_list("status", flat=True).first()
        if status == "active":
            raise ValidationError(
                "This package is active. Create a new version and edit that instead."
            )

    def clean(self):
        super().clean()
        if self.package_id:
            self._refuse_if_package_active()

    # shortcut: queryset update() and bulk_create() skip save(); upgrade with a DB trigger if a caller needs them.
    def save(self, *args, **kwargs):
        self._refuse_if_package_active()
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        self._refuse_if_package_active()
        return super().delete(*args, **kwargs)


class UserPackage(TimeStampedModel):
    """P13B slice 1 T3: a package granted to a user. Read by the resolver only."""

    STATUS = [
        ("active", "Active"),
        ("grace", "Grace"),
        ("cancelled", "Cancelled"),
        ("expired", "Expired"),
    ]
    SOURCES = [
        ("order", "Order"),
        ("promo", "Promo"),
        ("manual", "Manual"),
        ("org_seat", "Org seat"),
        ("referral", "Referral"),
        ("migration", "Migration"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="user_packages")
    package = models.ForeignKey(Package, on_delete=models.PROTECT, related_name="user_packages")
    # Version the user got, kept for grandfathering (edge case 28).
    package_version = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=10, choices=STATUS, default="active")
    source = models.CharField(max_length=10, choices=SOURCES, default="manual")
    source_id = models.CharField(max_length=100, blank=True, default="")
    starts_at = models.DateTimeField(default=timezone.now)
    ends_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-starts_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "package", "source", "source_id"], name="billing_userpackage_grant_uniq"
            ),
        ]
        indexes = [models.Index(fields=["user", "status"])]

    def __str__(self):
        return f"{self.user_id} -> {self.package} ({self.status})"


class EntitlementOverride(TimeStampedModel):
    """P13B slice 1 T3: a value that beats every package for one user.

    `segment` is stored but ignored by the resolver until segments exist (ADR-P13B-002).
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE, related_name="entitlement_overrides"
    )
    segment = models.CharField(max_length=80, blank=True, default="")
    feature = models.ForeignKey(FeatureDefinition, on_delete=models.PROTECT, related_name="overrides")
    value = models.JSONField(default=bool, blank=True)
    reason = models.CharField(max_length=255, blank=True, default="")
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-id"]
        indexes = [models.Index(fields=["user", "feature"])]

    def __str__(self):
        return f"{self.user_id or self.segment} / {self.feature}"


class UsageCounter(TimeStampedModel):
    """P13B slice 1 T4: units a user has used of one feature in one period (Cairo time)."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="usage_counters")
    feature = models.ForeignKey(FeatureDefinition, on_delete=models.PROTECT, related_name="usage_counters")
    # day "2026-12-06", week "2026-W49", month "2026-12", or "all" for no reset.
    period_key = models.CharField(max_length=16)
    used = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-id"]
        constraints = [
            models.UniqueConstraint(fields=["user", "feature", "period_key"], name="billing_usagecounter_uniq"),
        ]

    def __str__(self):
        return f"{self.user_id} / {self.feature} / {self.period_key} = {self.used}"


class UsageEvent(TimeStampedModel):
    """One consume call. The unique idempotency key makes a retry count once."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="usage_events")
    feature = models.ForeignKey(FeatureDefinition, on_delete=models.PROTECT, related_name="usage_events")
    counter = models.ForeignKey(UsageCounter, on_delete=models.CASCADE, related_name="events")
    idempotency_key = models.CharField(max_length=200, unique=True)
    units = models.PositiveIntegerField(default=1)
    used_after = models.PositiveIntegerField(default=0)
    refunded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-id"]

    def __str__(self):
        return f"{self.idempotency_key} ({self.units})"
