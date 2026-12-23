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

import logging
from decimal import Decimal
from django.db import models
from django.db.models.functions import Upper
from django.conf import settings
from django.utils import timezone
from api.core.models import TimeStampedModel


CURRENCY_CHOICES = [("EGP", "Egyptian Pound"), ("USD", "US Dollar")]

ITEM_TYPE_CHOICES = [
    ("course", "Course"),
    ("bundle", "Course Bundle"),
    ("bundle_v2", "Bundle (v2)"),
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
    # ADR-P07-003: orders for bundles.Bundle. Only its courses are granted
    # until P13B (simulations and journeys are not).
    bundle_v2 = models.ForeignKey(
        "bundles.Bundle",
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
    # P07 T11: set only while ORDER_EXPIRY_ENABLED; the price is held until then.
    price_locked_until = models.DateTimeField(null=True, blank=True)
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
        constraints = [
            models.UniqueConstraint(
                fields=["reference"],
                condition=~models.Q(reference=""),
                name="payments_order_reference_unique_nonempty",
            ),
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

        # ADR-P07-002: with ORDER_REF_V2 on, new orders get E-YYYY-XXXXXXXX
        # before the first save. Old rows keep their reference.
        if not self.reference and not self.pk and getattr(dj_settings, "ORDER_REF_V2", False):
            from .references import new_order_reference

            self.reference = new_order_reference(
                self.platform_code, lambda r: Order.objects.filter(reference=r).exists()
            )

        super().save(*args, **kwargs)

        # Human-readable reference depends on the PK, so set it just after the
        # first save (one extra lightweight UPDATE, only when missing).
        if not self.reference and self.pk:
            self.reference = f"{self.platform_code}-PAY-{self.pk:08d}"
            super().save(update_fields=["reference"])

    # ── helpers ──────────────────────────────────────────────────────────

    @property
    def item(self):
        if self.item_type == "course":
            return self.course
        return self.bundle_v2 if self.item_type == "bundle_v2" else self.bundle

    @property
    def item_label(self):
        item = self.item
        return getattr(item, "title", None) or f"{self.item_type} #{self.pk}"

    def mark_paid(self, provider_reference: str = "", when=None):
        """
        Transition the order to `paid` and grant entitlement exactly once.
        Idempotent: safe to call from a webhook that may fire more than once.
        """
        from django.db import transaction
        from django.utils import timezone
        from api.bundles.redemption import PromotionRefused, redeem_for_order

        if self.status == "paid" and self.entitlement_granted:
            return  # already settled — no double grant

        if self.status == "expired":
            # Money arrived after the price lock ended. No silent access and no lost
            # payment: the order stays expired, one pending Refund queues it for staff.
            self._flag_paid_after_expiry(provider_reference)
            return

        # The paid state and the promotion count change in ONE transaction. The
        # order row is locked first so two deliveries of the same event cannot
        # both count. If the promo code is used up, nothing is saved as paid.
        try:
            with transaction.atomic():
                # One payment per buyer at a time (RQ-009 fix r1): first-purchase promo codes read
                # the buyer's other paid orders, so every payment takes this lock first, promo or not.
                # Lock order everywhere: user row, then order row, then promo rows.
                from django.contrib.auth import get_user_model
                get_user_model()._default_manager.select_for_update().filter(pk=self.user_id).first()
                Order.objects.select_for_update().get(pk=self.pk)
                self.status = "paid"
                self.paid_at = when or timezone.now()
                if provider_reference:
                    self.provider_reference = provider_reference
                self.save(update_fields=["status", "paid_at", "provider_reference", "updated_at"])
                redeem_for_order(self)
                if (self.metadata or {}).get("promo_code_id"):
                    from .promo import redeem as promo_redeem
                    promo_redeem(self)  # v2 engine; PromoRefused is a PromotionRefused
        except PromotionRefused as exc:
            # Refusal state and the pending Refund are saved together or not at all.
            with transaction.atomic():
                Order.objects.select_for_update().get(pk=self.pk)
                self.status = "failed"
                self.paid_at = None
                self.metadata = {**(self.metadata or {}), "refused_reason": str(exc)}
                self.save(update_fields=["status", "paid_at", "metadata", "updated_at"])
                self._queue_refund_for_refused_order(str(exc))
            raise

        from .funnel import record as funnel_record
        funnel_record("order_paid", self.user, order=self)  # no-op while PAYMENT_FUNNEL_ENABLED is off

        # Post the double-entry ledger lines (idempotent by order reference).
        try:
            from .ledger import LedgerService
            LedgerService.record_payment(self)
        except Exception:
            pass  # ledger must never block settlement

        try:
            from .receipts import issue_receipt
            issue_receipt(self, when=self.paid_at)  # no-op while RECEIPTS_ENABLED is off
        except Exception:
            logging.getLogger(__name__).error("receipt not issued for order %s", self.pk, exc_info=True)

        self.grant_entitlement()

    def _flag_paid_after_expiry(self, provider_reference: str = ""):
        """
        A payment landed on an expired order. Grants nothing. Records the event on the
        order, queues one pending Refund (reason paid_after_expiry) for staff review
        and writes one audit row. Idempotent: repeats change nothing.
        shortcut: staff refund or re-open by hand; no auto-fulfil at the new price.
        """
        from django.db import transaction

        with transaction.atomic():
            locked = Order.objects.select_for_update().get(pk=self.pk)
            if locked.status != "expired":
                return
            refund, created = Refund.objects.get_or_create(
                order=locked,
                reason="paid_after_expiry",
                defaults={
                    "amount_minor": locked.amount_minor,
                    "currency": locked.currency,
                    "status": "requested",
                    "admin_notes": "Payment arrived after the order expired. No access was granted.",
                },
            )
            if not created:
                return
            meta = dict(locked.metadata or {})
            meta["paid_after_expiry"] = {"provider_reference": provider_reference or locked.provider_reference}
            locked.metadata = meta
            locked.save(update_fields=["metadata", "updated_at"])
            self.metadata = meta
            from api.core.models import AdminAuditLog
            AdminAuditLog.objects.create(
                user=None,
                action="paid_after_expiry",
                model_name="Order",
                object_id=str(locked.pk),
                object_repr=f"Order {locked.pk}",
                changes={"refund_id": refund.pk, "amount_minor": locked.amount_minor,
                         "currency": locked.currency},
                reason="Provider payment arrived for an expired order; refund queued for staff.",
            )
        logging.getLogger(__name__).error(
            "Payment on expired order: order_id=%s refund_id=%s amount_minor=%s currency=%s. "
            "No access granted; staff must review the pending refund.",
            self.pk, refund.pk, locked.amount_minor, locked.currency,
        )

    def _queue_refund_for_refused_order(self, reason: str):
        """
        A payment arrived for an order the promotion rules refuse (code used up).
        Succeeded transactions are marked failed (no money-in without a paid order)
        and one pending Refund for the full amount is queued for finance. No call
        is made to any provider here. Idempotent for repeated deliveries.
        """
        import logging
        self.transactions.filter(status="succeeded").update(status="failed")
        if self.amount_minor <= 0:
            return  # free order: no money came in, so no zero-amount Refund
        # Caller holds the order row lock, so this look-up-or-create cannot race:
        # a Refund for this order and reason that already exists is reused.
        refund, created = Refund.objects.get_or_create(
            order=self,
            reason="promotion_refused",
            defaults={
                "amount_minor": self.amount_minor,
                "currency": self.currency,
                "status": "requested",
                "admin_notes": reason[:500],
            },
        )
        if created:
            logging.getLogger(__name__).error(
                "Paid order refused (promotion): order_id=%s refund_id=%s amount_minor=%s "
                "currency=%s. Pending refund created; finance must return the money.",
                self.pk, refund.pk, self.amount_minor, self.currency,
            )

    def grant_entitlement(self):
        """
        Give the buyer access to what they paid for.
        - course: create the CourseEnrollment
        - bundle: enroll in every course in the bundle
        Idempotent via get_or_create + the entitlement_granted flag.
        """
        if self.entitlement_granted:
            return

        from api.courses.models import Course, CourseEnrollment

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

        elif self.item_type == "bundle_v2":
            # Grant from the course ids saved at checkout, not from the live
            # bundle (it may have been edited or deleted since). Courses only.
            # shortcut: simulations and journeys wait for P13B.
            ids = (self.metadata or {}).get("bundle_v2_course_ids") or []
            courses = list(Course.objects.filter(pk__in=ids))
            if not courses:
                # Nothing to give: do not mark the order as granted.
                logging.getLogger(__name__).error("Order %s (bundle_v2): no saved courses to grant", self.pk)
                return
            if len(courses) < len(set(ids)):
                logging.getLogger(__name__).warning("Order %s (bundle_v2): some saved courses no longer exist", self.pk)
            for course in courses:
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
            logging.getLogger(__name__).debug("ignored error", exc_info=True)  # EDU-SEC-11: was a silent pass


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


# ── Refunds ───────────────────────────────────────────────────────────────────

REFUND_STATUS_CHOICES = [
    ("requested", "Requested"),      # user/admin asked for a refund
    ("approved", "Approved"),        # eligibility + authorization passed
    ("rejected", "Rejected"),        # declined
    ("processing", "Processing"),    # sent to provider
    ("completed", "Completed"),      # provider confirmed money returned
    ("failed", "Failed"),            # provider refund failed
]


class Refund(TimeStampedModel):
    """
    A refund against a paid Order. Supports full + partial + multiple attempts.
    Status is a state machine (not a boolean). Money movement is recorded in the
    ledger (reversing entries) only when the refund reaches `completed`.
    """

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="refunds")

    amount_minor = models.BigIntegerField(help_text="Refund amount in minor units.")
    currency = models.CharField(max_length=3, default="EGP")

    status = models.CharField(max_length=20, choices=REFUND_STATUS_CHOICES, default="requested", db_index=True)
    reason = models.CharField(max_length=255, blank=True)
    admin_notes = models.TextField(blank=True)

    # Platform-namespaced human reference, e.g. 'E-REF-00000001'.
    reference = models.CharField(max_length=40, blank=True, db_index=True)
    provider_refund_id = models.CharField(max_length=255, blank=True)

    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="requested_refunds",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="approved_refunds",
    )

    # Append-only status history: [{status, at, by, note}]
    status_history = models.JSONField(default=list, blank=True)

    class Meta:
        verbose_name = "Refund"
        verbose_name_plural = "Refunds"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["order", "status"])]

    def __str__(self):
        return f"Refund {self.reference or self.pk} — order #{self.order_id} ({self.status})"

    def save(self, *args, **kwargs):
        from django.conf import settings as dj_settings
        if not self.currency:
            self.currency = self.order.currency if self.order_id else "EGP"
        super().save(*args, **kwargs)
        if not self.reference and self.pk:
            code = getattr(dj_settings, "PLATFORM_CODE", "E")
            self.reference = f"{code}-REF-{self.pk:08d}"
            super().save(update_fields=["reference"])

    # ── state transitions ─────────────────────────────────────────────────
    def _log(self, status, by=None, note=""):
        from django.utils import timezone
        self.status_history.append({
            "status": status,
            "at": timezone.now().isoformat(),
            "by": getattr(by, "email", None),
            "note": note,
        })

    @property
    def already_refunded_minor(self):
        """Sum of completed refunds on this order (for partial-refund guards)."""
        return (
            Refund.objects.filter(order=self.order, status="completed")
            .exclude(pk=self.pk)
            .aggregate(models.Sum("amount_minor"))["amount_minor__sum"] or 0
        )

    def is_eligible(self):
        """
        Eligibility check. Business windows/rules are REQUIRES BUSINESS/LEGAL
        CONFIGURATION; here we enforce only the hard technical invariants:
          - order must be paid (or failed because its promotion code ran out)
          - amount must be positive and not exceed the remaining refundable amount
        """
        # An order refused because its promotion code ran out is `failed`, but the
        # customer was charged, so finance must be able to return the money.
        refused_charge = self.order.status == "failed" and self.reason == "promotion_refused"
        if self.order.status not in ("paid", "partially_refunded") and not refused_charge:
            return False, "Order is not in a refundable state."
        if self.amount_minor <= 0:
            return False, "Refund amount must be positive."
        remaining = self.order.amount_minor - self.already_refunded_minor
        if self.amount_minor > remaining:
            return False, "Refund exceeds the remaining refundable amount."
        return True, ""

    def mark_completed(self, provider_refund_id="", by=None):
        """Finalize a refund: post reversing ledger entries + update order status."""
        from django.utils import timezone
        if self.status == "completed":
            return
        self.status = "completed"
        if provider_refund_id:
            self.provider_refund_id = provider_refund_id
        self._log("completed", by)
        self.save(update_fields=["status", "provider_refund_id", "status_history", "updated_at"])

        # Reversing ledger entries (idempotent by refund reference).
        try:
            from .ledger import LedgerService
            if self.reason == "promotion_refused":
                # The refused order never posted its payment; post it first so the
                # refund reverses a real entry (idempotent by order reference).
                LedgerService.record_payment(self.order)
            LedgerService.record_refund(self.order, self.amount_minor, self.reference)
        except Exception:
            # EDU-SEC-11: a missing money record must be seen and fixed by hand, so this logs at error.
            # The refund itself still completes (the provider has already paid it back).
            logging.getLogger(__name__).error(
                "refund %s completed but its ledger entries were not posted (order %s); post them by hand",
                self.reference or self.pk, self.order_id, exc_info=True,
            )

        # Update the order's status (full vs partial).
        total_refunded = self.already_refunded_minor + self.amount_minor
        self.order.status = "refunded" if total_refunded >= self.order.amount_minor else "partially_refunded"
        self.order.save(update_fields=["status", "updated_at"])

        try:
            from .receipts import issue_credit_note
            issue_credit_note(self)  # no-op while RECEIPTS_ENABLED is off
        except Exception:
            logging.getLogger(__name__).error("credit note not issued for refund %s", self.pk, exc_info=True)

        # A fully refunded order gives its promotion use back (partial refunds keep it).
        if self.order.status == "refunded":
            from api.bundles.redemption import reverse_for_order
            reverse_for_order(self.order)
            if (self.order.metadata or {}).get("promo_code_id"):
                from .promo import reverse as promo_reverse
                promo_reverse(self.order)

        # Announce for notifications/analytics (best-effort).
        try:
            from api.core.engines.event_bus import EventBus
            EventBus.emit(
                "payment.refunded",
                event_type="payment.refunded",
                user=self.order.user,
                order=self.order,
                refund=self,
                amount_minor=self.amount_minor,
                currency=self.currency,
            )
        except Exception:
            logging.getLogger(__name__).debug("ignored error", exc_info=True)  # EDU-SEC-11: was a silent pass


# ── Receipts and credit notes (ADR-P07-006) ──────────────────────────────────

class PaymentFunnelEvent(models.Model):
    """
    One step of the purchase path (P07-S2-T14), written only while PAYMENT_FUNNEL_ENABLED
    is on. Ids and money numbers only, no free text. Order stages are unique per order,
    so a repeated webhook or retry cannot count a step twice.
    """

    STAGES = [
        ("pricing_viewed", "Pricing viewed"),
        ("checkout_started", "Checkout started"),
        ("promo_applied", "Promo applied"),
        ("order_paid", "Order paid"),
        ("receipt_issued", "Receipt issued"),
    ]

    stage = models.CharField(max_length=20, choices=STAGES)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="payment_funnel_events")
    order = models.ForeignKey(
        Order, on_delete=models.SET_NULL, null=True, blank=True, related_name="funnel_events")
    item_type = models.CharField(max_length=10, blank=True)
    item_id = models.CharField(max_length=20, blank=True)
    amount_minor = models.BigIntegerField(default=0)
    currency = models.CharField(max_length=3, default="EGP")
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["stage", "created_at"], name="pfe_stage_created_idx")]
        constraints = [
            models.UniqueConstraint(
                fields=["order", "stage"], condition=models.Q(order__isnull=False),
                name="payments_funnel_one_stage_per_order"),
        ]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValueError("A funnel event cannot be changed.")
        super().save(*args, **kwargs)


class ReceiptCounter(models.Model):
    """Last number used for one (kind, year). Only ever goes up, so a number is never reused."""
    kind = models.CharField(max_length=12)
    year = models.PositiveSmallIntegerField()
    last_seq = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["kind", "year"], name="payments_receiptcounter_kind_year_uniq")]


class Receipt(models.Model):
    """
    Append-only receipt (kind 'receipt') or credit note (kind 'credit_note').
    A credit note points at the receipt it reverses. Number, amount, order and
    links cannot change after the first save, and a row cannot be deleted one by one.
    """
    KIND_CHOICES = [("receipt", "Receipt"), ("credit_note", "Credit note")]
    FROZEN = ("number", "kind", "order_id", "refund_id", "original_id", "amount_minor", "currency", "year", "seq")

    number = models.CharField(max_length=32, unique=True)
    kind = models.CharField(max_length=12, choices=KIND_CHOICES, default="receipt")
    year = models.PositiveSmallIntegerField()
    seq = models.PositiveIntegerField()
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="receipts")
    refund = models.ForeignKey(Refund, on_delete=models.PROTECT, null=True, blank=True, related_name="credit_notes")
    original = models.ForeignKey(
        "self", on_delete=models.PROTECT, null=True, blank=True, related_name="credit_notes")
    amount_minor = models.BigIntegerField()
    currency = models.CharField(max_length=3, default="EGP")
    issued_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(
                fields=["order"], condition=models.Q(kind="receipt"),
                name="payments_receipt_one_per_order"),
            models.UniqueConstraint(
                fields=["refund"], condition=models.Q(kind="credit_note"),
                name="payments_receipt_one_credit_note_per_refund"),
        ]

    def __str__(self):
        return self.number

    def save(self, *args, **kwargs):
        if self.pk:
            old = Receipt.objects.filter(pk=self.pk).values(*self.FROZEN).first()
            if old is not None and any(old[f] != getattr(self, f) for f in self.FROZEN):
                raise ValueError("A receipt cannot be changed after it is issued.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("A receipt cannot be deleted.")


# ── Promo engine v2 (ADR-P07-001) ─────────────────────────────────────────────

class PromoCode(TimeStampedModel):
    """A discount code owned by the v2 engine. Old codes stay in bundles.BundlePromotion."""

    DISCOUNT_TYPES = [("percent", "Percent"), ("fixed", "Fixed amount")]

    # Stored upper-cased and trimmed (save and clean). Unique on Upper(code) below.
    code = models.CharField(max_length=50)
    discount_type = models.CharField(max_length=10, choices=DISCOUNT_TYPES, default="percent")
    discount_value = models.DecimalField(max_digits=8, decimal_places=2)
    currency = models.CharField(max_length=3, default="EGP")
    min_order_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    max_uses = models.PositiveIntegerField(null=True, blank=True, help_text="Empty = unlimited")
    uses_count = models.PositiveIntegerField(default=0)
    per_user_limit = models.PositiveIntegerField(default=1)
    starts_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    # P24-A4-T2: hidden codes still work when typed; they are only left out of the default admin list.
    hidden = models.BooleanField(default=False)
    # Soft delete: a deleted code never validates, and its row and redemptions stay for audit.
    deleted_at = models.DateTimeField(null=True, blank=True)
    # P24-A4-T3: scope. Empty scope_item_ids = any item. Otherwise only these items of scope_item_type.
    SCOPE_TYPES = [("course", "Course"), ("bundle", "Bundle"), ("bundle_v2", "Bundle v2")]
    scope_item_type = models.CharField(max_length=16, blank=True, default="", choices=SCOPE_TYPES)
    scope_item_ids = models.JSONField(default=list, blank=True)
    first_purchase_only = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Promo code"
        verbose_name_plural = "Promo codes"
        constraints = [
            models.UniqueConstraint(Upper("code"), name="payments_promocode_code_upper_uniq"),
            models.CheckConstraint(
                condition=(
                    models.Q(discount_type="percent", discount_value__gte=0, discount_value__lte=100)
                    | models.Q(discount_type="fixed", discount_value__gt=0)
                ),
                name="payments_promocode_discount_valid",
            ),
        ]

    def __str__(self):
        return self.code

    @staticmethod
    def normalize(code):
        return (code or "").strip().upper()

    def clean(self):
        from django.core.exceptions import ValidationError
        self.code = self.normalize(self.code)
        if not self.code:
            raise ValidationError({"code": "Code cannot be empty."})
        value = self.discount_value
        if value is not None:
            if self.discount_type == "percent" and not (0 <= value <= 100):
                raise ValidationError({"discount_value": "A percent discount must be between 0 and 100."})
            if self.discount_type == "fixed" and value <= 0:
                raise ValidationError({"discount_value": "A fixed discount must be above 0."})

    def save(self, *args, **kwargs):
        self.code = self.normalize(self.code)
        super().save(*args, **kwargs)

    def is_valid(self, now=None):
        now = now or timezone.now()
        if not self.is_active or self.deleted_at is not None:
            return False
        if self.starts_at and now < self.starts_at:
            return False
        if self.expires_at and now >= self.expires_at:
            return False
        if self.max_uses is not None and self.uses_count >= self.max_uses:
            return False
        return True


class PromoRedemption(TimeStampedModel):
    """One use of a PromoCode by one order. held -> redeemed -> reversed, or held -> released."""

    STATUS_CHOICES = [
        ("held", "Held"),
        ("redeemed", "Redeemed"),
        ("released", "Released"),
        ("reversed", "Reversed"),
    ]

    promo = models.ForeignKey(PromoCode, on_delete=models.PROTECT, related_name="redemptions")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="promo_redemptions")
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="promo_redemption")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="held")
    hold_expires_at = models.DateTimeField(null=True, blank=True)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    class Meta:
        indexes = [models.Index(fields=["promo", "user", "status"])]


# ── Reconciliation ────────────────────────────────────────────────────────────

class ReconciliationRecord(TimeStampedModel):
    """
    One imported provider/bank line matched (or not) against internal records.
    Discrepancies are surfaced to admins; resolution is done via compensating
    ledger entries, never by silently mutating existing ledger rows.
    """

    STATUS = [
        ("matched", "Matched"),
        ("unmatched", "Unmatched"),
        ("discrepancy", "Discrepancy"),
        ("resolved", "Resolved"),
    ]
    DISCREPANCY_KINDS = [
        ("", "—"),
        ("missing_internal", "Missing internal transaction"),
        ("missing_provider", "Missing provider transaction"),
        ("amount_mismatch", "Amount mismatch"),
        ("currency_mismatch", "Currency mismatch"),
        ("duplicate", "Duplicate"),
        ("refund_mismatch", "Refund mismatch"),
        ("settlement_mismatch", "Settlement mismatch"),
        ("unknown", "Unknown transaction"),
    ]

    provider = models.CharField(max_length=20)
    provider_reference = models.CharField(max_length=255, blank=True, db_index=True)
    provider_amount_minor = models.BigIntegerField(default=0)
    currency = models.CharField(max_length=3, default="EGP")

    order = models.ForeignKey(
        Order, on_delete=models.SET_NULL, null=True, blank=True, related_name="reconciliations",
    )
    status = models.CharField(max_length=20, choices=STATUS, default="unmatched", db_index=True)
    discrepancy_kind = models.CharField(max_length=30, choices=DISCREPANCY_KINDS, blank=True, default="")
    notes = models.TextField(blank=True)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="resolved_reconciliations",
    )
    # The raw imported row, for audit.
    raw = models.JSONField(default=dict, blank=True)

    class Meta:
        verbose_name = "Reconciliation Record"
        verbose_name_plural = "Reconciliation Records"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["provider", "status"])]

    def __str__(self):
        return f"Recon {self.provider}:{self.provider_reference} ({self.status})"


# ── Billing / Subscriptions (minimal; NOT Kill Bill) ──────────────────────────

class Plan(TimeStampedModel):
    """A subscription plan. Prices are in integer minor units (EGP base)."""

    INTERVALS = [("monthly", "Monthly"), ("annual", "Annual")]

    code = models.SlugField(unique=True)
    name = models.CharField(max_length=120)
    name_ar = models.CharField(max_length=120, blank=True)
    description = models.TextField(blank=True)
    description_ar = models.TextField(blank=True)

    price_minor = models.BigIntegerField(default=0)
    currency = models.CharField(max_length=3, default="EGP")
    interval = models.CharField(max_length=10, choices=INTERVALS, default="monthly")
    trial_days = models.PositiveSmallIntegerField(default=0)
    grace_days = models.PositiveSmallIntegerField(default=3)

    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Plan"
        verbose_name_plural = "Plans"
        ordering = ["price_minor"]

    def __str__(self):
        return f"{self.name} ({self.interval})"


class Subscription(TimeStampedModel):
    """A user's subscription to a Plan. Minimal lifecycle: no proration yet."""

    STATUS = [
        ("trialing", "Trialing"),
        ("active", "Active"),
        ("past_due", "Past Due"),
        ("grace", "Grace Period"),
        ("cancelled", "Cancelled"),
        ("expired", "Expired"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="subscriptions",
    )
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name="subscriptions")
    status = models.CharField(max_length=12, choices=STATUS, default="active", db_index=True)

    current_period_start = models.DateTimeField(null=True, blank=True)
    current_period_end = models.DateTimeField(null=True, blank=True)
    cancel_at_period_end = models.BooleanField(default=False)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    # Latest order that paid for the current period (audit link).
    last_order = models.ForeignKey(
        Order, on_delete=models.SET_NULL, null=True, blank=True, related_name="subscriptions",
    )

    class Meta:
        verbose_name = "Subscription"
        verbose_name_plural = "Subscriptions"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "status"])]

    def __str__(self):
        return f"{self.user} → {self.plan.code} ({self.status})"

    @property
    def is_current(self) -> bool:
        from django.utils import timezone
        if self.status in ("cancelled", "expired"):
            return False
        if self.current_period_end and self.current_period_end < timezone.now():
            return self.status == "grace"
        return self.status in ("active", "trialing", "grace")


# ── Financial RBAC permission anchor ──────────────────────────────────────────

class FinancePermission(models.Model):
    """
    A permission-only anchor (no rows ever created). Its Meta.permissions
    declares the granular finance capabilities so they appear in the Django
    admin permission picker and can be granted per-admin or per-group.
    """

    class Meta:
        managed = False  # no DB table — permissions only
        default_permissions = ()
        permissions = [
            ("payment_view", "Can view payments & financial data"),
            ("payment_refund", "Can request refunds"),
            ("refund_approve", "Can approve/reject refunds"),
            ("pricing_edit", "Can edit pricing"),
            ("currency_manage", "Can manage currencies"),
            ("subscription_manage", "Can manage subscriptions"),
            ("financial_export", "Can export financial data"),
            ("reconciliation_manage", "Can manage reconciliation"),
            ("legal_publish", "Can publish legal policies"),
            ("privacy_handle", "Can handle privacy requests"),
        ]

    def __str__(self):
        return "Finance permissions"


# ── FX / exchange rates (DISPLAY-ONLY; never changes stored/settled money) ─────

FX_RATE_SOURCES = [
    ("manual", "Manual / Admin-entered"),
    ("external", "External provider"),
    ("fallback", "Fallback (base)"),
]


class ExchangeRate(models.Model):
    """
    A display-only exchange rate FROM the canonical base currency (EGP) TO a
    quote currency. `rate` means: 1 unit of base (EGP) = `rate` units of
    quote_currency.

    This NEVER changes how money is stored or settled — orders, ledger, refunds
    all stay in EGP (base). This table only powers the display-currency layer
    (see api/payments/fx.py). Admin-managed rows (source='manual') work today
    with no external credentials.
    """

    # The quote currency this rate converts the EGP base INTO (e.g. 'USD').
    quote_currency = models.CharField(max_length=3, db_index=True)
    # 1 EGP = `rate` quote_currency. High precision; never a float.
    rate = models.DecimalField(max_digits=20, decimal_places=8)
    source = models.CharField(max_length=12, choices=FX_RATE_SOURCES, default="manual")
    # When this rate was fetched/entered (drives staleness).
    fetched_at = models.DateTimeField(default=timezone.now)
    is_active = models.BooleanField(default=True, db_index=True)
    note = models.CharField(max_length=255, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Exchange Rate"
        verbose_name_plural = "Exchange Rates"
        ordering = ["quote_currency", "-fetched_at"]
        indexes = [models.Index(fields=["quote_currency", "is_active", "-fetched_at"])]

    def __str__(self):
        return f"1 EGP = {self.rate} {self.quote_currency} ({self.source})"

    def is_stale(self, stale_hours: int | None = None) -> bool:
        """True if this rate is older than the configured staleness window."""
        from django.conf import settings as dj_settings
        from datetime import timedelta
        if stale_hours is None:
            stale_hours = getattr(dj_settings, "FX_RATE_STALE_HOURS", 48)
        return (timezone.now() - self.fetched_at) > timedelta(hours=stale_hours)


# ── Pricing settings (single row) ─────────────────────────────────────────────

class PricingSettings(models.Model):
    """
    The ONE place platform-wide pricing knobs live (singleton, pk=1).

    usd_surcharge
        A fixed amount in USD added to EVERY converted (non-EGP) course price:
        it is converted into the target currency with the current rates and
        added once, before rounding up (see api/payments/pricing.py
        `convert_course_price`). It never touches the stored EGP base price and
        is not added to the EGP price, which stays the charged amount.

    Read through `PricingSettings.load()`; edit in the admin pricing dashboard
    (/admin/pricing -> Exchange rates) or Django admin. Every change clears the
    price caches so all courses and currencies pick it up immediately.
    """

    usd_surcharge = models.DecimalField(
        max_digits=8, decimal_places=2, default=Decimal("0"),
        help_text="Fixed USD amount added to every converted (non-EGP) course price.",
    )
    enforce_price_points = models.BooleanField(
        default=False,
        help_text=(
            "OFF (default): any whole EGP price is accepted and price points are "
            "guidance only (warnings). ON: only the approved price points are allowed."
        ),
    )
    promo_field_visible = models.BooleanField(
        default=True,
        help_text=(
            "ON (default): the checkout shows the promo code field (when the promo engine "
            "is on). OFF: hidden everywhere unless a PromoFieldOverride shows it for one item."
        ),
    )
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+",
    )

    class Meta:
        verbose_name = "Pricing settings"
        verbose_name_plural = "Pricing settings"

    def __str__(self):
        return f"Pricing settings (USD surcharge {self.usd_surcharge})"

    def save(self, *args, **kwargs):
        self.pk = 1  # singleton
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):  # the settings row is never deleted
        return None

    @classmethod
    def load(cls) -> "PricingSettings":
        default = Decimal(str(getattr(settings, "PRICING_USD_SURCHARGE_DEFAULT", "0") or "0"))
        obj, _ = cls.objects.get_or_create(pk=1, defaults={"usd_surcharge": default})
        return obj


PRICED_ITEM_TYPES = (("course", "Course"), ("bundle", "Bundle"), ("package", "Package"))


class PromoFieldOverride(models.Model):
    """
    Per-item answer to "show the promo field at checkout?". It beats
    PricingSettings.promo_field_visible, so "hidden globally, shown for one
    product" (or the reverse) works. No row for an item = follow the global switch.
    """

    item_type = models.CharField(max_length=16, choices=PRICED_ITEM_TYPES)
    item_id = models.PositiveIntegerField()
    visible = models.BooleanField()
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["item_type", "item_id"], name="uniq_promo_field_override_item"),
        ]

    def __str__(self):
        return f"{self.item_type}:{self.item_id} promo field {'shown' if self.visible else 'hidden'}"


class PriceChange(models.Model):
    """
    Append-only history of admin price changes (who, what, when, why). Orders
    keep their own amount snapshot, so a change here never reprices a paid order.
    """

    item_type = models.CharField(max_length=16, choices=PRICED_ITEM_TYPES)
    item_id = models.PositiveIntegerField()
    item_label = models.CharField(max_length=200, blank=True, default="")
    old_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    new_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+",
    )
    reason = models.CharField(max_length=255, blank=True, default="")
    at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-at", "-id"]
        indexes = [models.Index(fields=["item_type", "item_id", "-at"])]

    def __str__(self):
        return f"{self.item_type}:{self.item_id} {self.old_price} -> {self.new_price}"


# D5: partner attribution tables live in their own file; imported so Django registers them.
from .promo_attribution_models import OrderAttribution, PartnerPromoLink, PromoPartner  # noqa: E402,F401

# D6: partner rewards tables live in their own file; imported so Django registers them.
from .partner_rewards_models import PartnerReward, PartnerRewardAudit, PartnerVoucherCode  # noqa: E402,F401
