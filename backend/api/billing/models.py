"""P13B slice 1 T1: feature catalogue and packages.

Nothing reads these tables yet. An active package is frozen: to change it,
create a new version (Package.new_version) and edit the draft copy.
"""

from django.core.exceptions import ValidationError
from django.db import models, transaction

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
