"""
Pricing Serializers
Handles pricing data for courses and bundles.

Course pricing rules (approved price ladder, whole EGP, EGP-only) live in
`api.payments.pricing`; these serializers only adapt that service to the API.
Bundles keep their own admin-set price (they are not on the course ladder) but
share the same display formatting and legacy-vocabulary handling.
"""

from rest_framework import serializers

from api.payments.money import MoneyError, Money
from api.payments.pricing import (
    PricingError,
    approved_price_points,
    course_price_payload,
    course_pricing_warnings,
    is_free_course,
    normalize_pricing_type,
    validate_course_base_price,
)
from .models import Course, CourseBundle


def _format_price(price, currency) -> str:
    """Human price string for the API — never a hardcoded '$' symbol."""
    currency = (currency or "EGP").upper()
    try:
        return Money.of(price, currency).format("en")
    except (MoneyError, ArithmeticError):
        return f"{currency} {price}"


def _format_course_price(course) -> str:
    """Courses are whole-EGP: 'EGP 250' (no pointless '.00')."""
    if is_free_course(course.pricing_type, course.price):
        return "Free"
    payload = course_price_payload(course)
    if payload["base_price_egp"] is not None:
        return f"EGP {payload['base_price_egp']:,}"
    return _format_price(course.price, "EGP")


class CoursePricingSerializer(serializers.ModelSerializer):
    """Public + admin-facing course pricing (EGP base + derived quotes)."""

    is_free = serializers.SerializerMethodField()
    formatted_price = serializers.SerializerMethodField()
    currency = serializers.SerializerMethodField()
    base_price_egp = serializers.SerializerMethodField()
    price_quotes = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = [
            'id', 'title', 'slug', 'pricing_type', 'price', 'currency',
            'is_free', 'formatted_price', 'base_price_egp', 'price_quotes',
        ]
        read_only_fields = ['id', 'title', 'slug']

    def get_currency(self, obj):
        return course_price_payload(obj)["currency"]

    def get_is_free(self, obj):
        return course_price_payload(obj)["is_free"]

    def get_base_price_egp(self, obj):
        return course_price_payload(obj)["base_price_egp"]

    def get_price_quotes(self, obj):
        return course_price_payload(obj)["price_quotes"]

    def get_formatted_price(self, obj):
        return _format_course_price(obj)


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
        if obj.pricing_type == 'free' or obj.price == 0:
            return 'Free'
        return _format_price(obj.price, obj.currency)

    def get_course_count(self, obj):
        """Number of courses in bundle"""
        return obj.courses.count()

    def get_savings(self, obj):
        """Calculate savings if buying bundle vs individual courses"""
        if obj.pricing_type == 'free' or obj.price == 0:
            return None

        # Calculate total individual course prices (course prices are EGP)
        total_individual = sum(
            course.price for course in obj.courses.all()
            if obj.currency == 'EGP'
        )

        if total_individual > obj.price:
            return {
                'amount': float(total_individual - obj.price),
                'percentage': int(((total_individual - obj.price) / total_individual) * 100)
            }
        return None


class PricingUpdateSerializer(serializers.Serializer):
    """Bundle pricing update (bundles are NOT on the course price ladder)."""

    pricing_type = serializers.ChoiceField(choices=['free', 'paid'], required=False)
    price = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=0, required=False)
    currency = serializers.ChoiceField(choices=['EGP', 'USD'], required=False)

    def validate(self, data):
        if data.get('pricing_type') == 'paid':
            price = data.get('price', 0)
            if price <= 0:
                raise serializers.ValidationError({
                    'price': 'Price must be greater than 0 for paid items'
                })
        if data.get('pricing_type') == 'free':
            data['price'] = 0
        return data


class _CoursePriceFieldMixin:
    """Shared server-side validation of a course base price + pricing type."""

    @property
    def price_warnings(self):
        """Non-blocking guidance warnings for the validated price (enforce OFF only)."""
        return getattr(self, '_price_warnings', [])

    def validate_price(self, value):
        try:
            price = validate_course_base_price(value)
        except PricingError as exc:
            raise serializers.ValidationError(exc.message, code=exc.code)
        self._price_warnings = course_pricing_warnings('one_time', price)
        return price

    def validate_pricing_type(self, value):
        try:
            return normalize_pricing_type(value)
        except PricingError as exc:
            raise serializers.ValidationError(exc.message, code=exc.code)


class CoursePricingUpdateSerializer(_CoursePriceFieldMixin, serializers.Serializer):
    """
    Update ONE course's pricing. Server-side enforcement of the approved ladder:
    a paid course can only be saved with one of the approved price points.
    `price` is taken as a raw value so decimals are rejected, not silently rounded.
    """

    pricing_type = serializers.CharField(required=False)
    price = serializers.JSONField(required=False)

    def validate(self, data):
        ptype = data.get('pricing_type')
        if ptype == 'free':
            if 'price' in data and not self._is_zero(data['price']):
                raise serializers.ValidationError({'price': 'A free course must have a price of 0.'})
            data['price'] = 0
            return data
        # purchasable (or unchanged type): a price is mandatory when changing type
        if ptype in ('one_time', 'both') and 'price' not in data:
            raise serializers.ValidationError({
                'price': 'Choose one of the approved prices: '
                         + ', '.join(str(p) for p in approved_price_points()) + '.'
            })
        if 'price' not in data and ptype is None:
            raise serializers.ValidationError('Provide a price and/or a pricing type.')
        return data

    @staticmethod
    def _is_zero(value):
        try:
            from api.payments.pricing import normalize_whole_price
            return normalize_whole_price(value) == 0
        except PricingError:
            return False

    def validate_price(self, value):
        # A free course sends 0 — allow that here, the ladder applies to paid prices.
        if self._is_zero(value):
            return 0
        return super().validate_price(value)


class BulkPricingUpdateSerializer(serializers.Serializer):
    """Bulk pricing update. Course updates are validated against the ladder."""

    item_type = serializers.ChoiceField(choices=['course', 'bundle'], required=True)
    item_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=True,
        min_length=1,
        max_length=500,
    )
    pricing_type = serializers.CharField(required=False)
    price = serializers.JSONField(required=False)
    currency = serializers.ChoiceField(choices=['EGP', 'USD'], required=False)

    @property
    def price_warnings(self):
        return getattr(self, '_price_warnings', [])

    def validate(self, data):
        item_type = data['item_type']
        if item_type == 'course':
            if 'price' in data:
                try:
                    if self._zero(data['price']):
                        data['price'] = 0
                    else:
                        data['price'] = validate_course_base_price(data['price'])
                        self._price_warnings = course_pricing_warnings('one_time', data['price'])
                except PricingError as exc:
                    raise serializers.ValidationError({'price': exc.message})
            if 'pricing_type' in data:
                try:
                    data['pricing_type'] = normalize_pricing_type(data['pricing_type'])
                except PricingError as exc:
                    raise serializers.ValidationError({'pricing_type': exc.message})
            if data.get('pricing_type') in ('one_time', 'both') and 'price' not in data:
                raise serializers.ValidationError({
                    'price': 'Choose one of the approved prices: '
                             + ', '.join(str(p) for p in approved_price_points()) + '.'
                })
            if data.get('currency') not in (None, 'EGP'):
                raise serializers.ValidationError({'currency': 'Course prices are always stored in EGP.'})
            return data

        # bundles: legacy behaviour (price >= 0, 'paid' needs a positive price)
        if data.get('pricing_type') == 'paid':
            if 'price' not in data or float(data['price']) <= 0:
                raise serializers.ValidationError({
                    'price': 'Price must be provided and greater than 0 for paid items'
                })
        return data

    @staticmethod
    def _zero(value):
        try:
            from api.payments.pricing import normalize_whole_price
            return normalize_whole_price(value) == 0
        except PricingError:
            return False
