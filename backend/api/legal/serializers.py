from rest_framework import serializers

from .models import (
    Policy, PolicyVersion, UserPolicyAcceptance,
    ConsentPurpose, ConsentRecord,
    CookieCategory, CookieDefinition, CookieConsent,
    PrivacyRequest, PrivacyRequestEvent, Processor,
)


class PolicyVersionSerializer(serializers.ModelSerializer):
    policy_type = serializers.CharField(source="policy.policy_type", read_only=True)
    requires_acceptance = serializers.BooleanField(source="policy.requires_acceptance", read_only=True)

    class Meta:
        model = PolicyVersion
        fields = [
            "id", "policy_type", "requires_acceptance", "language", "jurisdiction",
            "audience", "version", "title", "body", "summary", "status",
            "effective_date", "material_change", "requires_reacceptance",
            "requires_legal_review",
        ]


class PolicyListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Policy
        fields = ["id", "policy_type", "slug", "requires_acceptance", "is_active"]


class AcceptPolicySerializer(serializers.Serializer):
    policy_version_id = serializers.IntegerField()
    method = serializers.CharField(required=False, default="signup")


class UserPolicyAcceptanceSerializer(serializers.ModelSerializer):
    policy_type = serializers.CharField(source="policy_version.policy.policy_type", read_only=True)
    version = serializers.CharField(source="policy_version.version", read_only=True)

    class Meta:
        model = UserPolicyAcceptance
        fields = ["id", "policy_type", "version", "accepted_at", "method", "jurisdiction"]


class ConsentPurposeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConsentPurpose
        fields = ["code", "name", "name_ar", "description", "description_ar", "optional"]


class ConsentStateSerializer(serializers.Serializer):
    """Current consent state per purpose for the user."""
    code = serializers.CharField()
    name = serializers.CharField()
    name_ar = serializers.CharField()
    optional = serializers.BooleanField()
    granted = serializers.BooleanField()


class UpdateConsentSerializer(serializers.Serializer):
    purpose = serializers.SlugField()
    granted = serializers.BooleanField()


class CookieDefinitionSerializer(serializers.ModelSerializer):
    class Meta:
        model = CookieDefinition
        fields = ["name", "provider", "purpose", "first_party", "duration"]


class CookieCategorySerializer(serializers.ModelSerializer):
    cookies = CookieDefinitionSerializer(many=True, read_only=True)

    class Meta:
        model = CookieCategory
        fields = ["code", "name", "name_ar", "description", "description_ar", "always_on", "cookies"]


class CookieConsentSerializer(serializers.ModelSerializer):
    class Meta:
        model = CookieConsent
        fields = ["consent_id", "preferences", "analytics", "marketing", "policy_version", "jurisdiction", "updated_at"]
        read_only_fields = ["updated_at"]


class PrivacyRequestEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = PrivacyRequestEvent
        fields = ["event", "note", "created_at"]


class PrivacyRequestSerializer(serializers.ModelSerializer):
    events = PrivacyRequestEventSerializer(many=True, read_only=True)

    class Meta:
        model = PrivacyRequest
        fields = [
            "id", "request_type", "status", "details", "jurisdiction",
            "due_date", "created_at", "events",
        ]
        read_only_fields = ["status", "jurisdiction", "due_date", "created_at", "events"]


class ProcessorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Processor
        fields = [
            "id", "name", "category", "purpose", "data_categories",
            "processing_regions", "privacy_url", "dpa_status",
        ]
