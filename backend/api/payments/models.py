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
    ("created", "Created"),              # order row created, no checkout yet
    ("pending", "Pending"),              # created, awaiting payment
    ("authorized", "Authorized"),        # funds authorized, not yet captured
    ("requires_action", "Requires Action"),  # 3-D Secure / extra verification
    ("processing", "Processing"),        # provider checkout initiated
    ("paid", "Paid"),                    # payment confirmed, entitlement granted
    ("failed", "Failed"),                # payment failed/declined
    ("cancelled", "Cancelled"),          # abandoned by user or admin
    ("expired", "Expired"),              # checkout window elapsed
    ("partially_refunded", "Partially Refunded"),
    ("refunded", "Refunded"),            # money returned (full)
    ("disputed", "Disputed"),            # chargeback/dispute opened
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

    # Decimal-safe integer minor units (piastres/cents) — the authoritative
    # amount for financial math (see api/payments/money.py). Backfilled from
    # `amount` for existing rows; `amount` is kept for display/compat.
    amount_minor = models.BigIntegerField(default=0)
    # Base-currency snapshot for cross-currency reporting (EGP by default).
    base_amount_minor = models.BigIntegerField(default=0)
    base_currency = models.CharField(max_length=3, default="EGP")

    provider = models.CharField(max_length=20, choices=PROVIDER_CHOICES, default="manual")
    status = models.CharField(max_length=20, choices=ORDER_STATUS_CHOICES, default="pending", db_index=True)

    # Provider's own reference for this order/checkout session (idempotency).
    provider_reference = models.CharField(max_length=255, blank=True, db_index=True)

    # Platform-namespaced, human-readable reference (e.g. 'E-PAY-01HXYZ...').
    # The DB primary key stays the real id; this is for humans/support/receipts.
    platform_code = models.CharField(max_length=4, default="E", db_index=True)
    reference = models.CharField(max_length=40, blank=True, db_index=True)

    # Idempotency: a client-supplied key that makes a repeated checkout POST
    # (e.g. page refresh) return the same order instead of creating a duplicate.
    idempotency_key = models.CharField(max_length=80, blank=True, db_index=True)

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

    def save(self, *args, **kwargs):
        # Populate decimal-safe minor units + platform reference on first save.
        from django.conf import settings as dj_settings
        from .money import to_minor

        if not self.platform_code:
            self.platform_code = getattr(dj_settings, "PLATFORM_CODE", "E")
        # Keep amount_minor in sync with the snapshotted decimal amount.
        try:
            self.amount_minor = to_minor(self.amount or 0, self.currency)
        except Exception:
            self.amount_minor = int((self.amount or 0) * 100)
        if not self.base_currency:
            self.base_currency = getattr(dj_settings, "PLATFORM_BASE_CURRENCY", "EGP")
        # No FX conversion here (never silent): if the order currency IS the base
        # currency, the base amount equals the amount; otherwise leave 0 until an
        # explicit FX service sets it.
        if self.currency == self.base_currency:
            self.base_amount_minor = self.amount_minor

        super().save(*args, **kwargs)

        # Human-readable reference depends on the PK, so set it just after the
        # first save (one extra lightweight UPDATE, only when missing).
        if not self.reference and self.pk:
            self.reference = f"{self.platform_code}-PAY-{self.pk:08d}"
            super().save(update_fields=["reference"])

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

        # Post the double-entry ledger lines (idempotent by order reference).
        try:
            from .ledger import LedgerService
            LedgerService.record_payment(self)
        except Exception:
            pass  # ledger must never block settlement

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


# ── Webhook replay protection + idempotency ───────────────────────────────────

class WebhookEvent(TimeStampedModel):
    """
    A received provider webhook, deduplicated by (provider, event_id).

    Replay protection: a provider may deliver the same event more than once;
    we record each unique event_id and refuse to process a duplicate. The
    gateway is responsible for signature verification BEFORE a row is marked
    processed — `signature_valid` records that outcome for audit.
    """

    provider = models.CharField(max_length=20)
    event_id = models.CharField(max_length=255)
    signature_valid = models.BooleanField(default=False)
    processed = models.BooleanField(default=False)
    payload_hash = models.CharField(max_length=64, blank=True, help_text="SHA-256 of the raw body")
    order = models.ForeignKey(
        Order, on_delete=models.SET_NULL, null=True, blank=True, related_name="webhook_events",
    )

    class Meta:
        verbose_name = "Webhook Event"
        verbose_name_plural = "Webhook Events"
        ordering = ["-created_at"]
        unique_together = [["provider", "event_id"]]
        indexes = [models.Index(fields=["provider", "processed"])]

    def __str__(self):
        return f"{self.provider}:{self.event_id} ({'ok' if self.processed else 'pending'})"


# ── Internal double-entry ledger (financial source of truth) ──────────────────

LEDGER_ACCOUNTS = [
    ("cash", "Cash / Provider Settlement"),
    ("revenue", "Revenue"),
    ("refunds", "Refunds"),
    ("liability_unsettled", "Unsettled Liability"),
    ("adjustments", "Adjustments"),
]


class LedgerEntry(TimeStampedModel):
    """
    An immutable double-entry posting line. For every financial transaction the
    sum of debit lines equals the sum of credit lines (enforced by LedgerService,
    not by a single row). Corrections are made with NEW reversing entries —
    rows are never edited or deleted. Balances are DERIVED by summing entries,
    never stored as an editable column.
    """

    # Groups the lines of one logical transaction (e.g. one payment).
    transaction_ref = models.CharField(max_length=64, db_index=True)
    account = models.CharField(max_length=40, choices=LEDGER_ACCOUNTS)
    debit_minor = models.BigIntegerField(default=0)
    credit_minor = models.BigIntegerField(default=0)
    currency = models.CharField(max_length=3, default="EGP")
    platform_code = models.CharField(max_length=4, default="E", db_index=True)

    order = models.ForeignKey(
        Order, on_delete=models.SET_NULL, null=True, blank=True, related_name="ledger_entries",
    )
    # Free-form, non-sensitive context (never secrets/PAN).
    memo = models.CharField(max_length=255, blank=True)
    # Links a reversing entry back to the entry it compensates.
    reverses_ref = models.CharField(max_length=64, blank=True, db_index=True)

    class Meta:
        verbose_name = "Ledger Entry"
        verbose_name_plural = "Ledger Entries"
        ordering = ["-created_at", "id"]
        indexes = [
            models.Index(fields=["transaction_ref"]),
            models.Index(fields=["account", "platform_code"]),
        ]

    def __str__(self):
        side = f"DR {self.debit_minor}" if self.debit_minor else f"CR {self.credit_minor}"
        return f"[{self.transaction_ref}] {self.account} {side} {self.currency}"
