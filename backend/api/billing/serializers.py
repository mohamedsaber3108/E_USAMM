"""P13C T8: read-only serializers for the admin pricing API. Minor units stay integers."""

from django.utils import timezone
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


def check_feature_value(value_type, value):
    """Validate a feature value against its type. Same rules as the entitlement resolver's value check.

    bool: true or false. int: a whole number from 0, or -1 for unlimited. enum: a non-empty string.
    """
    if value_type == "bool":
        ok = isinstance(value, bool)
    elif value_type == "int":
        ok = isinstance(value, int) and not isinstance(value, bool) and value >= -1
    elif value_type == "enum":
        ok = isinstance(value, str) and 0 < len(value.strip()) <= 100
    else:
        ok = False
    if not ok:
        raise serializers.ValidationError(f"Not a valid {value_type} value.")


class FeatureWriteSerializer(serializers.ModelSerializer):
    """Input for create and edit. `where_enforced` is read only. Key rules live on the model."""

    key = serializers.RegexField(r"^[a-z0-9_]+(\.[a-z0-9_]+)*$", max_length=100, validators=[])

    class Meta:
        model = FeatureDefinition
        fields = [
            "key", "name", "name_ar", "description", "description_ar", "value_type", "period",
            "combine", "default_value", "is_public", "is_active",
        ]
        extra_kwargs = {"key": {"validators": []}}

    def validate(self, attrs):
        value_type = attrs.get("value_type") or (self.instance.value_type if self.instance else "bool")
        if "default_value" in attrs:
            check_feature_value(value_type, attrs["default_value"])
        return attrs

    def validate_key(self, value):
        taken = FeatureDefinition.objects.filter(key=value)
        if self.instance is not None:
            taken = taken.exclude(pk=self.instance.pk)
        if taken.exists():
            raise serializers.ValidationError("A feature with this key already exists.")
        return value


class PackageCreateSerializer(serializers.Serializer):
    code = serializers.SlugField(max_length=80)
    name = serializers.CharField(max_length=160)
    name_ar = serializers.CharField(max_length=160, required=False, allow_blank=True, default="")
    description = serializers.CharField(required=False, allow_blank=True, default="")
    description_ar = serializers.CharField(required=False, allow_blank=True, default="")
    kind = serializers.ChoiceField(choices=Package.KINDS, default="plan")
    badge = serializers.CharField(max_length=40, required=False, allow_blank=True, default="")
    sort_order = serializers.IntegerField(min_value=0, max_value=100000, default=0)


class PriceWriteSerializer(serializers.Serializer):
    interval = serializers.ChoiceField(choices=PackagePrice.INTERVALS)
    amount_minor = serializers.IntegerField(min_value=0)
    student_amount_minor = serializers.IntegerField(min_value=0, required=False, allow_null=True, default=None)
    valid_from = serializers.DateTimeField(required=False)

    def validate(self, attrs):
        attrs.setdefault("valid_from", timezone.now())
        return attrs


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
    publish_request = serializers.SerializerMethodField()

    class Meta:
        model = Package
        fields = [
            "id", "code", "version", "status", "name", "name_ar", "description", "description_ar",
            "kind", "badge", "sort_order", "features", "prices", "publish_request",
        ]
        read_only_fields = fields

    def get_publish_request(self, obj):
        """The open publish approval of a draft, or null. The editor shows its state."""
        # Filled by the views that need it (context "open_requests"); null elsewhere, so
        # compare and clone keep their fixed query counts.
        req = (self.context.get("open_requests") or {}).get(obj.pk)
        if req is None or obj.status != "draft":
            return None
        return {"id": req.pk, "status": req.status, "requested_by": req.requested_by_id}
