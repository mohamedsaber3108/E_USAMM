"""
Onboarding & Tour Configuration Admin
"""

from django.contrib import admin
from django.urls import path
from django.template.response import TemplateResponse
from django.utils.html import format_html
from django.db.models import F
from import_export import resources, fields
from import_export.admin import ImportExportModelAdmin
from import_export.widgets import ForeignKeyWidget

from .models import OnboardingStep, TourAnalytics, TourConfig, OnboardingQuiz, LearningPath, CourseRelationship


# ============================================================================
# Import/Export Resources
# ============================================================================


class OnboardingStepResource(resources.ModelResource):
    """Resource for importing/exporting OnboardingStep."""

    class Meta:
        model = OnboardingStep
        import_id_fields = ("id",)
        fields = (
            "id",
            "tour_name",
            "order",
            "variant",
            "is_active",
            "title",
            "title_ar",
            "description",
            "description_ar",
            "target_selector",
            "masar_expression",
            "masar_gesture",
            "next_trigger",
            "auto_advance_delay",
            "spotlight_padding",
            "tooltip_position",
            "action_hint",
            "media_type",
            "media_url",
            "views_count",
            "completions_count",
            "skips_count",
            "notes",
            "tags",
        )


class TourAnalyticsResource(resources.ModelResource):
    """Resource for importing/exporting TourAnalytics."""

    class Meta:
        model = TourAnalytics
        import_id_fields = ("id",)
        fields = (
            "id",
            "tour_name",
            "variant",
            "user",
            "session_id",
            "started_at",
            "completed_at",
            "last_step_index",
            "total_steps",
            "status",
            "total_duration_seconds",
            "avg_time_per_step",
            "step_progress",
            "device_type",
            "platform",
            "language",
        )


# ============================================================================
# Admin Classes
# ============================================================================


@admin.register(OnboardingStep)
class OnboardingStepAdmin(ImportExportModelAdmin):
    """Admin for OnboardingStep with drag-to-reorder support."""

    resource_class = OnboardingStepResource

    list_display = [
        "tour_name",
        "order",
        "variant",
        "title",
        "is_active",
        "views_count",
        "completions_count",
        "skips_count",
        "created_at",
    ]

    list_filter = [
        "tour_name",
        "variant",
        "is_active",
        "masar_expression",
        "masar_gesture",
        "next_trigger",
    ]

    search_fields = [
        "title",
        "title_ar",
        "description",
        "description_ar",
        "tour_name",
    ]

    readonly_fields = [
        "views_count",
        "completions_count",
        "skips_count",
        "created_at",
        "updated_at",
    ]

    fieldsets = (
        (
            "Tour Configuration",
            {
                "fields": (
                    "tour_name",
                    "order",
                    "variant",
                    "is_active",
                )
            },
        ),
        (
            "Content",
            {
                "fields": (
                    "title",
                    "title_ar",
                    "description",
                    "description_ar",
                )
            },
        ),
        (
            "Target & Spotlight",
            {
                "fields": (
                    "target_selector",
                    "spotlight_padding",
                    "tooltip_position",
                )
            },
        ),
        (
            "Masar Character",
            {
                "fields": (
                    "masar_expression",
                    "masar_gesture",
                )
            },
        ),
        (
            "Step Behavior",
            {
                "fields": (
                    "next_trigger",
                    "auto_advance_delay",
                    "action_hint",
                )
            },
        ),
        (
            "Media (Optional)",
            {
                "fields": (
                    "media_type",
                    "media_url",
                )
            },
        ),
        (
            "Analytics",
            {
                "fields": (
                    "views_count",
                    "completions_count",
                    "skips_count",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            "Metadata",
            {
                "fields": (
                    "notes",
                    "tags",
                ),
                "classes": ("collapse",),
            },
        ),
    )

    ordering = ["tour_name", "order"]

    def get_urls(self):
        """Add custom URL for reordering steps."""
        urls = super().get_urls()
        custom_urls = [
            path(
                "reorder/",
                self.admin_site.admin_view(self.reorder_view),
                name="onboarding_onboardingstep_reorder",
            ),
        ]
        return custom_urls + urls

    def reorder_view(self, request):
        """Handle step reordering via AJAX."""
        if request.method == "POST":
            step_id = request.POST.get("step_id")
            new_order = request.POST.get("new_order")
            tour_name = request.POST.get("tour_name")

            if step_id and new_order and tour_name:
                step = OnboardingStep.objects.get(id=step_id)
                old_order = step.order

                # Adjust other steps in the same tour
                if old_order < int(new_order):
                    OnboardingStep.objects.filter(
                        tour_name=tour_name,
                        order__gt=old_order,
                        order__lte=new_order,
                    ).update(order=F("order") - 1)
                else:
                    OnboardingStep.objects.filter(
                        tour_name=tour_name,
                        order__gte=new_order,
                        order__lt=old_order,
                    ).update(order=F("order") + 1)

                step.order = int(new_order)
                step.save()

                return TemplateResponse(
                    request,
                    "admin/onboarding/reorder_success.html",
                    {"success": True},
                )

        return TemplateResponse(
            request,
            "admin/onboarding/reorder.html",
            {
                "steps": OnboardingStep.objects.all().order_by("tour_name", "order"),
            },
        )


@admin.register(TourAnalytics)
class TourAnalyticsAdmin(ImportExportModelAdmin):
    """Admin for TourAnalytics with summary view."""

    resource_class = TourAnalyticsResource

    list_display = [
        "tour_name",
        "variant",
        "user",
        "session_id",
        "status",
        "total_steps",
        "last_step_index",
        "total_duration_seconds",
        "created_at",
    ]

    list_filter = [
        "tour_name",
        "variant",
        "status",
        "device_type",
        "platform",
        "language",
    ]

    search_fields = [
        "session_id",
        "user__email",
    ]

    readonly_fields = [
        "started_at",
        "completed_at",
        "total_duration_seconds",
        "avg_time_per_step",
        "step_progress",
        "created_at",
    ]

    fieldsets = (
        (
            "Tour Information",
            {
                "fields": (
                    "tour_name",
                    "variant",
                    "status",
                )
            },
        ),
        (
            "User Session",
            {
                "fields": (
                    "user",
                    "session_id",
                )
            },
        ),
        (
            "Progress",
            {
                "fields": (
                    "total_steps",
                    "last_step_index",
                    "started_at",
                    "completed_at",
                    "total_duration_seconds",
                )
            },
        ),
        (
            "Step Progress",
            {
                "fields": ("step_progress",),
                "classes": ("collapse",),
            },
        ),
        (
            "Device Info",
            {
                "fields": (
                    "device_type",
                    "platform",
                    "language",
                ),
                "classes": ("collapse",),
            },
        ),
    )

    def get_queryset(self, request):
        """Optimize queryset with user prefetch."""
        return super().get_queryset(request).select_related("user")


@admin.register(TourConfig)
class TourConfigAdmin(admin.ModelAdmin):
    """Admin for TourConfig singleton."""

    def has_add_permission(self, request):
        """Prevent adding multiple TourConfig instances."""
        return False

    def has_delete_permission(self, request, obj=None):
        """Prevent deleting TourConfig."""
        return False

    def get_urls(self):
        """Add custom URL for analytics dashboard."""
        urls = super().get_urls()
        custom_urls = [
            path(
                "analytics/",
                self.admin_site.admin_view(self.analytics_view),
                name="onboarding_tourconfig_analytics",
            ),
        ]
        return custom_urls + urls

    def analytics_view(self, request):
        """Display tour analytics dashboard."""
        from django.db.models import Count, Avg

        # Get tour summaries
        tour_summaries = TourAnalytics.objects.values(
            "tour_name", "variant"
        ).annotate(
            total_starts=Count("id"),
            total_completions=Count("id", filter=models.Q(status="completed")),
            avg_duration=Avg("total_duration_seconds"),
        )

        # Get overall stats
        total_tours = TourAnalytics.objects.count()
        total_completed = TourAnalytics.objects.filter(status="completed").count()
        completion_rate = (total_completed / total_tours * 100) if total_tours > 0 else 0

        # Get device breakdown
        device_stats = TourAnalytics.objects.values("device_type").annotate(
            count=Count("id")
        )

        context = {
            **self.admin_site.each_context(request),
            "title": "Tour Analytics Dashboard",
            "tour_summaries": list(tour_summaries),
            "total_tours": total_tours,
            "total_completed": total_completed,
            "completion_rate": round(completion_rate, 2),
            "device_stats": list(device_stats),
        }

        return TemplateResponse(
            request,
            "admin/onboarding/analytics_dashboard.html",
            context,
        )

    def changelist_view(self, request, extra_context=None):
        """Override to show analytics link in changelist."""
        extra_context = extra_context or {}
        extra_context["analytics_url"] = "onboarding_tourconfig_analytics"
        return super().changelist_view(request, extra_context=extra_context)

    def has_change_permission(self, request, obj=None):
        """Allow changing only the singleton config."""
        return True


@admin.register(OnboardingQuiz)
class OnboardingQuizAdmin(admin.ModelAdmin):
    """Admin for OnboardingQuiz."""

    list_display = [
        "user",
        "skill_level",
        "primary_goal",
        "hours_per_week",
        "is_completed",
        "completed_at",
    ]

    list_filter = [
        "skill_level",
        "primary_goal",
        "is_completed",
    ]

    search_fields = [
        "user__email",
    ]

    readonly_fields = [
        "completed_at",
        "created_at",
        "updated_at",
    ]

    fieldsets = (
        (
            "User Information",
            {
                "fields": (
                    "user",
                    "is_completed",
                    "completed_at",
                )
            },
        ),
        (
            "Profile",
            {
                "fields": (
                    "skill_level",
                    "experience_type",
                    "primary_goal",
                    "hours_per_week",
                    "learning_pace",
                    "preferred_style",
                    "selected_domain",
                )
            },
        ),
        (
            "Responses",
            {
                "fields": ("responses",),
                "classes": ("collapse",),
            },
        ),
        (
            "Specific Interests",
            {
                "fields": ("specific_interests",),
                "classes": ("collapse",),
            },
        ),
    )


@admin.register(LearningPath)
class LearningPathAdmin(admin.ModelAdmin):
    """Admin for LearningPath."""

    list_display = [
        "user",
        "title",
        "path_type",
        "is_active",
        "is_accepted",
        "total_courses",
        "estimated_weeks",
        "progress_percentage",
        "created_at",
    ]

    list_filter = [
        "path_type",
        "is_active",
        "is_accepted",
    ]

    search_fields = [
        "user__email",
        "title",
    ]

    readonly_fields = [
        "progress_percentage",
        "created_at",
        "updated_at",
    ]

    fieldsets = (
        (
            "User & Quiz",
            {
                "fields": (
                    "user",
                    "quiz",
                )
            },
        ),
        (
            "Path Information",
            {
                "fields": (
                    "title",
                    "title_ar",
                    "description",
                    "description_ar",
                    "goal_summary",
                    "goal_summary_ar",
                )
            },
        ),
        (
            "Path Structure",
            {
                "fields": (
                    "path_data",
                    "estimated_weeks",
                    "total_courses",
                    "total_hours",
                )
            },
        ),
        (
            "Status",
            {
                "fields": (
                    "is_active",
                    "is_accepted",
                    "progress_percentage",
                )
            },
        ),
        (
            "Path Type",
            {
                "fields": ("path_type",),
            },
        ),
    )


@admin.register(CourseRelationship)
class CourseRelationshipAdmin(admin.ModelAdmin):
    """Admin for CourseRelationship."""

    list_display = [
        "source_course",
        "relationship_type",
        "target_course",
        "strength",
    ]

    list_filter = [
        "relationship_type",
    ]

    search_fields = [
        "source_course__title",
        "target_course__title",
    ]

    fieldsets = (
        (
            "Relationship",
            {
                "fields": (
                    "source_course",
                    "target_course",
                    "relationship_type",
                )
            },
        ),
        (
            "Strength",
            {
                "fields": ("strength",),
            },
        ),
    )