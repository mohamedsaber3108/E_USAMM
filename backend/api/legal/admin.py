from django.contrib import admin

try:
    from unfold.admin import ModelAdmin
except Exception:  # pragma: no cover
    from django.contrib.admin import ModelAdmin

from .models import (
    Policy, PolicyVersion, UserPolicyAcceptance,
    ConsentPurpose, ConsentRecord,
    CookieCategory, CookieDefinition, CookieConsent,
    PrivacyRequest, PrivacyRequestEvent, Processor,
    DataRetentionRule, LegalAuditLog,
)


class PolicyVersionInline(admin.TabularInline):
    model = PolicyVersion
    extra = 0
    fields = ["language", "jurisdiction", "audience", "version", "status", "effective_date", "requires_legal_review"]
    show_change_link = True


@admin.register(Policy)
class PolicyAdmin(ModelAdmin):
    list_display = ["policy_type", "slug", "requires_acceptance", "is_active"]
    list_filter = ["requires_acceptance", "is_active"]
    prepopulated_fields = {"slug": ("policy_type",)}
    inlines = [PolicyVersionInline]


@admin.register(PolicyVersion)
class PolicyVersionAdmin(ModelAdmin):
    list_display = ["policy", "language", "jurisdiction", "audience", "version", "status", "effective_date", "requires_legal_review"]
    list_filter = ["status", "language", "audience", "requires_legal_review", "material_change"]
    search_fields = ["title", "body", "version", "release_group"]
    readonly_fields = ["created_at", "updated_at"]

    def save_model(self, request, obj, form, change):
        """Record a legal audit entry when a policy version is created or its
        status changes (e.g. published / retired). Non-sensitive snapshot only."""
        old_status = None
        if change and obj.pk:
            old_status = (
                PolicyVersion.objects.filter(pk=obj.pk).values_list("status", flat=True).first()
            )
        super().save_model(request, obj, form, change)
        if (not change) or (old_status != obj.status):
            action = "policy_version_created" if not change else f"policy_status_{obj.status}"
            LegalAuditLog.objects.create(
                actor=request.user if request.user.is_authenticated else None,
                action=action,
                target=str(obj),
                reason=form.cleaned_data.get("summary", "") if hasattr(form, "cleaned_data") else "",
                metadata={"from_status": old_status, "to_status": obj.status,
                          "policy": obj.policy.policy_type, "version": obj.version,
                          "language": obj.language},
            )


@admin.register(UserPolicyAcceptance)
class UserPolicyAcceptanceAdmin(ModelAdmin):
    list_display = ["user", "policy_version", "accepted_at", "method"]
    list_filter = ["method"]
    search_fields = ["user__email"]
    raw_id_fields = ["user", "policy_version"]
    readonly_fields = ["created_at", "updated_at"]


@admin.register(ConsentPurpose)
class ConsentPurposeAdmin(ModelAdmin):
    list_display = ["code", "name", "optional", "is_active"]
    list_filter = ["optional", "is_active"]
    search_fields = ["code", "name"]


@admin.register(ConsentRecord)
class ConsentRecordAdmin(ModelAdmin):
    list_display = ["user", "purpose", "status", "created_at", "superseded_at"]
    list_filter = ["status", "purpose"]
    search_fields = ["user__email"]
    raw_id_fields = ["user"]


class CookieDefinitionInline(admin.TabularInline):
    model = CookieDefinition
    extra = 0


@admin.register(CookieCategory)
class CookieCategoryAdmin(ModelAdmin):
    list_display = ["code", "name", "always_on", "display_order"]
    inlines = [CookieDefinitionInline]


@admin.register(CookieConsent)
class CookieConsentAdmin(ModelAdmin):
    list_display = ["consent_id", "user", "preferences", "analytics", "marketing", "created_at"]
    list_filter = ["preferences", "analytics", "marketing"]
    search_fields = ["consent_id", "user__email"]
    raw_id_fields = ["user"]


class PrivacyRequestEventInline(admin.TabularInline):
    model = PrivacyRequestEvent
    extra = 0
    readonly_fields = ["created_at"]


@admin.register(PrivacyRequest)
class PrivacyRequestAdmin(ModelAdmin):
    list_display = ["id", "request_type", "user", "status", "due_date", "assignee", "created_at"]
    list_filter = ["request_type", "status"]
    search_fields = ["user__email", "details"]
    raw_id_fields = ["user", "assignee"]
    inlines = [PrivacyRequestEventInline]


@admin.register(Processor)
class ProcessorAdmin(ModelAdmin):
    list_display = ["name", "category", "dpa_status", "is_active"]
    list_filter = ["category", "dpa_status", "is_active"]
    search_fields = ["name", "purpose"]


@admin.register(DataRetentionRule)
class DataRetentionRuleAdmin(ModelAdmin):
    list_display = ["data_category", "default_retention", "requires_legal_review"]
    search_fields = ["data_category"]


@admin.register(LegalAuditLog)
class LegalAuditLogAdmin(ModelAdmin):
    list_display = ["action", "actor", "target", "created_at"]
    list_filter = ["action"]
    search_fields = ["action", "target"]
    readonly_fields = ["created_at", "updated_at"]
