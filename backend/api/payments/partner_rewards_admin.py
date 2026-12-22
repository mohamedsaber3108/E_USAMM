"""
Partner Rewards admin — Cilantro voucher management.

Item: D (Partner Rewards / Cilantro voucher)
Flag: PARTNER_REWARDS_ENABLED (default OFF)
"""
from django.contrib import admin
from .partner_rewards_models import PartnerReward, PartnerRewardAudit, PartnerVoucherCode


@admin.register(PartnerVoucherCode)
class PartnerVoucherCodeAdmin(admin.ModelAdmin):
    """Pool of partner codes. Staff add codes here; a claim attaches one to a reward."""

    list_display = ["id", "partner", "reward", "created_at"]
    list_filter = ["partner"]
    readonly_fields = ["reward", "created_at"]


@admin.register(PartnerReward)
class PartnerRewardAdmin(admin.ModelAdmin):
    """Admin for partner reward vouchers."""
    
    list_display = ["id", "user", "partner", "status", "created_at", "expires_at"]
    list_filter = ["status", "partner"]
    search_fields = ["user__email", "voucher_code"]
    readonly_fields = ["created_at", "updated_at"]
    
    fieldsets = (
        ("User & Partner", {
            "fields": ("user", "partner", "voucher_code"),
        }),
        ("Status", {
            "fields": ("status", "expires_at", "claimed_at"),
        }),
        ("Qualifier", {
            "fields": ("qualifier_type", "qualifier_id"),
            "classes": ("collapse",),
        }),
        ("Audit", {
            "fields": ("ip_address", "notes"),
            "classes": ("collapse",),
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",),
        }),
    )


@admin.register(PartnerRewardAudit)
class PartnerRewardAuditAdmin(admin.ModelAdmin):
    """Admin for partner reward audit logs."""
    
    list_display = ["id", "reward", "action", "actor", "created_at"]
    list_filter = ["action"]
    search_fields = ["reward__user__email"]
    readonly_fields = ["reward", "action", "actor", "details", "created_at"]
    
    def has_add_permission(self, request):
        return False  # Audit logs are created programmatically
    
    def has_change_permission(self, request, obj=None):
        return False  # Audit logs are immutable
