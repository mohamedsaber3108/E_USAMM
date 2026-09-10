from rest_framework import serializers
from .models import BrandAsset, LandingPageContent, Testimonial, WelcomeMessage


class BrandAssetSerializer(serializers.ModelSerializer):
    file_url = serializers.SerializerMethodField()

    class Meta:
        model = BrandAsset
        fields = ["id", "name", "asset_type", "file_url", "is_active"]

    def get_file_url(self, obj):
        request = self.context.get("request")
        if obj.file and request:
            return request.build_absolute_uri(obj.file.url)
        return None


class LandingPageContentSerializer(serializers.ModelSerializer):
    class Meta:
        model = LandingPageContent
        fields = ["id", "section", "content_en", "content_ar", "is_active"]


class TestimonialSerializer(serializers.ModelSerializer):
    class Meta:
        model = Testimonial
        fields = [
            "id", "name", "name_ar", "role", "role_ar",
            "quote", "quote_ar", "avatar_url", "is_featured", "order",
        ]


class WelcomeMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = WelcomeMessage
        fields = ["id", "message", "message_ar", "category", "display_frequency"]
