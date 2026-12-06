from rest_framework import serializers
from .models import Order, Transaction, Refund


class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = [
            "id", "provider", "provider_txn_id", "status",
            "amount", "currency", "created_at",
        ]
        read_only_fields = fields


class OrderSerializer(serializers.ModelSerializer):
    item_label = serializers.ReadOnlyField()
    transactions = TransactionSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            "id", "reference", "item_type", "course", "bundle", "bundle_v2", "item_label",
            "amount", "amount_minor", "currency",
            # Explicit canonical base (EGP). Additive: makes the money contract
            # unambiguous without breaking existing consumers.
            "base_amount_minor", "base_currency",
            "provider", "status",
            "provider_reference", "paid_at", "entitlement_granted",
            "transactions", "created_at",
        ]
        read_only_fields = [
            "id", "reference", "item_label", "amount", "amount_minor", "currency",
            "base_amount_minor", "base_currency", "status",
            "provider_reference", "paid_at", "entitlement_granted",
            "transactions", "created_at",
        ]


class CheckoutRequestSerializer(serializers.Serializer):
    """Request body for creating an order + checkout."""
    item_type = serializers.ChoiceField(choices=["course", "bundle", "bundle_v2"])
    item_id = serializers.IntegerField(min_value=1)
    provider = serializers.CharField(required=False, allow_blank=True)
    promo_code = serializers.CharField(required=False, allow_blank=True, max_length=50)


class RefundSerializer(serializers.ModelSerializer):
    order_reference = serializers.CharField(source="order.reference", read_only=True)

    class Meta:
        model = Refund
        fields = [
            "id", "reference", "order", "order_reference", "amount_minor",
            "currency", "status", "reason", "provider_refund_id",
            "status_history", "created_at",
        ]
        read_only_fields = [
            "id", "reference", "order_reference", "currency", "status",
            "provider_refund_id", "status_history", "created_at",
        ]


class RefundRequestSerializer(serializers.Serializer):
    """User/admin request to refund an order (full if amount_minor omitted)."""
    order_id = serializers.IntegerField(min_value=1)
    amount_minor = serializers.IntegerField(required=False, min_value=1)
    reason = serializers.CharField(required=False, allow_blank=True, max_length=255)
