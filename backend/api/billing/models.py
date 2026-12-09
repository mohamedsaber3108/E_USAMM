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
    # P13C T1: display and catalogue fields. Defaults keep old rows valid.
    name_ar = models.CharField(max_length=160, blank=True, default="")
    description_ar = models.TextField(blank=True, default="")
    # Private until the owner publishes it on the public pricing page.
    is_public = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    # Read only in the UI: names of the code places that enforce this feature.
    where_enforced = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ["key"]

    def __str__(self):
        return self.key

    @classmethod
    def public_features(cls):
        """Features the public pricing page may show: public and active only."""
        return cls.objects.filter(is_public=True, is_active=True)

    def _refuse_key_change_if_used(self):
        if not self.pk:
            return
        old_key = type(self).objects.filter(pk=self.pk).values_list("key", flat=True).first()
        if old_key is not None and old_key != self.key and self.package_values.exists():
            raise ValidationError("The key cannot change once a package uses this feature.")

    def clean(self):
        super().clean()
        self._refuse_key_change_if_used()

    def save(self, *args, **kwargs):
        self._refuse_key_change_if_used()
        super().save(*args, **kwargs)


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
    # P13C T1: display fields. Defaults keep old rows valid.
    KINDS = [
        ("plan", "Plan"),
        ("addon", "Add-on"),
        ("free", "Free"),
    ]
    name_ar = models.CharField(max_length=160, blank=True, default="")
    description = models.TextField(blank=True, default="")
    description_ar = models.TextField(blank=True, default="")
    kind = models.CharField(max_length=10, choices=KINDS, default="plan")
    badge = models.CharField(max_length=40, blank=True, default="")
    sort_order = models.PositiveIntegerField(default=0)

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
            name_ar=self.name_ar,
            description=self.description,
            description_ar=self.description_ar,
            kind=self.kind,
            badge=self.badge,
            sort_order=self.sort_order,
            status="draft",
            legacy_plan=self.legacy_plan,
        )
        PackageFeature.objects.bulk_create(
            PackageFeature(package=copy, feature_id=pf.feature_id, value=pf.value)
            for pf in self.features.all()
        )
        # P13C T9: prices are copied too, so a draft starts equal to what it was cloned from.
        PackagePrice.objects.bulk_create(
            PackagePrice(
                package=copy,
                interval=pp.interval,
                amount_minor=pp.amount_minor,
                student_amount_minor=pp.student_amount_minor,
                valid_from=pp.valid_from,
            )
            for pp in self.prices.all()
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


class PackagePrice(TimeStampedModel):
    """P13C T2: price of one package version for one interval, in EGP minor units (piastres).

    No float. Frozen once the package is active. A later `valid_from` schedules a change.
    No prices are seeded: values are the owner's decision.
    """

    INTERVALS = [
        ("monthly", "Monthly"),
        ("quarterly", "Quarterly"),
        ("annual", "Annual"),
        ("one_time", "One time"),
    ]

    package = models.ForeignKey(Package, on_delete=models.CASCADE, related_name="prices")
    interval = models.CharField(max_length=10, choices=INTERVALS)
    amount_minor = models.PositiveIntegerField()
    student_amount_minor = models.PositiveIntegerField(null=True, blank=True)
    valid_from = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["package_id", "interval", "-valid_from"]
        constraints = [
            models.UniqueConstraint(fields=["package", "interval", "valid_from"], name="billing_packageprice_uniq"),
            models.CheckConstraint(
                condition=models.Q(student_amount_minor__isnull=True)
                | models.Q(student_amount_minor__lte=models.F("amount_minor")),
                name="billing_packageprice_student_lte_amount",
            ),
        ]

    def __str__(self):
        return f"{self.package} {self.interval} {self.amount_minor} from {self.valid_from:%Y-%m-%d}"

    def _check_package_and_amounts(self):
        package = Package.objects.filter(pk=self.package_id).values("status", "kind").first()
        if package is None:
            return
        # Check the stored package status, not an in-memory copy.
        if package["status"] == "active":
            raise ValidationError("This package is active. Create a new version and edit that instead.")
        is_free = package["kind"] == "free"
        for name in ("amount_minor", "student_amount_minor"):
            value = getattr(self, name)
            if value is None:
                continue
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValidationError({name: "Use a whole number of minor units."})
            if value < 0 or (value == 0 and not is_free):
                raise ValidationError({name: "The price must be above zero, unless the package is free."})
        if self.student_amount_minor is not None and self.amount_minor is not None:
            if self.student_amount_minor > self.amount_minor:
                raise ValidationError({"student_amount_minor": "The student price cannot be above the normal price."})

    def clean(self):
        super().clean()
        self._check_package_and_amounts()

    # shortcut: queryset update() and bulk_create() skip save(); upgrade with a DB trigger if a caller needs them.
    def save(self, *args, **kwargs):
        self._check_package_and_amounts()
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        package_status = Package.objects.filter(pk=self.package_id).values_list("status", flat=True).first()
        if package_status == "active":
            raise ValidationError("This package is active. Create a new version and edit that instead.")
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


class PendingCertificate(TimeStampedModel):
    """A certificate a learner is owed but the plan did not allow at completion time (P13B-S2-T06).

    One row per learner and course. Written when the issue check denies; resolved (certificate issued)
    when a grant, override or subscription later gives the entitlement, or by issue_pending_certificates.
    """

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="pending_certificates")
    course = models.ForeignKey("courses.Course", on_delete=models.CASCADE, related_name="pending_certificates")
    reason = models.CharField(max_length=40)  # feature_locked | entitlement_exceeded
    denied_at = models.DateTimeField(default=timezone.now)
    resolved_at = models.DateTimeField(null=True, blank=True)
    certificate = models.ForeignKey(
        "courses.Certificate", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )

    class Meta:
        ordering = ["-id"]
        constraints = [
            models.UniqueConstraint(fields=["user", "course"], name="billing_pendingcert_uniq"),
        ]
        indexes = [models.Index(fields=["resolved_at"])]

    def __str__(self):
        return f"{self.user_id} / {self.course_id} ({'resolved' if self.resolved_at else 'pending'})"
