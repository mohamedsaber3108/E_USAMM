# FILE: backend/api/courses/admin.py

from django.contrib import admin
from django.utils.html import format_html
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

    actions = [
        "publish_courses",
        "unpublish_courses",
        "feature_courses",
        "unfeature_courses",
        "duplicate_courses",
    ]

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

    def unfeature_courses(self, request, queryset):
        count = queryset.update(is_featured=False)
        self.message_user(request, f"{count} courses unfeatured.")

    unfeature_courses.short_description = _("Unfeature selected courses")

    def duplicate_courses(self, request, queryset):
        """Duplicate selected courses with their cards."""
        duplicated_count = 0
        cards_count = 0

        for course in queryset:
            # Create a copy of the course
            original_slug = course.slug
            original_title = course.title

            # Generate unique slug for duplicate
            base_slug = f"{original_slug}-copy"
            new_slug = base_slug
            counter = 1
            while Course.objects.filter(slug=new_slug).exists():
                new_slug = f"{base_slug}-{counter}"
                counter += 1

            # Create duplicate course
            course.pk = None
            course.id = None
            course.slug = new_slug
            course.title = f"{original_title} (Copy)"
            course.status = "draft"
            course.is_featured = False
            course.enrollment_count = 0
            course.average_rating = "0.00"
            course.save()

            # Duplicate cards
            original_course = Course.objects.get(slug=original_slug)
            for card in original_course.cards.all():
                card.pk = None
                card.id = None
                card.course = course
                card.save()
                cards_count += 1

            duplicated_count += 1

        self.message_user(
            request,
            f"{duplicated_count} courses duplicated with {cards_count} total cards.",
        )

    duplicate_courses.short_description = _("Duplicate selected courses")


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
    date_hierarchy = "enrolled_at"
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
    list_display = ["name", "is_default", "is_active", "orientation"]
    list_filter = ["is_default", "is_active", "orientation"]
    search_fields = ["name"]
    ordering = ["-is_default", "name"]


@admin.register(Certificate)
class CertificateAdmin(ModelAdmin):
    list_display = [
        "certificate_id",
        "user_display",
        "course_display",
        "is_valid",
        "issued_at",
    ]
    list_filter = ["is_valid", "issued_at", "template"]
    search_fields = [
        "certificate_id",
        "enrollment__user__email",
        "enrollment__course__title",
    ]
    date_hierarchy = "issued_at"
    readonly_fields = ["certificate_id", "issued_at", "enrollment"]
    ordering = ["-issued_at"]

    def user_display(self, obj):
        return obj.enrollment.user.email

    user_display.short_description = _("User")

    def course_display(self, obj):
        return obj.enrollment.course.title

    course_display.short_description = _("Course")

    actions = [
        "revoke_certificates",
        "restore_certificates",
        "regenerate_certificates",
        "download_certificates_zip",
    ]

    def revoke_certificates(self, request, queryset):
        from django.utils import timezone

        count = queryset.filter(is_valid=True).update(
            is_valid=False,
            revoked_at=timezone.now(),
            revoke_reason="Administratively revoked",
        )
        self.message_user(request, f"{count} certificates revoked.")

    revoke_certificates.short_description = _("Revoke selected certificates")

    def restore_certificates(self, request, queryset):
        count = queryset.filter(is_valid=False).update(
            is_valid=True, revoked_at=None, revoke_reason=""
        )
        self.message_user(request, f"{count} certificates restored.")

    restore_certificates.short_description = _("Restore selected certificates")

    def regenerate_certificates(self, request, queryset):
        """Regenerate PDF for selected certificates."""
        from services.certificate_service import get_certificate_service
        import logging

        logger = logging.getLogger(__name__)
        certificate_service = get_certificate_service()

        success_count = 0
        error_count = 0

        for cert in queryset.filter(is_valid=True):
            try:
                pdf_content = certificate_service._generate_pdf(
                    cert, cert.enrollment.user, cert.enrollment.course
                )
                if pdf_content:
                    from django.core.files.base import ContentFile

                    filename = f"certificate_{cert.certificate_id}.pdf"
                    cert.pdf_file.save(filename, ContentFile(pdf_content), save=True)
                    success_count += 1
                else:
                    error_count += 1
            except Exception as e:
                logger.error(
                    f"Failed to regenerate certificate {cert.certificate_id}: {e}"
                )
                error_count += 1

        if success_count > 0:
            self.message_user(
                request, f"{success_count} certificates regenerated successfully."
            )
        if error_count > 0:
            self.message_user(
                request,
                f"{error_count} certificates failed to regenerate.",
                level="WARNING",
            )

    regenerate_certificates.short_description = _(
        "Regenerate PDF for selected certificates"
    )

    def download_certificates_zip(self, request, queryset):
        """Download selected certificates as a ZIP file."""
        import zipfile
        import io
        from django.http import HttpResponse

        # Filter to only valid certificates with PDF files
        certs = queryset.filter(is_valid=True).exclude(pdf_file="")

        if not certs.exists():
            self.message_user(
                request,
                "No certificates with PDF files available to download.",
                level="WARNING",
            )
            return

        # Create in-memory ZIP file
        zip_buffer = io.BytesIO()

        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
            for cert in certs:
                if cert.pdf_file:
                    # Read the PDF file content
                    try:
                        pdf_content = cert.pdf_file.open("rb").read()
                        # Create unique filename
                        filename = (
                            f"{cert.certificate_id}_{cert.enrollment.user.email}.pdf"
                        )
                        zip_file.writestr(filename, pdf_content)
                    except Exception:
                        continue

        zip_buffer.seek(0)

        # Create response
        response = HttpResponse(zip_buffer.getvalue(), content_type="application/zip")
        response["Content-Disposition"] = (
            'attachment; filename="certificates_export.zip"'
        )
        return response

    download_certificates_zip.short_description = _("Download selected as ZIP")
