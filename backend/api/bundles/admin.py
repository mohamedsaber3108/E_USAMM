"""
Bundle Admin - E-USAM Platform
"""

from django.contrib import admin
from django.utils.html import format_html
from .models import Bundle, UserBundle, BundleFeature, BundlePromotion


@admin.register(Bundle)
class BundleAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'bundle_type', 'domain', 'price', 'discount_percentage',
        'is_active', 'is_featured', 'is_popular', 'total_items', 'purchase_count'
    ]
    list_filter = ['bundle_type', 'domain', 'is_active', 'is_featured', 'is_popular']
    search_fields = ['name', 'name_ar', 'description', 'description_ar']
    readonly_fields = ['total_courses', 'total_simulations', 'total_career_journeys', 'total_value', 'purchase_count']
    filter_horizontal = ['courses', 'simulations', 'career_journeys']
    
    def total_items(self, obj):
        return obj.total_courses + obj.total_simulations + obj.total_career_journeys


@admin.register(UserBundle)
class UserBundleAdmin(admin.ModelAdmin):
    list_display = ['user', 'bundle', 'status', 'progress_percentage', 'total_xp_earned', 'purchase_date']
    list_filter = ['status', 'purchase_date', 'completed_at']
    search_fields = ['user__email', 'user__username', 'bundle__name']
    readonly_fields = ['purchase_date', 'started_at', 'last_activity_at', 'completed_at', 'granted_by']

    def save_model(self, request, obj, form, change):
        # RQ-104c r2: a row made in admin is a staff grant.
        if not change and obj.granted_by_id is None:
            obj.granted_by = request.user
        super().save_model(request, obj, form, change)
    
    def user_email(self, obj):
        return obj.user.email
    user_email.admin_order_field = 'user__email'


@admin.register(BundleFeature)
class BundleFeatureAdmin(admin.ModelAdmin):
    list_display = ['title', 'bundle', 'order']
    list_filter = ['bundle']
    search_fields = ['title', 'title_ar', 'description', 'description_ar']
    ordering = ['bundle', 'order']


@admin.register(BundlePromotion)
class BundlePromotionAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'promotion_type', 'discount_value', 'bundle_type',
        'is_active', 'is_valid_display', 'uses_count', 'max_uses', 'start_date', 'end_date'
    ]
    list_filter = ['promotion_type', 'bundle_type', 'is_active', 'start_date', 'end_date']
    search_fields = ['name', 'name_ar', 'code']
    filter_horizontal = ['specific_bundles']
    readonly_fields = ['uses_count']
    
    def is_valid_display(self, obj):
        is_valid = obj.is_valid()
        color = 'green' if is_valid else 'red'
        return format_html(
            '<span style="color: {};">{}</span>',
            color,
            'Valid' if is_valid else 'Invalid'
        )
    is_valid_display.admin_order_field = 'is_valid'
    is_valid_display.short_description = 'Status'