"""
Comprehensive User Admin - Full user management with roles, profiles, enrollments.
"""

from django.contrib import admin
from django.contrib.auth.models import Group
from django.utils.html import format_html
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from allauth.account.models import EmailAddress
from allauth.socialaccount.models import SocialAccount, SocialApp, SocialToken
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)
from unfold.admin import ModelAdmin, TabularInline
from unfold.decorators import action
from api.core.export import export_as_csv

from .models import User, UserProfile

# Unregister unwanted models
admin.site.unregister(SocialAccount)
admin.site.unregister(SocialToken)
admin.site.unregister(SocialApp)
admin.site.unregister(EmailAddress)
admin.site.unregister(BlacklistedToken)
admin.site.unregister(OutstandingToken)


class UserProfileInline(TabularInline):
    model = UserProfile
    extra = 0
    fields = ["bio", "avatar", "skill_level", "phone_number"]
    can_delete = False


@admin.register(User)
class UserAdmin(ModelAdmin):
    list_display = [
        "email",
        "full_name",
        "role_badges",
        "is_active",
        "enrollment_count",
        "date_joined",
    ]
    list_filter = ["is_active", "is_staff", "is_superuser", "groups", "date_joined"]
    search_fields = ["email", "first_name", "last_name", "username"]
    ordering = ["-date_joined"]
    readonly_fields = ["date_joined", "last_login"]
    filter_horizontal = ["groups", "user_permissions"]
    inlines = [UserProfileInline]

    fieldsets = [
        (_("Account"), {"fields": ["email", "username", "password"]}),
        (_("Personal Info"), {"fields": ["first_name", "last_name"]}),
        (
            _("Permissions & Roles"),
            {
                "fields": [
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                ],
            },
        ),
        (
            _("Important Dates"),
            {"fields": ["date_joined", "last_login"], "classes": ["collapse"]},
        ),
    ]

    actions = [
        "activate_users",
        "deactivate_users",
        "make_instructor",
        "make_content_manager",
        export_as_csv,
    ]

    def full_name(self, obj):
        return obj.get_full_name() or obj.email
    full_name.short_description = _("Name")

    def role_badges(self, obj):
        badges = []
        if obj.is_superuser:
            badges.append('<span style="background:#DC2626;color:white;padding:2px 6px;border-radius:3px;font-size:10px;">ADMIN</span>')
        elif obj.is_staff:
            badges.append('<span style="background:#7C3AED;color:white;padding:2px 6px;border-radius:3px;font-size:10px;">STAFF</span>')
        for g in obj.groups.all()[:3]:
            badges.append(f'<span style="background:#2563EB;color:white;padding:2px 6px;border-radius:3px;font-size:10px;">{g.name.upper()}</span>')
        return format_html(" ".join(badges)) if badges else "-"
    role_badges.short_description = _("Roles")

    def enrollment_count(self, obj):
        from api.courses.models import CourseEnrollment
        count = CourseEnrollment.objects.filter(user=obj).count()
        return count
    enrollment_count.short_description = _("Enrollments")

    @action(description="Activate selected users")
    def activate_users(self, request, queryset):
        count = queryset.update(is_active=True)
        self.message_user(request, f"{count} users activated.")

    @action(description="Deactivate (suspend) selected users")
    def deactivate_users(self, request, queryset):
        count = queryset.filter(is_superuser=False).update(is_active=False)
        self.message_user(request, f"{count} users deactivated.")

    @action(description="Promote to Instructor role")
    def make_instructor(self, request, queryset):
        group, _ = Group.objects.get_or_create(name="Instructor")
        for user in queryset:
            user.groups.add(group)
            user.is_staff = True
            user.save(update_fields=["is_staff"])
        self.message_user(request, f"{queryset.count()} users promoted to Instructor.")

    @action(description="Promote to Content Manager role")
    def make_content_manager(self, request, queryset):
        group, _ = Group.objects.get_or_create(name="Content Manager")
        for user in queryset:
            user.groups.add(group)
            user.is_staff = True
            user.save(update_fields=["is_staff"])
        self.message_user(request, f"{queryset.count()} users made Content Managers.")
