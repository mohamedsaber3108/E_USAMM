from rest_framework import serializers
from .models import Order, Transaction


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
            "id", "item_type", "course", "bundle", "item_label",
            "amount", "currency", "provider", "status",
            "provider_reference", "paid_at", "entitlement_granted",
            "transactions", "created_at",
        ]
        read_only_fields = [
            "id", "item_label", "amount", "currency", "status",
            "provider_reference", "paid_at", "entitlement_granted",
            "transactions", "created_at",
        ]


class CheckoutRequestSerializer(serializers.Serializer):
    """Request body for creating an order + checkout."""
    item_type = serializers.ChoiceField(choices=["course", "bundle"])
    item_id = serializers.IntegerField(min_value=1)
    provider = serializers.CharField(required=False, allow_blank=True)
