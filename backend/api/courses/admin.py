# FILE: backend/api/courses/admin.py

from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin, TabularInline
from .models import (
    Course,
    CourseCategory,
    Card,
    CourseEnrollment,
    CardProgress,
    CourseReview,
    CourseMedia,
    Certificate,
    CertificateTemplate,
)

# ============================================================================
# INLINE ADMIN CLASSES
# ============================================================================


class CardInline(TabularInline):
    """Inline editor for cards within course admin"""

    model = Card
    extra = 0
    fields = [
        "card_id",
        "card_type",
        "title",
        "points",
        "order",
        "is_active",
        "is_preview",
    ]
    ordering = ["order", "card_type"]
    classes = ["collapse"]


class CourseMediaInline(TabularInline):
    """Inline editor for media files"""

    model = CourseMedia
    extra = 0
    fields = ["media_type", "title", "video_provider", "video_url", "file", "order"]
    ordering = ["order"]
    classes = ["collapse"]


# ============================================================================
# MAIN ADMIN CLASSES
# ============================================================================


@admin.register(CourseCategory)
class CourseCategoryAdmin(ModelAdmin):
    list_display = ["name", "parent", "order", "is_active", "course_count"]
    list_filter = ["is_active", "parent"]
    search_fields = ["name", "description"]
    prepopulated_fields = {"slug": ("name",)}
    ordering = ["order", "name"]

    def course_count(self, obj):
        count = obj.courses.filter(status="published").count()
        return format_html("<strong>{}</strong>", count)

    course_count.short_description = _("Published Courses")


@admin.register(Course)
class CourseAdmin(ModelAdmin):
    list_display = [
        "title",
        "category",
        "difficulty",
        "status",
        "is_featured",
        "price_display",
        "enrollment_count",
        "average_rating",
        "total_cards",
    ]
    list_filter = ["status", "difficulty", "is_featured", "category", "pricing_type"]
    search_fields = ["title", "description", "instructor__email"]
    prepopulated_fields = {"slug": ("title",)}

    fieldsets = [
        (
            _("Basic Information"),
            {"fields": ["title", "slug", "subtitle", "description", "instructor"]},
        ),
        (
            _("Categorization"),
            {"fields": ["category", "subcategory", "difficulty", "language"]},
        ),
        (_("Visual Assets"), {"fields": ["thumbnail", "cover_image"]}),
        (
            _("Course Details"),
            {
                "fields": [
                    "duration_hours",
                    "age_group",
                    "learning_outcomes",
                    "prerequisites",
                ]
            },
        ),
        (_("Pricing"), {"fields": ["pricing_type", "price"]}),
        (_("Publishing"), {"fields": ["status", "is_featured", "published_at"]}),
        (
            _("Statistics (Auto-Calculated)"),
            {
                "fields": [
                    "total_cards",
                    "total_points",
                    "enrollment_count",
                    "average_rating",
                ],
                "classes": ["collapse"],
            },
        ),
    ]

    inlines = [CardInline, CourseMediaInline]

    readonly_fields = [
        "total_cards",
        "total_points",
        "enrollment_count",
        "average_rating",
    ]

    actions = ["publish_courses", "unpublish_courses", "feature_courses"]

    def price_display(self, obj):
        if obj.pricing_type == "free":
            return format_html('<span style="color: green;">FREE</span>')
        return format_html("<strong>${}</strong>", obj.price)

    price_display.short_description = _("Price")

    def publish_courses(self, request, queryset):
        from django.utils import timezone

        count = queryset.update(status="published", published_at=timezone.now())
        self.message_user(request, f"{count} courses published.")

    publish_courses.short_description = _("Publish selected courses")

    def unpublish_courses(self, request, queryset):
        count = queryset.update(status="draft")
        self.message_user(request, f"{count} courses unpublished.")

    unpublish_courses.short_description = _("Unpublish selected courses")

    def feature_courses(self, request, queryset):
        count = queryset.update(is_featured=True)
        self.message_user(request, f"{count} courses featured.")

    feature_courses.short_description = _("Feature selected courses")


@admin.register(Card)
class CardAdmin(ModelAdmin):
    list_display = [
        "card_id",
        "course",
        "card_type_badge",
        "title",
        "points",
        "order",
        "is_active",
        "is_preview",
    ]
    list_filter = ["card_type", "is_active", "is_preview", "course"]
    search_fields = ["title", "content", "course__title"]
    ordering = ["course", "order"]

    fieldsets = [
        (_("Identification"), {"fields": ["course", "card_id", "card_type"]}),
        (_("Content"), {"fields": ["title", "content", "details"]}),
        (_("Settings"), {"fields": ["points", "order", "is_active", "is_preview"]}),
    ]

    def card_type_badge(self, obj):
        colors = {
            "knowledge": "#EF4444",
            "quiz": "#3B82F6",
            "action": "#10B981",
            "discussion": "#F59E0B",
            "power": "#1F2937",
        }
        color = colors.get(obj.card_type, "#666")
        return format_html(
            '<span style="background: {}; color: white; padding: 3px 8px; '
            'border-radius: 4px; font-weight: bold;">{}</span>',
            color,
            obj.get_card_type_display().upper(),
        )

    card_type_badge.short_description = _("Type")


@admin.register(CourseEnrollment)
class CourseEnrollmentAdmin(ModelAdmin):
    list_display = [
        "user",
        "course",
        "status",
        "progress_bar",
        "points_earned",
        "enrolled_at",
        "last_accessed_at",
    ]
    list_filter = ["status", "course", "enrolled_at"]
    search_fields = ["user__email", "course__title"]
    readonly_fields = [
        "progress_percentage",
        "cards_revealed",
        "points_earned",
        "enrolled_at",
        "last_accessed_at",
        "completed_at",
    ]

    def progress_bar(self, obj):
        percentage = obj.progress_percentage
        color = "#10B981" if percentage >= 100 else "#3B82F6"
        return format_html(
            '<div style="width: 100px; background: #e5e7eb; border-radius: 4px; overflow: hidden;">'
            '<div style="width: {}%; background: {}; height: 20px; text-align: center; '
            'color: white; font-size: 11px; line-height: 20px;">{:.0f}%</div></div>',
            percentage,
            color,
            percentage,
        )

    progress_bar.short_description = _("Progress")


@admin.register(CardProgress)
class CardProgressAdmin(ModelAdmin):
    list_display = ["enrollment", "card", "is_revealed", "is_completed", "revealed_at"]
    list_filter = ["is_revealed", "is_completed", "card__card_type"]
    search_fields = ["enrollment__user__email", "card__title"]
    readonly_fields = ["revealed_at", "completed_at"]


@admin.register(CourseReview)
class CourseReviewAdmin(ModelAdmin):
    list_display = ["user", "course", "rating_stars", "is_approved", "created_at"]
    list_filter = ["rating", "is_approved", "created_at"]
    search_fields = ["user__email", "course__title", "review_text"]
    readonly_fields = ["created_at", "updated_at"]

    actions = ["approve_reviews", "unapprove_reviews"]

    def rating_stars(self, obj):
        stars = "⭐" * obj.rating
        return format_html('<span style="font-size: 16px;">{}</span>', stars)

    rating_stars.short_description = _("Rating")

    def approve_reviews(self, request, queryset):
        count = queryset.update(is_approved=True)
        self.message_user(request, f"{count} reviews approved.")

    approve_reviews.short_description = _("Approve selected reviews")

    def unapprove_reviews(self, request, queryset):
        count = queryset.update(is_approved=False)
        self.message_user(request, f"{count} reviews hidden.")

    unapprove_reviews.short_description = _("Hide selected reviews")


@admin.register(CourseMedia)
class CourseMediaAdmin(ModelAdmin):
    list_display = ["title", "course", "media_type", "video_provider", "order"]
    list_filter = ["media_type", "video_provider", "course"]
    search_fields = ["title", "description", "course__title"]


# ============================================================================
# CERTIFICATE ADMIN CLASSES
# ============================================================================


@admin.register(CertificateTemplate)
class CertificateTemplateAdmin(ModelAdmin):
    """Admin for Certificate Templates"""

    list_display = [
        "name",
        "is_active",
        "is_default",
        "orientation",
        "usage_count",
        "updated_at",
    ]
    list_filter = ["is_active", "is_default", "orientation"]
    search_fields = ["name", "description"]
    readonly_fields = ["usage_count", "created_at", "updated_at"]

    fieldsets = (
        (
            "Template Info",
            {"fields": ("name", "description", "is_active", "is_default")},
        ),
        (
            "Design Settings",
            {
                "fields": (
                    "orientation",
                    "background_image",
                    "logo_image",
                    "signature_image",
                )
            },
        ),
        (
            "Colors",
            {
                "fields": ("primary_color", "secondary_color", "text_color"),
                "description": "Use hex color codes (e.g., #1E40AF)",
            },
        ),
        (
            "Text Content",
            {
                "fields": (
                    "title_text",
                    "congratulations_message",
                    "footer_text",
                    "signature_name",
                    "signature_title",
                )
            },
        ),
        ("Visual Elements", {"fields": ("show_trophy", "show_badge", "show_qr_code")}),
        (
            "Font Settings",
            {"fields": ("title_font_size", "name_font_size", "body_font_size")},
        ),
        (
            "Statistics",
            {
                "fields": ("usage_count", "created_at", "updated_at"),
                "classes": ("collapse",),
            },
        ),
    )

    actions = ["set_as_default", "activate_templates", "deactivate_templates"]

    def set_as_default(self, request, queryset):
        """Set selected template as default"""
        if queryset.count() != 1:
            self.message_user(
                request, "Please select exactly one template", level="ERROR"
            )
            return

        from .models import CertificateTemplate

        CertificateTemplate.objects.update(is_default=False)
        queryset.update(is_default=True)
        self.message_user(request, "Default template updated successfully")

    set_as_default.short_description = "Set as default template"

    def activate_templates(self, request, queryset):
        count = queryset.update(is_active=True)
        self.message_user(request, f"{count} template(s) activated")

    activate_templates.short_description = "Activate selected templates"

    def deactivate_templates(self, request, queryset):
        count = queryset.update(is_active=False)
        self.message_user(request, f"{count} template(s) deactivated")

    deactivate_templates.short_description = "Deactivate selected templates"


@admin.register(Certificate)
class CertificateAdmin(ModelAdmin):
    """Admin for Certificates"""

    list_display = [
        "certificate_id",
        "user_display",
        "course_display",
        "issued_date",
        "status_badge",
        "download_count",
    ]
    list_filter = ["issued_date", "is_revoked", "template"]
    search_fields = [
        "certificate_id",
        "user__email",
        "user__first_name",
        "user__last_name",
        "course__title",
        "verification_code",
    ]
    readonly_fields = [
        "certificate_id",
        "verification_code",
        "issued_date",
        "share_url",
        "download_count",
        "pdf_link",
    ]
    date_hierarchy = "issued_date"

    fieldsets = (
        (
            "Certificate Info",
            {
                "fields": (
                    "certificate_id",
                    "verification_code",
                    "issued_date",
                    "share_url",
                    "pdf_link",
                )
            },
        ),
        ("User & Course", {"fields": ("user", "course", "template")}),
        (
            "Completion Data",
            {
                "fields": (
                    "completion_date",
                    "final_score",
                    "total_xp_earned",
                    "time_spent_minutes",
                    "metadata",
                )
            },
        ),
        ("PDF File", {"fields": ("pdf_file", "download_count")}),
        (
            "Verification & Status",
            {"fields": ("is_public", "is_revoked", "revoked_reason", "revoked_date")},
        ),
    )

    actions = [
        "revoke_certificates",
        "unrevoke_certificates",
        "regenerate_certificates",
    ]

    def user_display(self, obj):
        """Display user with link"""
        url = reverse("admin:users_user_change", args=[obj.user.id])
        return format_html(
            '<a href="{}">{}</a>', url, obj.user.get_full_name() or obj.user.email
        )

    user_display.short_description = "User"

    def course_display(self, obj):
        """Display course with link"""
        url = reverse("admin:courses_course_change", args=[obj.course.id])
        return format_html('<a href="{}">{}</a>', url, obj.course.title)

    course_display.short_description = "Course"

    def status_badge(self, obj):
        """Display status badge"""
        if obj.is_revoked:
            return format_html(
                '<span style="color: red; font-weight: bold;">❌ REVOKED</span>'
            )
        return format_html(
            '<span style="color: green; font-weight: bold;">✅ VALID</span>'
        )

    status_badge.short_description = "Status"

    def pdf_link(self, obj):
        """Display download link for PDF"""
        if obj.pdf_file:
            return format_html(
                '<a href="{}" target="_blank" class="button">📄 Download PDF</a>',
                obj.pdf_file.url,
            )
        return "No PDF generated"

    pdf_link.short_description = "PDF File"

    def revoke_certificates(self, request, queryset):
        """Revoke selected certificates"""
        from django.utils import timezone

        count = queryset.update(
            is_revoked=True,
            revoked_reason="Revoked by admin",
            revoked_date=timezone.now(),
        )
        self.message_user(request, f"{count} certificate(s) revoked")

    revoke_certificates.short_description = "Revoke selected certificates"

    def unrevoke_certificates(self, request, queryset):
        """Un-revoke selected certificates"""
        count = queryset.update(is_revoked=False, revoked_reason="", revoked_date=None)
        self.message_user(request, f"{count} certificate(s) un-revoked")

    unrevoke_certificates.short_description = "Un-revoke selected certificates"

    def regenerate_certificates(self, request, queryset):
        """Regenerate certificate PDFs"""
        from services.certificate_service import get_certificate_service
        from .models import CourseEnrollment

        service = get_certificate_service()
        count = 0
        errors = 0

        for cert in queryset:
            try:
                # Delete old PDF
                if cert.pdf_file:
                    cert.pdf_file.delete(save=False)

                # Get enrollment
                enrollment = CourseEnrollment.objects.filter(
                    user=cert.user, course=cert.course
                ).first()

                # Regenerate
                service.generate_certificate(
                    user=cert.user, course=cert.course, enrollment=enrollment
                )
                count += 1
            except Exception as e:
                errors += 1
                self.message_user(
                    request,
                    f"Error regenerating {cert.certificate_id}: {str(e)}",
                    level="ERROR",
                )

        if count > 0:
            self.message_user(
                request, f"{count} certificate(s) regenerated successfully"
            )
        if errors > 0:
            self.message_user(
                request,
                f"{errors} certificate(s) failed to regenerate",
                level="WARNING",
            )

    regenerate_certificates.short_description = "Regenerate selected certificates"
