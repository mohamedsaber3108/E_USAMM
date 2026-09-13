from django.contrib import admin
from .models import Order, Transaction


class TransactionInline(admin.TabularInline):
    model = Transaction
    extra = 0
    readonly_fields = ["provider", "provider_txn_id", "status", "amount", "currency", "created_at"]
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = [
        "id", "user", "item_type", "item_label", "amount", "currency",
        "provider", "status", "entitlement_granted", "created_at",
    ]
    list_filter = ["status", "provider", "item_type", "currency"]
    search_fields = ["user__email", "provider_reference", "id"]
    readonly_fields = ["entitlement_granted", "paid_at", "created_at", "updated_at"]
    inlines = [TransactionInline]
    actions = ["confirm_payment"]

    @admin.action(description="Confirm payment (manual settlement) + grant access")
    def confirm_payment(self, request, queryset):
        settled = 0
        for order in queryset:
            if order.status != "paid":
                order.mark_paid(provider_reference=order.provider_reference or f"manual-{order.id}")
                settled += 1
        self.message_user(request, f"Settled {settled} order(s) and granted access.")


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ["id", "order", "provider", "provider_txn_id", "status", "amount", "currency", "created_at"]
    list_filter = ["status", "provider"]
    search_fields = ["provider_txn_id", "order__id", "order__user__email"]
