from allauth.account.models import EmailAddress
from allauth.socialaccount.models import SocialAccount, SocialApp, SocialToken
from django.contrib import admin
from django.contrib.auth.models import Group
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
        "date_joined",
    )
    search_fields = ("email", "first_name", "last_name")
    list_filter = ("is_active", "date_joined")
    ordering = ("-date_joined",)
    readonly_fields = ("date_joined",)
