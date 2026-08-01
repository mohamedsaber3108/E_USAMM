"""
Localization Engine - Consistent bilingual content resolution across all serializers.

Extends the existing localized() helper pattern in courses app to work platform-wide.
Any serializer that inherits LocalizedSerializerMixin automatically resolves _ar fields
based on the request language.
"""

from rest_framework import serializers
from .registry import BaseEngine, EngineRegistry
from .event_bus import EventBus


def get_request_language(context: dict) -> str:
    """Extract language from serializer context (request headers or query param)."""
    request = context.get('request')
    if not request:
        return 'en'

    # Check query param first (?lang=ar)
    lang = None
    if hasattr(request, 'query_params'):
        lang = request.query_params.get('lang')
    elif hasattr(request, 'GET'):
        lang = request.GET.get('lang')

    if lang in ('ar', 'en'):
        return lang

    # Check Accept-Language header
    accept_lang = ''
    if hasattr(request, 'headers'):
        accept_lang = request.headers.get('Accept-Language', '')
    elif hasattr(request, 'META'):
        accept_lang = request.META.get('HTTP_ACCEPT_LANGUAGE', '')

    if 'ar' in accept_lang:
        return 'ar'

    return 'en'


class LocalizedSerializerMixin:
    """
    Mixin for DRF serializers that automatically resolves bilingual fields.

    For any field that has a corresponding _ar field on the model,
    this mixin adds a SerializerMethodField that returns the correct
    language version based on the request.

    Usage:
        class CourseSerializer(LocalizedSerializerMixin, serializers.ModelSerializer):
            localized_fields = ['title', 'subtitle', 'description']

            class Meta:
                model = Course
                fields = [...]
    """

    localized_fields: list[str] = []

    def get_localized_value(self, obj, field_name: str) -> str:
        """Get field value in the request's language."""
        lang = get_request_language(self.context)
        if lang == 'ar':
            ar_value = getattr(obj, f'{field_name}_ar', None)
            if ar_value:
                return ar_value
        return getattr(obj, field_name, '') or ''

    def to_representation(self, instance):
        """Override representation to inject localized values."""
        data = super().to_representation(instance)
        lang = get_request_language(self.context)

        if lang == 'ar':
            for field in self.localized_fields:
                ar_value = getattr(instance, f'{field}_ar', None)
                if ar_value and field in data:
                    data[field] = ar_value

        return data


class LocalizationEngine(BaseEngine):
    """
    Engine that provides consistent localization behavior across the platform.
    """

    name = 'localization'
    description = 'Bilingual content resolution (EN/AR) with automatic fallback'
    version = '1.0.0'

    def setup(self):
        EngineRegistry.register(self)


localization_engine = LocalizationEngine()
