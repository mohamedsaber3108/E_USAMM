"""
Payments models — provider-agnostic order + transaction lifecycle.

Design:
  Order        one purchase intent for one item (course or bundle) by a user.
  Transaction  one attempt against a payment provider for an Order (a provider
               may create several: initial charge, retry, refund).

Entitlement (what the user actually gets) is NOT stored here — it is granted in
the existing platform models when an Order reaches `paid`:
  - course  -> api.courses.models.CourseEnrollment (get_or_create)
  - bundle  -> fan-out of CourseEnrollment for each course in the CourseBundle

This keeps payments decoupled: the provider adapter only has to move an Order
through its lifecycle; `Order.grant_entitlement()` does the rest.
"""

from decimal import Decimal
from django.db import models
from django.conf import settings
from api.core.models import TimeStampedModel


CURRENCY_CHOICES = [("EGP", "Egyptian Pound"), ("USD", "US Dollar")]

ITEM_TYPE_CHOICES = [
    ("course", "Course"),
    ("bundle", "Course Bundle"),
]

# Provider identifiers. `manual` is a real, usable gateway (admin/offline
# confirmation). The others are adapter slots — wiring lives in gateways.py.
PROVIDER_CHOICES = [
    ("manual", "Manual / Offline"),
    ("stripe", "Stripe"),
    ("paymob", "Paymob"),
    ("fawry", "Fawry"),
]

ORDER_STATUS_CHOICES = [
    ("pending", "Pending"),        # created, awaiting payment
    ("processing", "Processing"),  # provider checkout initiated
    ("paid", "Paid"),              # payment confirmed, entitlement granted
    ("failed", "Failed"),          # payment failed/declined
    ("cancelled", "Cancelled"),    # abandoned by user or admin
    ("refunded", "Refunded"),      # money returned
]

TRANSACTION_STATUS_CHOICES = [
    ("initiated", "Initiated"),
    ("succeeded", "Succeeded"),
    ("failed", "Failed"),
    ("refunded", "Refunded"),
]


class Order(TimeStampedModel):
    """A purchase intent for a single course or bundle."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="orders",
    )

    # Polymorphic-lite: item_type + one of the two FKs is set.
    item_type = models.CharField(max_length=10, choices=ITEM_TYPE_CHOICES)
    course = models.ForeignKey(
        "courses.Course",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
    )
    bundle = models.ForeignKey(
        "courses.CourseBundle",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
    )

    # Amount is snapshotted at order-creation time so later price changes
    # never alter a historical order.
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default="EGP")

    provider = models.CharField(max_length=20, choices=PROVIDER_CHOICES, default="manual")
    status = models.CharField(max_length=20, choices=ORDER_STATUS_CHOICES, default="pending", db_index=True)

    # Provider's own reference for this order/checkout session (idempotency).
    provider_reference = models.CharField(max_length=255, blank=True, db_index=True)

    paid_at = models.DateTimeField(null=True, blank=True)
    entitlement_granted = models.BooleanField(default=False)

    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        verbose_name = "Order"
        verbose_name_plural = "Orders"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "status"]),
            models.Index(fields=["provider", "provider_reference"]),
        ]

    def __str__(self):
        return f"Order #{self.pk} — {self.user} — {self.item_label} ({self.status})"

    # ── helpers ──────────────────────────────────────────────────────────

    @property
    def item(self):
        return self.course if self.item_type == "course" else self.bundle

    @property
    def item_label(self):
        item = self.item
        return getattr(item, "title", None) or f"{self.item_type} #{self.pk}"

    def mark_paid(self, provider_reference: str = "", when=None):
        """
        Transition the order to `paid` and grant entitlement exactly once.
        Idempotent: safe to call from a webhook that may fire more than once.
        """
        from django.utils import timezone

        if self.status == "paid" and self.entitlement_granted:
            return  # already settled — no double grant

        self.status = "paid"
        self.paid_at = when or timezone.now()
        if provider_reference:
            self.provider_reference = provider_reference
        self.save(update_fields=["status", "paid_at", "provider_reference", "updated_at"])

        self.grant_entitlement()

    def grant_entitlement(self):
        """
        Give the buyer access to what they paid for.
        - course: create the CourseEnrollment
        - bundle: enroll in every course in the bundle
        Idempotent via get_or_create + the entitlement_granted flag.
        """
        if self.entitlement_granted:
            return

        from api.courses.models import CourseEnrollment

        if self.item_type == "course" and self.course_id:
            CourseEnrollment.objects.get_or_create(
                user=self.user,
                course=self.course,
                defaults={"status": "active"},
            )
            self.course.enrollment_count = self.course.enrollments.count()
            self.course.save(update_fields=["enrollment_count"])

        elif self.item_type == "bundle" and self.bundle_id:
            for course in self.bundle.courses.all():
                CourseEnrollment.objects.get_or_create(
                    user=self.user,
                    course=course,
                    defaults={"status": "active"},
                )

        self.entitlement_granted = True
        self.save(update_fields=["entitlement_granted", "updated_at"])

        # Announce for analytics/notifications (best-effort, never blocks).
        try:
            from api.core.engines.event_bus import EventBus
            EventBus.emit(
                "order.paid",
                event_type="order.paid",
                user=self.user,
                order=self,
                item_type=self.item_type,
                amount=str(self.amount),
                currency=self.currency,
            )
        except Exception:
            pass


class Transaction(TimeStampedModel):
    """A single attempt against a provider for an Order."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="transactions")
    provider = models.CharField(max_length=20, choices=PROVIDER_CHOICES)
    provider_txn_id = models.CharField(max_length=255, blank=True, db_index=True)
    status = models.CharField(max_length=20, choices=TRANSACTION_STATUS_CHOICES, default="initiated")
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default="EGP")
    # Raw provider payload (webhook body, charge object) for audit/debugging.
    raw_response = models.JSONField(default=dict, blank=True)

    class Meta:
        verbose_name = "Transaction"
        verbose_name_plural = "Transactions"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Txn {self.provider_txn_id or self.pk} — order #{self.order_id} ({self.status})"
