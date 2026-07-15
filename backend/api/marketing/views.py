from rest_framework import serializers
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework import status
from django.db.models import Q
from django.utils import timezone
from datetime import timedelta
import random

from .models import BrandAsset, LandingPageContent, Testimonial, WelcomeMessage


# ============ Brand Assets ============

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


class BrandAssetsView(APIView):
    """Get all active brand assets"""
    permission_classes = [AllowAny]

    def get(self, request):
        assets = BrandAsset.objects.filter(is_active=True)
        serializer = BrandAssetSerializer(assets, many=True, context={"request": request})
        # Return as dict keyed by asset_type for easy frontend access
        assets_dict = {asset["asset_type"]: asset for asset in serializer.data}
        return Response(assets_dict)


# ============ Landing Page Content ============

class LandingPageContentSerializer(serializers.ModelSerializer):
    class Meta:
        model = LandingPageContent
        fields = ["id", "section", "content_en", "content_ar", "is_active"]


class LandingPageContentView(APIView):
    """Get all active landing page content"""
    permission_classes = [AllowAny]

    def get(self, request):
        contents = LandingPageContent.objects.filter(is_active=True)
        serializer = LandingPageContentSerializer(contents, many=True)
        # Return as dict keyed by section for easy frontend access
        contents_dict = {content["section"]: content for content in serializer.data}
        return Response(contents_dict)


# ============ Testimonials ============

class TestimonialSerializer(serializers.ModelSerializer):
    class Meta:
        model = Testimonial
        fields = ["id", "name", "name_ar", "role", "role_ar", "quote", "quote_ar", "avatar_url", "is_featured", "order"]


class TestimonialsView(APIView):
    """Get all active testimonials"""
    permission_classes = [AllowAny]

    def get(self, request):
        testimonials = Testimonial.objects.filter(is_active=True)
        serializer = TestimonialSerializer(testimonials, many=True)
        return Response(serializer.data)


class FeaturedTestimonialsView(APIView):
    """Get featured testimonials only"""
    permission_classes = [AllowAny]

    def get(self, request):
        testimonials = Testimonial.objects.filter(is_active=True, is_featured=True)
        serializer = TestimonialSerializer(testimonials, many=True)
        return Response(serializer.data)


# ============ Welcome Messages ============

class WelcomeMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = WelcomeMessage
        fields = ["id", "message", "message_ar", "category", "display_frequency"]


class WelcomeMessageView(APIView):
    """
    Get active welcome message based on user context.
    - Returns appropriate message for authenticated or anonymous users
    - Considers user's last visit and display frequency
    """

    permission_classes = [AllowAny]

    def get(self, request):
        user = request.user
        is_authenticated = user.is_authenticated

        # Determine audience filter
        if is_authenticated:
            # Check if user is new (created within last 24 hours)
            is_new_user = (
                hasattr(user, "date_joined")
                and (timezone.now() - user.date_joined) < timedelta(hours=24)
            )
            if is_new_user:
                audience_filter = "new_users"
            else:
                audience_filter = "logged_in"
        else:
            audience_filter = "landing_only"

        # Get applicable messages
        messages = WelcomeMessage.objects.filter(
            is_enabled=True
        ).filter(
            Q(audience_filter="all") | Q(audience_filter=audience_filter)
        )

        # Time-based filtering (weekend check)
        today = timezone.now()
        is_weekend = today.weekday() >= 5  # Saturday = 5, Sunday = 6

        if is_weekend:
            # Prioritize weekend messages
            weekend_messages = messages.filter(category="weekend")
            if weekend_messages.exists():
                messages = weekend_messages

        if not messages.exists():
            return Response({"message": None})

        # Select random message from available options
        selected = random.choice(messages)

        return Response({
            "message": selected.message,
            "message_ar": selected.message_ar,
            "category": selected.category,
            "display_frequency": selected.display_frequency,
        })