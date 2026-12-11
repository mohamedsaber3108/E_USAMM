"""
Core Admin - Platform Settings, AI Configuration, Usage Monitoring.
"""

from django.contrib import admin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from django.db.models import Sum, Count
from unfold.admin import ModelAdmin
from unfold.decorators import action
from .models import GmailAccount, PlatformSettings, AIPromptTemplate, AIUsageLog, AdminAuditLog, LandingSection, LandingSectionRevision


class LandingSectionRevisionInline(admin.TabularInline):
    model = LandingSectionRevision
    extra = 0
    can_delete = False
    readonly_fields = ("data", "changed_by", "created_at")

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(LandingSection)
class LandingSectionAdmin(ModelAdmin):
    list_display = ("key", "position", "enabled", "publish_at", "unpublish_at")
    list_editable = ("position", "enabled")
    inlines = [LandingSectionRevisionInline]

    def save_model(self, request, obj, form, change):
        obj._actor = request.user  # recorded on the history row
        super().save_model(request, obj, form, change)


@admin.register(GmailAccount)
class GmailAccountAdmin(ModelAdmin):
    list_display = [
        "name", "email", "is_active", "primary_badge",
        "send_usage_display", "daily_send_limit", "last_used",
    ]
    list_filter = ["is_active", "is_primary"]
    search_fields = ["name", "email"]
    list_editable = ["is_active"]
    readonly_fields = ["sent_today", "last_sent_date", "last_used", "created_at", "updated_at"]

    fieldsets = [
        (_("📧 Account Info"), {
            "fields": ["name", "email", "credentials_file", "notes"],
        }),
        (_("⚙️ Configuration"), {
            "fields": ["is_active", "is_primary", "daily_send_limit"],
            "description": "Mark as primary to use by default. Only one should be primary.",
        }),
        (_("📊 Usage (read-only)"), {
            "fields": ["sent_today", "last_sent_date", "last_used", "created_at", "updated_at"],
        }),
    ]

    actions = ["make_primary", "reset_daily_counters"]

    def primary_badge(self, obj):
        if obj.is_primary:
            return format_html('<span style="color:#16a34a; font-weight:bold;">★ Primary</span>')
        return "—"
    primary_badge.short_description = "Primary"

    def send_usage_display(self, obj):
        pct = (obj.sent_today / obj.daily_send_limit * 100) if obj.daily_send_limit else 0
        color = "#16a34a" if pct < 70 else ("#ca8a04" if pct < 90 else "#dc2626")
        return format_html(
            '<span style="color:{};">{} / {}</span>',
            color, obj.sent_today, obj.daily_send_limit,
        )
    send_usage_display.short_description = "Sent Today"

    @action(description="Set as primary account")
    def make_primary(self, request, queryset):
        if queryset.count() != 1:
            self.message_user(request, "Select exactly one account to make primary.", level="error")
            return
        GmailAccount.objects.update(is_primary=False)
        queryset.update(is_primary=True)
        self.message_user(request, f"'{queryset.first().name}' is now the primary sender.")

    @action(description="Reset daily send counters")
    def reset_daily_counters(self, request, queryset):
        count = queryset.update(sent_today=0)
        self.message_user(request, f"Reset counters for {count} account(s).")


@admin.register(PlatformSettings)
class PlatformSettingsAdmin(ModelAdmin):
    """Singleton settings — always edits the single row."""

    fieldsets = [
        (_("🏷️ Platform Branding"), {
            "fields": ["platform_name", "platform_tagline", "maintenance_mode", "maintenance_message"],
        }),
        (_("🤖 AI Models"), {
            "fields": [
                "ai_primary_model", "ai_recommendation_model",
                "ai_translation_model", "ai_evaluation_model",
            ],
            "description": "Amazon Bedrock model IDs for each feature",
        }),
        (_("⚙️ AI Parameters"), {
            "fields": ["ai_temperature", "ai_max_tokens", "ai_daily_token_budget", "ai_rate_limit_rpm"],
        }),
        (_("🌐 Translation"), {
            "fields": ["translation_auto_enabled", "translation_source_language", "translation_require_review"],
        }),
        (_("🔔 Notifications"), {
            "fields": [
                "notifications_email_enabled", "notifications_digest_enabled",
                "notifications_digest_time", "notifications_weekly_day",
            ],
        }),
        (_("🚩 Feature Flags"), {
            "fields": [
                "feature_leaderboard_enabled", "feature_discussions_enabled",
                "feature_certificates_enabled", "feature_ai_sandbox_enabled",
                "feature_ai_recommendations_enabled", "feature_code_sandbox_enabled",
                "feature_user_registration_enabled", "feature_reviews_enabled",
            ],
        }),
        (_("🔒 Security"), {
            "fields": ["session_timeout_minutes", "min_password_length", "require_email_verification"],
        }),
        (_("🚀 Course Generation"), {
            "fields": [
                "course_generation_mode", "auto_generate_threshold",
                "auto_publish", "max_concurrent_generations",
            ],
            "description": "Control how AI course generation is triggered and managed",
        }),
        (_("📈 Course Expansion"), {
            "fields": [
                "auto_expansion_enabled", "weekly_course_target",
                "expansion_industries", "expansion_difficulties",
            ],
            "description": "Automatic course expansion to grow the catalog",
            "classes": ["collapse"],
        }),
        (_("📧 Email Automation"), {
            "fields": [
                "email_automation_enabled", "digest_frequency",
                "reengagement_days_threshold", "streak_warning_hours_before",
            ],
            "description": "Controls for automated email campaigns",
        }),
        (_("🎮 Gamification XP Rewards"), {
            "fields": [
                "xp_per_card_reveal", "xp_per_quiz_correct",
                "xp_per_course_complete", "xp_per_streak_day",
                "streak_freeze_enabled", "streak_freeze_max",
            ],
        }),
    ]

    def has_add_permission(self, request):
        # Only allow one instance
        return not PlatformSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AIPromptTemplate)
class AIPromptTemplateAdmin(ModelAdmin):
    list_display = ["name", "feature", "variant", "version", "is_active", "updated_at"]
    list_filter = ["feature", "is_active", "variant"]
    search_fields = ["name", "system_prompt"]
    readonly_fields = ["version", "created_at", "updated_at"]

    fieldsets = [
        (_("Identification"), {"fields": ["feature", "variant", "name", "is_active", "version"]}),
        (_("Prompts"), {
            "fields": ["system_prompt", "user_prompt_template"],
            "description": "Available placeholders: {content}, {user_context}, {card_details}, {glossary}",
        }),
        (_("Parameters (leave blank for defaults)"), {"fields": ["temperature", "max_tokens"]}),
        (_("Notes"), {"fields": ["notes"]}),
    ]

    actions = ["duplicate_prompt", "deactivate_prompts"]

    @action(description="Duplicate selected prompts (new version)")
    def duplicate_prompt(self, request, queryset):
        for prompt in queryset:
            prompt.pk = None
            prompt.version += 1
            prompt.name = f"{prompt.name} (copy)"
            prompt.is_active = False
            prompt.save()
        self.message_user(request, f"Duplicated {queryset.count()} prompts.")

    @action(description="Deactivate selected prompts")
    def deactivate_prompts(self, request, queryset):
        count = queryset.update(is_active=False)
        self.message_user(request, f"{count} prompts deactivated.")


@admin.register(AIUsageLog)
class AIUsageLogAdmin(ModelAdmin):
    list_display = ["feature", "model_id", "total_tokens", "latency_display", "success_badge", "user", "created_at"]
    list_filter = ["feature", "model_id", "success", "created_at"]
    search_fields = ["feature", "user__email", "error_message"]
    date_hierarchy = "created_at"
    readonly_fields = [
        "feature", "model_id", "input_tokens", "output_tokens",
        "total_tokens", "latency_ms", "user", "success", "error_message", "created_at",
    ]

    def has_add_permission(self, request):
        return False  # Logs are system-generated

    def latency_display(self, obj):
        if obj.latency_ms > 3000:
            return format_html('<span style="color:red;">{} ms</span>', obj.latency_ms)
        return f"{obj.latency_ms} ms"
    latency_display.short_description = "Latency"

    def success_badge(self, obj):
        if obj.success:
            return format_html('<span style="color:green;">✅</span>')
        return format_html('<span style="color:red;">❌</span>')
    success_badge.short_description = "OK"


@admin.register(AdminAuditLog)
class AdminAuditLogAdmin(ModelAdmin):
    list_display = ["user", "action", "model_name", "object_repr", "ip_address", "created_at"]
    list_filter = ["action", "model_name", "created_at"]
    search_fields = ["user__email", "model_name", "object_repr"]
    date_hierarchy = "created_at"
    readonly_fields = [
        "user", "action", "model_name", "object_id",
        "object_repr", "changes", "ip_address", "created_at",
    ]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
