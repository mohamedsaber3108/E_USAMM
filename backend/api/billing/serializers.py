"""P13C T8: read-only serializers for the admin pricing API. Minor units stay integers."""

from rest_framework import serializers

from .models import FeatureDefinition, Package, PackageFeature, PackagePrice


class FeatureSerializer(serializers.ModelSerializer):
    class Meta:
        model = FeatureDefinition
        fields = [
            "id", "key", "name", "name_ar", "description", "description_ar", "value_type", "period",
            "combine", "default_value", "is_public", "is_active", "where_enforced",
        ]
        read_only_fields = fields


class PackageFeatureValueSerializer(serializers.ModelSerializer):
    key = serializers.CharField(source="feature.key", read_only=True)

    class Meta:
        model = PackageFeature
        fields = ["key", "value"]
        read_only_fields = fields


class PackagePriceSerializer(serializers.ModelSerializer):
    class Meta:
        model = PackagePrice
        fields = ["id", "interval", "amount_minor", "student_amount_minor", "valid_from"]
        read_only_fields = fields


class PackageVersionSerializer(serializers.ModelSerializer):
    """One package version with its feature values and prices. Prefetch `features__feature` and `prices`."""

    features = PackageFeatureValueSerializer(many=True, read_only=True)
    prices = PackagePriceSerializer(many=True, read_only=True)

    class Meta:
        model = Package
        fields = [
            "id", "code", "version", "status", "name", "name_ar", "description", "description_ar",
            "kind", "badge", "sort_order", "features", "prices",
        ]
        read_only_fields = fields
