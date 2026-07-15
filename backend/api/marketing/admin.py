from django.contrib import admin
from .models import BrandAsset, LandingPageContent, Testimonial, WelcomeMessage


@admin.register(BrandAsset)
class BrandAssetAdmin(admin.ModelAdmin):
    list_display = ["name", "asset_type", "is_active", "created_at"]
    list_filter = ["asset_type", "is_active"]
    search_fields = ["name"]
    readonly_fields = ["created_at", "updated_at"]
    list_editable = ["is_active"]

    fieldsets = (
        ("Asset Information", {
            "fields": ("name", "asset_type", "file"),
        }),
        ("Status", {
            "fields": ("is_active",),
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",),
        }),
    )


@admin.register(LandingPageContent)
class LandingPageContentAdmin(admin.ModelAdmin):
    list_display = ["section", "is_active", "updated_at"]
    list_filter = ["section", "is_active"]
    readonly_fields = ["created_at", "updated_at"]
    list_editable = ["is_active"]

    fieldsets = (
        ("Section", {
            "fields": ("section", "is_active"),
        }),
        ("Content (English)", {
            "fields": ("content_en",),
        }),
        ("Content (Arabic)", {
            "fields": ("content_ar",),
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",),
        }),
    )


@admin.register(Testimonial)
class TestimonialAdmin(admin.ModelAdmin):
    list_display = ["name", "role", "is_featured", "is_active", "order", "created_at"]
    list_filter = ["is_featured", "is_active"]
    search_fields = ["name", "name_ar", "quote", "quote_ar"]
    readonly_fields = ["created_at", "updated_at"]
    list_editable = ["is_featured", "is_active", "order"]
    ordering = ["order"]

    fieldsets = (
        ("Author Information", {
            "fields": ("name", "name_ar", "role", "role_ar", "avatar_url"),
        }),
        ("Testimonial Content", {
            "fields": ("quote", "quote_ar"),
        }),
        ("Display Settings", {
            "fields": ("is_featured", "is_active", "order"),
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",),
        }),
    )

    actions = ["activate_testimonials", "deactivate_testimonials", "feature_testimonials"]

    @admin.action(description="Activate selected testimonials")
    def activate_testimonials(self, request, queryset):
        count = queryset.update(is_active=True)
        self.message_user(request, f"{count} testimonials activated.")

    @admin.action(description="Deactivate selected testimonials")
    def deactivate_testimonials(self, request, queryset):
        count = queryset.update(is_active=False)
        self.message_user(request, f"{count} testimonials deactivated.")

    @admin.action(description="Feature selected testimonials")
    def feature_testimonials(self, request, queryset):
        count = queryset.update(is_featured=True)
        self.message_user(request, f"{count} testimonials featured.")


@admin.register(WelcomeMessage)
class WelcomeMessageAdmin(admin.ModelAdmin):
    list_display = ["id", "category", "audience_filter", "is_enabled", "display_frequency", "created_at"]
    list_filter = ["category", "audience_filter", "is_enabled"]
    search_fields = ["message", "message_ar"]
    readonly_fields = ["created_at", "updated_at"]
    list_editable = ["is_enabled"]
    actions = ["enable_messages", "disable_messages"]

    fieldsets = (
        ("Message Content", {
            "fields": ("message", "message_ar"),
        }),
        ("Targeting", {
            "fields": ("category", "audience_filter"),
        }),
        ("Display Settings", {
            "fields": ("is_enabled", "display_frequency"),
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",),
        }),
    )

    @admin.action(description="Enable selected messages")
    def enable_messages(self, request, queryset):
        count = queryset.update(is_enabled=True)
        self.message_user(request, f"{count} messages enabled.")

    @admin.action(description="Disable selected messages")
    def disable_messages(self, request, queryset):
        count = queryset.update(is_enabled=False)
        self.message_user(request, f"{count} messages disabled.")
