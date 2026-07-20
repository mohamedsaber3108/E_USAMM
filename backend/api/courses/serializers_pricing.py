"""
Pricing Serializers
Handles pricing data for courses and bundles
"""

from rest_framework import serializers
from .models import Course, CourseBundle


class CoursePricingSerializer(serializers.ModelSerializer):
    """Serializer for course pricing information"""

    is_free = serializers.SerializerMethodField()
    formatted_price = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = ['id', 'title', 'pricing_type', 'price', 'currency', 'is_free', 'formatted_price']
        read_only_fields = ['id', 'title']

    def get_is_free(self, obj):
        """Check if course is free"""
        return obj.pricing_type == 'free' or obj.price == 0

    def get_formatted_price(self, obj):
        """Format price with currency symbol"""
        if obj.pricing_type == 'free' or obj.price == 0:
            return 'Free'

        symbol = 'EGP' if obj.currency == 'EGP' else '$'
        return f"{symbol} {obj.price:,.2f}"


class BundlePricingSerializer(serializers.ModelSerializer):
    """Serializer for bundle pricing information"""

    is_free = serializers.SerializerMethodField()
    formatted_price = serializers.SerializerMethodField()
    course_count = serializers.SerializerMethodField()
    savings = serializers.SerializerMethodField()

    class Meta:
        model = CourseBundle
        fields = ['id', 'title', 'pricing_type', 'price', 'currency', 'is_free',
                  'formatted_price', 'course_count', 'savings']
        read_only_fields = ['id', 'title']

    def get_is_free(self, obj):
        """Check if bundle is free"""
        return obj.pricing_type == 'free' or obj.price == 0

    def get_formatted_price(self, obj):
        """Format price with currency symbol"""
        if obj.pricing_type == 'free' or obj.price == 0:
            return 'Free'

        symbol = 'EGP' if obj.currency == 'EGP' else '$'
        return f"{symbol} {obj.price:,.2f}"

    def get_course_count(self, obj):
        """Number of courses in bundle"""
        return obj.courses.count()

    def get_savings(self, obj):
        """Calculate savings if buying bundle vs individual courses"""
        if obj.pricing_type == 'free' or obj.price == 0:
            return None

        # Calculate total individual course prices
        total_individual = sum(
            course.price for course in obj.courses.all()
            if course.currency == obj.currency
        )

        if total_individual > obj.price:
            return {
                'amount': float(total_individual - obj.price),
                'percentage': int(((total_individual - obj.price) / total_individual) * 100)
            }
        return None


class PricingUpdateSerializer(serializers.Serializer):
    """Serializer for updating pricing"""

    pricing_type = serializers.ChoiceField(choices=['free', 'paid'], required=False)
    price = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=0, required=False)
    currency = serializers.ChoiceField(choices=['EGP', 'USD'], required=False)

    def validate(self, data):
        """Validate pricing data"""
        # If pricing_type is 'paid', price must be > 0
        if data.get('pricing_type') == 'paid':
            price = data.get('price', 0)
            if price <= 0:
                raise serializers.ValidationError({
                    'price': 'Price must be greater than 0 for paid items'
                })

        # If pricing_type is 'free', set price to 0
        if data.get('pricing_type') == 'free':
            data['price'] = 0

        return data


class BulkPricingUpdateSerializer(serializers.Serializer):
    """Serializer for bulk pricing updates"""

    item_type = serializers.ChoiceField(choices=['course', 'bundle'], required=True)
    item_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=True,
        min_length=1
    )
    pricing_type = serializers.ChoiceField(choices=['free', 'paid'], required=False)
    price = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=0, required=False)
    currency = serializers.ChoiceField(choices=['EGP', 'USD'], required=False)

    def validate(self, data):
        """Validate bulk pricing data"""
        # If pricing_type is 'paid', price must be provided and > 0
        if data.get('pricing_type') == 'paid':
            if 'price' not in data or data['price'] <= 0:
                raise serializers.ValidationError({
                    'price': 'Price must be provided and greater than 0 for paid items'
                })

        return data
