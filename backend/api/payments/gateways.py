"""
Payment gateway abstraction.

A gateway turns an Order into a checkout the user can pay, and interprets the
provider's callback/webhook to settle that Order. This module ships:

  - PaymentGateway         the interface every provider implements
  - ManualGateway          a real, usable gateway (admin/offline confirmation)
  - Stripe/Paymob/Fawry    stub adapters with the exact methods to fill in

To activate a real provider later, implement its `create_checkout` and
`handle_webhook` (the TODOs mark the only provider-specific work) and add its
secret keys to settings. No other part of the codebase needs to change —
Order.grant_entitlement() already handles access once an order is `paid`.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional

from django.conf import settings

logger = logging.getLogger(__name__)


@dataclass
class CheckoutSession:
    """What the frontend needs to complete a payment."""
    order_id: int
    provider: str
    # For redirect-based providers (Paymob/Fawry/Stripe Checkout): the URL to send the user to.
    redirect_url: Optional[str] = None
    # For client-side SDK providers (Stripe Elements): the client secret / token.
    client_secret: Optional[str] = None
    # Provider's reference for this checkout (stored on the Order).
    provider_reference: str = ""
    # Anything else the client needs (publishable key, iframe id, etc.).
    extra: Optional[dict] = None


@dataclass
class RefundResult:
    """Outcome of a provider refund request."""
    success: bool
    provider_refund_id: str = ""
    # True when the provider confirms the money is returned synchronously
    # (e.g. manual/offline). False means it will confirm later via webhook.
    completed: bool = False
    message: str = ""


class PaymentGateway:
    """Interface all providers implement."""

    provider_id: str = "base"

    def create_checkout(self, order) -> CheckoutSession:
        """Create a provider checkout for the given Order. Raise on failure."""
        raise NotImplementedError

    def verify_signature(self, raw_body: bytes, headers) -> bool:
        """
        Check the provider signature over the RAW request body. Return True only
        when the signature is valid. Raise NotImplementedError when the provider
        is not configured (the webhook then answers 501 and writes nothing).
        """
        raise NotImplementedError

    def event_id_from_signed_payload(self, raw_body: bytes) -> str:
        """
        Return the provider's unique event id read from the body that
        verify_signature() just accepted. Never read it from a request header.
        Return "" if the payload has none.
        """
        raise NotImplementedError

    def handle_webhook(self, request) -> Optional[int]:
        """
        Interpret a provider webhook whose signature was already verified. Return
        the Order id that was settled (paid/failed/refunded), or None if the
        event is irrelevant. Must be idempotent.
        """
        raise NotImplementedError

    def refund(self, order, amount_minor: int, reason: str = "") -> "RefundResult":
        """
        Request a refund (full or partial) from the provider.
        Return a RefundResult; raise NotImplementedError if the provider is a stub.
        Must not store or log raw card data.
        """
        raise NotImplementedError


class ManualGateway(PaymentGateway):
    """
    Offline / manual settlement. Usable today without any third-party account:
    the order is created as pending; an admin (or a trusted internal flow)
    confirms payment via the admin action or the /orders/<id>/confirm endpoint.
    Good for bank transfer, cash, or while a real provider is being set up.
    """

    provider_id = "manual"

    def create_checkout(self, order) -> CheckoutSession:
        # Nothing to redirect to — payment is settled out of band.
        return CheckoutSession(
            order_id=order.id,
            provider=self.provider_id,
            provider_reference=f"manual-{order.id}",
            extra={"instructions": "Awaiting manual/admin confirmation of payment."},
        )

    def handle_webhook(self, request):
        # Manual gateway has no webhook; settlement happens via the confirm action.
        return None

    def refund(self, order, amount_minor, reason=""):
        # Offline/manual refund — the money is returned out of band (bank
        # transfer/cash); the admin records it, so we confirm synchronously.
        return RefundResult(
            success=True,
            provider_refund_id=f"manual-refund-{order.id}",
            completed=True,
            message="Manual/offline refund recorded.",
        )


class StripeGateway(PaymentGateway):
    """
    Stripe adapter (global card payments).

    To activate:
      1. pip install stripe; set settings.STRIPE_SECRET_KEY / STRIPE_WEBHOOK_SECRET.
      2. create_checkout: create a Stripe Checkout Session (or PaymentIntent) for
         order.amount/currency, put order.id in metadata, return its url/client_secret.
      3. handle_webhook: verify signature with STRIPE_WEBHOOK_SECRET, on
         checkout.session.completed / payment_intent.succeeded resolve the order
         from metadata and return its id.
    """

    provider_id = "stripe"

    def create_checkout(self, order) -> CheckoutSession:
        raise NotImplementedError(
            "Stripe not configured. Implement StripeGateway.create_checkout and set "
            "STRIPE_SECRET_KEY in settings."
        )

    def handle_webhook(self, request):
        raise NotImplementedError(
            "Stripe not configured. Implement StripeGateway.handle_webhook and set "
            "STRIPE_WEBHOOK_SECRET in settings."
        )


class PaymobGateway(PaymentGateway):
    """
    Paymob adapter (Egypt / MENA cards + wallets).

    To activate:
      1. set settings.PAYMOB_API_KEY / PAYMOB_INTEGRATION_ID / PAYMOB_HMAC_SECRET.
      2. create_checkout: auth -> register order -> request payment key ->
         return the iframe URL (redirect_url) with order.id in merchant_order_id.
      3. handle_webhook: verify the HMAC, on a successful transaction resolve
         the order and return its id.
    """

    provider_id = "paymob"

    def create_checkout(self, order) -> CheckoutSession:
        raise NotImplementedError(
            "Paymob not configured. Implement PaymobGateway.create_checkout and set "
            "PAYMOB_API_KEY / PAYMOB_INTEGRATION_ID in settings."
        )

    def handle_webhook(self, request):
        raise NotImplementedError(
            "Paymob not configured. Implement PaymobGateway.handle_webhook and set "
            "PAYMOB_HMAC_SECRET in settings."
        )


class FawryGateway(PaymentGateway):
    """
    Fawry adapter (Egypt reference-code / retail payments).

    To activate:
      1. set settings.FAWRY_MERCHANT_CODE / FAWRY_SECURITY_KEY.
      2. create_checkout: build the charge request with the signature and
         return the hosted checkout URL (or reference code) with order.id.
      3. handle_webhook: verify the signature, on PAID status resolve the
         order and return its id.
    """

    provider_id = "fawry"

    def create_checkout(self, order) -> CheckoutSession:
        raise NotImplementedError(
            "Fawry not configured. Implement FawryGateway.create_checkout and set "
            "FAWRY_MERCHANT_CODE in settings."
        )

    def handle_webhook(self, request):
        raise NotImplementedError(
            "Fawry not configured. Implement FawryGateway.handle_webhook and set "
            "FAWRY_SECURITY_KEY in settings."
        )


class BankOfAlexandriaGateway(PaymentGateway):
    """
    Bank of Alexandria adapter (Egypt).

    Config-driven and NON-SPECULATIVE: the exact endpoints, request shape,
    signing scheme, 3-D Secure flow, webhook format, and refund/settlement APIs
    are AWAITING PROVIDER DOCUMENTATION. This adapter is the single integration
    point — when the bank supplies credentials + docs, implement the three
    methods below and set the BANK_OF_ALEXANDRIA_* settings. No other code in
    the platform changes (Order/mark_paid/ledger/refund already handle the rest).

    Required settings (env), all empty until provisioned:
      BANK_OF_ALEXANDRIA_MERCHANT_ID       — merchant/account identifier
      BANK_OF_ALEXANDRIA_API_KEY           — API credential (secret; AWS Secrets Manager in prod)
      BANK_OF_ALEXANDRIA_WEBHOOK_SECRET    — signature/HMAC secret for webhook verification
      BANK_OF_ALEXANDRIA_BASE_URL          — environment endpoint (test/prod)
    """

    provider_id = "bank_of_alexandria"

    def create_checkout(self, order) -> CheckoutSession:
        raise NotImplementedError(
            "Bank of Alexandria not configured. AWAITING PROVIDER DOCUMENTATION + credentials: "
            "implement create_checkout (create payment / return hosted-checkout URL with order.id "
            "in the merchant reference) and set BANK_OF_ALEXANDRIA_MERCHANT_ID / BANK_OF_ALEXANDRIA_BASE_URL."
        )

    def handle_webhook(self, request):
        raise NotImplementedError(
            "Bank of Alexandria not configured. AWAITING PROVIDER DOCUMENTATION: implement "
            "handle_webhook (verify signature with BANK_OF_ALEXANDRIA_WEBHOOK_SECRET, resolve the "
            "order from the merchant reference, return its id on a successful transaction)."
        )

    def refund(self, order, amount_minor, reason=""):
        raise NotImplementedError(
            "Bank of Alexandria not configured. AWAITING PROVIDER DOCUMENTATION: implement refund "
            "(call the provider refund API; return a RefundResult). Confirm the bank supports "
            "partial refunds before enabling them."
        )


def sandbox_fake_allowed() -> bool:
    """The fake gateway exists only when DEBUG is on and PAYMENTS_ENV is not production."""
    env = str(getattr(settings, "PAYMENTS_ENV", "") or "").strip().lower()
    return bool(settings.DEBUG) and env not in ("", "production", "prod", "live")


class SandboxFakeGateway(PaymentGateway):
    """
    TEST-ONLY gateway (ADR-P07 T5). No network, no real money. The webhook body is
    JSON {"event_id", "order_id"} signed with HMAC-SHA256 in header X-Sandbox-Signature
    using settings.SANDBOX_FAKE_SECRET (a public test value, never a real key).
    Refused by get_gateway() unless sandbox_fake_allowed().
    """

    provider_id = "sandbox_fake"

    def __init__(self):
        if not sandbox_fake_allowed():
            raise UnknownProviderError("Unknown payment provider 'sandbox_fake'.")

    @staticmethod
    def _secret() -> bytes:
        return str(getattr(settings, "SANDBOX_FAKE_SECRET", "sandbox-fake-test-secret")).encode()

    @classmethod
    def sign(cls, raw_body: bytes) -> str:
        import hashlib
        import hmac
        return hmac.new(cls._secret(), raw_body, hashlib.sha256).hexdigest()

    def create_checkout(self, order) -> CheckoutSession:
        return CheckoutSession(
            order_id=order.id,
            provider=self.provider_id,
            provider_reference=f"sandbox-{order.id}",
            extra={"sandbox": True},
        )

    def verify_signature(self, raw_body: bytes, headers) -> bool:
        import hmac
        given = (headers.get("X-Sandbox-Signature") or "").strip()
        return hmac.compare_digest(given, self.sign(raw_body))

    def event_id_from_signed_payload(self, raw_body: bytes) -> str:
        import json
        return str(json.loads(raw_body).get("event_id") or "")

    def handle_webhook(self, request):
        import json
        from .models import Order, Transaction
        data = json.loads(request.body)
        order = Order.objects.filter(pk=data.get("order_id")).first()
        if order is None:
            return None
        Transaction.objects.get_or_create(
            order=order,
            provider=self.provider_id,
            provider_txn_id=str(data["event_id"]),
            defaults={
                "status": "succeeded",
                "amount": order.amount,
                "currency": order.currency,
                "raw_response": {"sandbox": True},
            },
        )
        return order.id

    def refund(self, order, amount_minor, reason=""):
        return RefundResult(
            success=True,
            provider_refund_id=f"sandbox-refund-{order.id}",
            completed=True,
            message="Sandbox refund.",
        )


_GATEWAYS = {
    "manual": ManualGateway,
    "sandbox_fake": SandboxFakeGateway,
    "stripe": StripeGateway,
    "paymob": PaymobGateway,
    "fawry": FawryGateway,
    "bank_of_alexandria": BankOfAlexandriaGateway,
}


class UnknownProviderError(ValueError):
    """Raised when an explicitly requested payment provider is not registered.

    This guarantees the service NEVER silently falls back to a different
    provider (e.g. 'manual') when a caller explicitly asks for a provider that
    doesn't exist. Silent fallback could route money through the wrong rails,
    so an explicit bad request fails loudly instead.
    """


def get_gateway(provider: Optional[str] = None) -> PaymentGateway:
    """
    Return the gateway for `provider`.

    Resolution rules (no silent cross-provider fallback):
      * provider is None/empty  -> use settings.PAYMENTS_DEFAULT_PROVIDER; if
                                   that default is itself unset/unknown, use
                                   'manual' (the always-available, out-of-the-box
                                   settlement path).
      * provider explicitly set but NOT registered -> raise UnknownProviderError.
        We do NOT quietly substitute 'manual' for an explicit unknown provider,
        because that would settle a payment through the wrong rails silently.
    """
    explicit = bool(provider)
    provider = provider or getattr(settings, "PAYMENTS_DEFAULT_PROVIDER", "") or "manual"

    gateway_cls = _GATEWAYS.get(provider)
    if gateway_cls is None:
        if explicit:
            raise UnknownProviderError(
                f"Unknown payment provider '{provider}'. "
                f"Available providers: {', '.join(available_providers())}."
            )
        # Only an unset/misconfigured DEFAULT lands here — use manual and warn.
        logger.warning(
            "Configured default provider '%s' is unknown; using 'manual'.", provider
        )
        gateway_cls = ManualGateway
    return gateway_cls()


def available_providers() -> list:
    """Providers that are actually usable right now (configured or manual)."""
    usable = ["manual"]
    if sandbox_fake_allowed():
        usable.append("sandbox_fake")
    if getattr(settings, "STRIPE_SECRET_KEY", ""):
        usable.append("stripe")
    if getattr(settings, "PAYMOB_API_KEY", ""):
        usable.append("paymob")
    if getattr(settings, "FAWRY_MERCHANT_CODE", ""):
        usable.append("fawry")
    if getattr(settings, "BANK_OF_ALEXANDRIA_MERCHANT_ID", ""):
        usable.append("bank_of_alexandria")
    return usable
