from django.contrib import admin
from .models import (
    Order, Transaction, WebhookEvent, LedgerEntry, Refund,
    ReconciliationRecord, Plan, Subscription, ExchangeRate, PricingSettings,
)


class TransactionInline(admin.TabularInline):
    model = Transaction
    extra = 0
    readonly_fields = ["provider", "provider_txn_id", "status", "amount", "currency", "created_at"]
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = [
        "reference", "user", "item_type", "item_label", "amount", "currency",
        "provider", "status", "entitlement_granted", "created_at",
    ]
    list_filter = ["status", "provider", "item_type", "currency", "platform_code"]
    search_fields = ["user__email", "provider_reference", "reference", "id"]
    readonly_fields = ["entitlement_granted", "paid_at", "created_at", "updated_at"]
    inlines = [TransactionInline]
    actions = ["confirm_payment"]

    @admin.action(description="Confirm payment (manual settlement) + grant access")
    def confirm_payment(self, request, queryset):
        from django.contrib import messages
        from api.bundles.redemption import PromotionRefused
        settled = 0
        for order in queryset:
            if order.status != "paid":
                try:
                    order.mark_paid(provider_reference=order.provider_reference or f"manual-{order.id}")
                except PromotionRefused as e:
                    self.message_user(
                        request, f"Order {order.pk} refused: {e} A pending refund was created.",
                        level=messages.ERROR,
                    )
                    continue
                settled += 1
        self.message_user(request, f"Settled {settled} order(s) and granted access.")


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ["id", "order", "provider", "provider_txn_id", "status", "amount", "currency", "created_at"]
    list_filter = ["status", "provider"]
    search_fields = ["provider_txn_id", "order__id", "order__user__email"]


@admin.register(WebhookEvent)
class WebhookEventAdmin(admin.ModelAdmin):
    list_display = ["provider", "event_id", "signature_valid", "processed", "order", "created_at"]
    list_filter = ["provider", "processed", "signature_valid"]
    search_fields = ["event_id", "order__id"]
    readonly_fields = ["created_at", "updated_at"]


@admin.register(LedgerEntry)
class LedgerEntryAdmin(admin.ModelAdmin):
    list_display = ["transaction_ref", "account", "debit_minor", "credit_minor", "currency", "platform_code", "order", "created_at"]
    list_filter = ["account", "currency", "platform_code"]
    search_fields = ["transaction_ref", "reverses_ref", "order__id"]
    readonly_fields = ["created_at", "updated_at"]

    def has_change_permission(self, request, obj=None):
        # Ledger entries are immutable — view only, never editable in admin.
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Refund)
class RefundAdmin(admin.ModelAdmin):
    list_display = ["reference", "order", "amount_minor", "currency", "status", "requested_by", "approved_by", "created_at"]
    list_filter = ["status", "currency"]
    search_fields = ["reference", "order__reference", "order__user__email", "provider_refund_id"]
    readonly_fields = ["reference", "status_history", "created_at", "updated_at"]
    raw_id_fields = ["order", "requested_by", "approved_by"]


@admin.register(ReconciliationRecord)
class ReconciliationRecordAdmin(admin.ModelAdmin):
    list_display = ["provider", "provider_reference", "provider_amount_minor", "currency", "status", "discrepancy_kind", "order", "created_at"]
    list_filter = ["provider", "status", "discrepancy_kind"]
    search_fields = ["provider_reference", "order__reference"]
    raw_id_fields = ["order", "resolved_by"]
    readonly_fields = ["raw", "created_at", "updated_at"]


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ["code", "name", "price_minor", "currency", "interval", "trial_days", "grace_days", "is_active"]
    list_filter = ["interval", "is_active", "currency"]
    search_fields = ["code", "name"]


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ["user", "plan", "status", "current_period_end", "cancel_at_period_end", "created_at"]
    list_filter = ["status", "plan"]
    search_fields = ["user__email", "plan__code"]
    raw_id_fields = ["user", "last_order"]
    readonly_fields = ["created_at", "updated_at"]


@admin.register(ExchangeRate)
class ExchangeRateAdmin(admin.ModelAdmin):
    """Admin-managed display FX rates (1 EGP = rate <quote_currency>).

    Display-only: editing these never changes stored/settled money. Admins can
    maintain manual rates here with no external provider configured.
    """
    list_display = ["quote_currency", "rate", "source", "is_active", "fetched_at", "stale"]
    list_filter = ["quote_currency", "source", "is_active"]
    search_fields = ["quote_currency", "note"]
    readonly_fields = ["created_at", "updated_at"]

    @admin.display(boolean=True, description="Stale")
    def stale(self, obj):
        return obj.is_stale()


@admin.register(PricingSettings)
class PricingSettingsAdmin(admin.ModelAdmin):
    """Single row: the fixed USD surcharge added to every converted course price."""
    list_display = ["usd_surcharge", "updated_at", "updated_by"]
    readonly_fields = ["updated_at", "updated_by"]

    def has_add_permission(self, request):
        return not PricingSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)
