from allauth.account.models import EmailAddress
from allauth.socialaccount.models import SocialAccount, SocialApp, SocialToken
from django.contrib import admin
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)

from .models import User

from unfold.admin import ModelAdmin

# Unregister the SocialAccount, SocialToken, and SocialApp models
admin.site.unregister(SocialAccount)
admin.site.unregister(SocialToken)
admin.site.unregister(SocialApp)


# Unregister authentication related models
# admin.site.unregister(Group)

# Unregister allauth models
admin.site.unregister(EmailAddress)

# Unregister JWT token blacklist models
admin.site.unregister(BlacklistedToken)
admin.site.unregister(OutstandingToken)


@admin.register(User)
class UserAdmin(ModelAdmin):
    list_display = (
        "email",
        "first_name",
        "last_name",
        "is_active",
        "is_staff",
        "date_joined",
    )
    search_fields = ("email", "first_name", "last_name")
    list_filter = ("is_active", "is_staff", "is_superuser", "date_joined")
    date_hierarchy = "date_joined"
    ordering = ("-date_joined",)
    readonly_fields = ("date_joined", "last_login")

    actions = ["activate_users", "deactivate_users", "send_welcome_email"]

    def activate_users(self, request, queryset):
        """Activate selected users."""
        count = queryset.filter(is_active=False).update(is_active=True)
        self.message_user(request, f"{count} users activated.")

    activate_users.short_description = "Activate selected users"

    def deactivate_users(self, request, queryset):
        """Deactivate selected users."""
        # Prevent deactivating superusers
        count = queryset.filter(is_active=True, is_superuser=False).update(
            is_active=False
        )
        self.message_user(request, f"{count} users deactivated.")

    deactivate_users.short_description = "Deactivate selected users"

    def send_welcome_email(self, request, queryset):
        """Send welcome email to selected users."""
        from services.email_service import send_welcome_email as send_email
        import logging

        logger = logging.getLogger(__name__)

        success_count = 0
        error_count = 0

        for user in queryset.filter(is_active=True):
            try:
                send_email(user)
                success_count += 1
            except Exception as e:
                logger.error(f"Failed to send welcome email to {user.email}: {e}")
                error_count += 1

        if success_count > 0:
            self.message_user(request, f"Welcome email sent to {success_count} users.")
        if error_count > 0:
            self.message_user(
                request, f"Failed to send to {error_count} users.", level="WARNING"
            )

    send_welcome_email.short_description = "Send welcome email to selected users"
