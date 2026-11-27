"""
Comprehensive User Admin - Full user management with roles, profiles, enrollments.
"""

from django.contrib import admin
from django.contrib.auth.models import Group
from django.contrib.admin.sites import NotRegistered
from django.core.exceptions import PermissionDenied
from django.db import models
from django.utils import timezone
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
    # avatar and phone_number are not UserProfile fields; they crashed the page.
    fields = ["bio", "avatar_url", "skill_level"]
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
    search_fields = ["email", "first_name", "last_name"]
    ordering = ["-date_joined"]
    readonly_fields = ["date_joined", "last_login"]
    filter_horizontal = ["groups", "user_permissions"]
    inlines = [UserProfileInline]

    fieldsets = [
        # User has no username field (username = None); listing it made the
        # change page raise FieldError for everyone.
        (_("Account"), {"fields": ["email", "password"]}),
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
        "send_reengagement",
        "view_activity_summary",
        export_as_csv,
    ]

    # T-32: only a superuser may change rights. Django's LogEntry is the record
    # of admin edits (written by the admin in the same transaction); do not add
    # a second writer.
    PROTECTED_FIELDS = (
        "password", "is_active", "is_staff", "is_superuser", "groups", "user_permissions",
        # email stays read-only too: a changed email plus a password reset would
        # take over a higher-rights account.
        "email",
    )
    SUPERUSER_ONLY_ACTIONS = ("activate_users", "make_instructor", "make_content_manager")

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        if not request.user.is_superuser:
            fields += [f for f in self.PROTECTED_FIELDS if f not in fields]
        return fields

    def get_actions(self, request):
        actions = super().get_actions(request)
        if not request.user.is_superuser:
            for name in self.SUPERUSER_ONLY_ACTIONS:
                actions.pop(name, None)
        return actions

    def has_change_permission(self, request, obj=None):
        if obj is not None and obj.is_superuser and not request.user.is_superuser:
            return False
        return super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        if obj is not None and obj.is_superuser and not request.user.is_superuser:
            return False
        return super().has_delete_permission(request, obj)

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
        if not request.user.is_superuser:
            raise PermissionDenied
        count = queryset.update(is_active=True)
        self.message_user(request, f"{count} users activated.")

    @action(description="Deactivate (suspend) selected users")
    def deactivate_users(self, request, queryset):
        count = queryset.filter(is_superuser=False).update(is_active=False)
        self.message_user(request, f"{count} users deactivated.")

    @action(description="Promote to Instructor role")
    def make_instructor(self, request, queryset):
        if not request.user.is_superuser:
            raise PermissionDenied
        group, _ = Group.objects.get_or_create(name="Instructor")
        for user in queryset:
            user.groups.add(group)
            user.is_staff = True
            user.save(update_fields=["is_staff"])
        self.message_user(request, f"{queryset.count()} users promoted to Instructor.")

    @action(description="Promote to Content Manager role")
    def make_content_manager(self, request, queryset):
        if not request.user.is_superuser:
            raise PermissionDenied
        group, _ = Group.objects.get_or_create(name="Content Manager")
        for user in queryset:
            user.groups.add(group)
            user.is_staff = True
            user.save(update_fields=["is_staff"])
        self.message_user(request, f"{queryset.count()} users made Content Managers.")

    @action(description="📧 Send re-engagement email to inactive users")
    def send_reengagement(self, request, queryset):
        """Send re-engagement emails to selected inactive users"""
        import django_rq
        from tasks.notification_tasks import send_reengagement_email

        queue = django_rq.get_queue("default")
        count = 0
        for user in queryset.filter(is_active=True):
            if user.last_login:
                days = (timezone.now() - user.last_login).days
                if days >= 3:
                    queue.enqueue(send_reengagement_email, user.id, days)
                    count += 1
        self.message_user(request, f"Re-engagement emails queued for {count} users.")

    @action(description="📊 View activity summary")
    def view_activity_summary(self, request, queryset):
        """Show activity summary for selected users"""
        from api.courses.models import CourseEnrollment
        from api.gamification.models import XPTransaction

        summaries = []
        for user in queryset[:10]:
            enrollments = CourseEnrollment.objects.filter(user=user).count()
            completed = CourseEnrollment.objects.filter(user=user, status="completed").count()
            total_xp = XPTransaction.objects.filter(user=user).aggregate(
                total=models.Sum("amount")
            )["total"] or 0
            summaries.append(
                f"{user.email}: {enrollments} enrolled, {completed} completed, {total_xp} XP"
            )

        msg = " | ".join(summaries) if summaries else "No users selected."
        self.message_user(request, msg)


class SuperuserOnlyModelAdmin(ModelAdmin):
    """Group edits grant rights, so only a superuser may see or change them (T-32)."""

    def _only_superuser(self, request):
        return bool(request.user.is_active and request.user.is_superuser)

    def has_module_permission(self, request):
        return self._only_superuser(request)

    def has_view_permission(self, request, obj=None):
        return self._only_superuser(request)

    def has_add_permission(self, request):
        return self._only_superuser(request)

    def has_change_permission(self, request, obj=None):
        return self._only_superuser(request)

    def has_delete_permission(self, request, obj=None):
        return self._only_superuser(request)


# Permission has no admin page in this project, so nothing to restrict there.
try:
    admin.site.unregister(Group)
except NotRegistered:
    pass


@admin.register(Group)
class GroupAdmin(SuperuserOnlyModelAdmin):
    search_fields = ["name"]
    filter_horizontal = ["permissions"]
