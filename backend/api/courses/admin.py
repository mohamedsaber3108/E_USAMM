# FILE: backend/api/courses/admin.py

from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin, TabularInline, StackedInline
from unfold.decorators import action
from api.core.export import export_as_csv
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
# INLINES
# ============================================================================


class CardInline(TabularInline):
    model = Card
    extra = 0
    fields = ["card_id", "card_type", "title", "title_ar", "points", "order", "is_active", "is_preview"]
    ordering = ["order", "card_type"]
    classes = ["collapse"]


class CourseMediaInline(TabularInline):
    model = CourseMedia
    extra = 0
    fields = ["media_type", "title", "video_provider", "video_url", "file", "order"]
    ordering = ["order"]
    classes = ["collapse"]


# ============================================================================
# CATEGORIES
# ============================================================================


@admin.register(CourseCategory)
class CourseCategoryAdmin(ModelAdmin):
    list_display = ["name", "name_ar", "parent", "order", "is_active", "course_count"]
    list_filter = ["is_active", "parent"]
    search_fields = ["name", "name_ar", "description"]
    prepopulated_fields = {"slug": ("name",)}
    ordering = ["order", "name"]

    fieldsets = [
        (_("English"), {"fields": ["name", "slug", "description"]}),
        (_("Arabic (العربية)"), {"fields": ["name_ar", "description_ar"]}),
        (_("Settings"), {"fields": ["parent", "icon", "order", "is_active"]}),
    ]

    def course_count(self, obj):
        count = obj.courses.filter(status="published").count()
        return format_html("<strong>{}</strong>", count)
    course_count.short_description = _("Courses")


# ============================================================================
# COURSES
# ============================================================================


@admin.register(Course)
class CourseAdmin(ModelAdmin):
    list_display = [
        "title",
        "category",
        "difficulty",
        "status",
        "is_featured",
        "bilingual_status",
        "price_display",
        "enrollment_count",
        "average_rating",
        "total_cards",
    ]
    list_filter = ["status", "difficulty", "is_featured", "category", "pricing_type"]
    search_fields = ["title", "title_ar", "description", "instructor__email"]
    prepopulated_fields = {"slug": ("title",)}

    fieldsets = [
        (_("English Content"), {
            "fields": ["title", "slug", "subtitle", "description"],
        }),
        (_("Arabic Content (العربية)"), {
            "fields": ["title_ar", "subtitle_ar", "description_ar"],
            "classes": ["collapse"],
        }),
        (_("Categorization"), {
            "fields": ["category", "subcategory", "difficulty", "language", "instructor"],
        }),
        (_("Visual Assets"), {"fields": ["thumbnail", "cover_image"]}),
        (_("Course Details"), {
            "fields": ["duration_hours", "age_group", "learning_outcomes", "prerequisites", "skills_covered"],
        }),
        (_("Pricing"), {"fields": ["pricing_type", "price"]}),
        (_("Publishing"), {"fields": ["status", "is_featured", "published_at"]}),
        (_("SEO"), {
            "fields": ["meta_description", "meta_description_ar"],
            "classes": ["collapse"],
        }),
        (_("Statistics (Read-Only)"), {
            "fields": ["total_cards", "total_points", "enrollment_count", "average_rating"],
            "classes": ["collapse"],
        }),
    ]

    inlines = [CardInline, CourseMediaInline]
    readonly_fields = ["total_cards", "total_points", "enrollment_count", "average_rating"]

    actions = [
        "publish_courses",
        "unpublish_courses",
        "feature_courses",
        "trigger_translation",
        export_as_csv,
    ]

    def bilingual_status(self, obj):
        has_ar = bool(obj.title_ar and obj.description_ar)
        if has_ar:
            return format_html('<span style="color:green;">✅ EN+AR</span>')
        return format_html('<span style="color:orange;">⚠️ EN only</span>')
    bilingual_status.short_description = _("Languages")

    def price_display(self, obj):
        if obj.pricing_type == "free":
            return format_html('<span style="color: green;">FREE</span>')
        return format_html("<strong>${}</strong>", obj.price)
    price_display.short_description = _("Price")

    @action(description="Publish selected courses")
    def publish_courses(self, request, queryset):
        from django.utils import timezone
        count = queryset.update(status="published", published_at=timezone.now())
        self.message_user(request, f"{count} courses published.")

    @action(description="Unpublish selected courses")
    def unpublish_courses(self, request, queryset):
        count = queryset.update(status="draft")
        self.message_user(request, f"{count} courses unpublished.")

    @action(description="Feature selected courses")
    def feature_courses(self, request, queryset):
        count = queryset.update(is_featured=True)
        self.message_user(request, f"{count} courses featured.")

    @action(description="🌐 Trigger Arabic translation for selected")
    def trigger_translation(self, request, queryset):
        from api.translation.engine import translate_course_async
        count = 0
        for course in queryset:
            translate_course_async(course.id, triggered_by="admin_action")
            count += 1
        self.message_user(request, f"Translation queued for {count} courses.")


# ============================================================================
# CARDS
# ============================================================================


@admin.register(Card)
class CardAdmin(ModelAdmin):
    list_display = [
        "card_id",
        "course",
        "card_type_badge",
        "title",
        "bilingual_badge",
        "points",
        "order",
        "is_active",
        "is_preview",
    ]
    list_filter = ["card_type", "is_active", "is_preview", "course"]
    search_fields = ["title", "title_ar", "content", "course__title"]
    ordering = ["course", "order"]

    fieldsets = [
        (_("Identification"), {"fields": ["course", "card_id", "card_type"]}),
        (_("English Content"), {"fields": ["title", "content", "details"]}),
        (_("Arabic Content (العربية)"), {
            "fields": ["title_ar", "content_ar", "details_ar"],
            "classes": ["collapse"],
        }),
        (_("Settings"), {"fields": ["points", "order", "is_active", "is_preview"]}),
    ]

    actions = ["translate_cards"]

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
            '<span style="background:{}; color:white; padding:3px 8px; border-radius:4px; font-weight:bold;">{}</span>',
            color, obj.get_card_type_display().upper(),
        )
    card_type_badge.short_description = _("Type")

    def bilingual_badge(self, obj):
        if obj.title_ar and obj.content_ar:
            return format_html('<span style="color:green;">✅</span>')
        return format_html('<span style="color:orange;">—</span>')
    bilingual_badge.short_description = _("AR")

    @action(description="🌐 Trigger Arabic translation for selected cards' courses")
    def translate_cards(self, request, queryset):
        from api.translation.engine import translate_course_async
        course_ids = set(queryset.values_list("course_id", flat=True))
        for cid in course_ids:
            translate_course_async(cid, triggered_by="admin_card_action")
        self.message_user(request, f"Translation queued for {len(course_ids)} courses.")


# ============================================================================
# ENROLLMENTS
# ============================================================================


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
        "progress_percentage", "cards_revealed", "points_earned",
        "enrolled_at", "last_accessed_at", "completed_at",
    ]

    actions = ["mark_completed", "reset_progress"]

    def progress_bar(self, obj):
        pct = obj.progress_percentage
        color = "#10B981" if pct >= 100 else "#3B82F6"
        return format_html(
            '<div style="width:100px;background:#e5e7eb;border-radius:4px;overflow:hidden;">'
            '<div style="width:{}%;background:{};height:20px;text-align:center;color:white;font-size:11px;line-height:20px;">{:.0f}%</div></div>',
            pct, color, pct,
        )
    progress_bar.short_description = _("Progress")

    @action(description="Mark as completed")
    def mark_completed(self, request, queryset):
        from django.utils import timezone
        count = queryset.update(status="completed", completed_at=timezone.now(), progress_percentage=100)
        self.message_user(request, f"{count} enrollments marked completed.")

    @action(description="Reset progress to 0%")
    def reset_progress(self, request, queryset):
        for enrollment in queryset:
            CardProgress.objects.filter(enrollment=enrollment).delete()
            enrollment.progress_percentage = 0
            enrollment.cards_revealed = 0
            enrollment.points_earned = 0
            enrollment.status = "active"
            enrollment.completed_at = None
            enrollment.save()
        self.message_user(request, f"{queryset.count()} enrollments reset.")


@admin.register(CardProgress)
class CardProgressAdmin(ModelAdmin):
    list_display = ["enrollment", "card", "is_revealed", "is_completed", "is_correct", "revealed_at"]
    list_filter = ["is_revealed", "is_completed", "is_correct", "card__card_type"]
    search_fields = ["enrollment__user__email", "card__title"]
    readonly_fields = ["revealed_at", "completed_at"]


# ============================================================================
# REVIEWS
# ============================================================================


@admin.register(CourseReview)
class CourseReviewAdmin(ModelAdmin):
    list_display = ["user", "course", "rating_stars", "is_approved", "created_at"]
    list_filter = ["rating", "is_approved", "created_at"]
    search_fields = ["user__email", "course__title", "review_text"]
    readonly_fields = ["created_at", "updated_at"]
    actions = ["approve_reviews", "reject_reviews"]

    def rating_stars(self, obj):
        return format_html('<span style="font-size:16px;">{}</span>', "⭐" * obj.rating)
    rating_stars.short_description = _("Rating")

    @action(description="Approve selected reviews")
    def approve_reviews(self, request, queryset):
        count = queryset.update(is_approved=True)
        self.message_user(request, f"{count} reviews approved.")

    @action(description="Reject selected reviews")
    def reject_reviews(self, request, queryset):
        count = queryset.update(is_approved=False)
        self.message_user(request, f"{count} reviews hidden.")


@admin.register(CourseMedia)
class CourseMediaAdmin(ModelAdmin):
    list_display = ["title", "course", "media_type", "video_provider", "order"]
    list_filter = ["media_type", "video_provider", "course"]
    search_fields = ["title", "course__title"]


# ============================================================================
# CERTIFICATES
# ============================================================================


@admin.register(CertificateTemplate)
class CertificateTemplateAdmin(ModelAdmin):
    list_display = ["name", "is_active", "is_default", "orientation", "usage_count", "updated_at"]
    list_filter = ["is_active", "is_default", "orientation"]
    search_fields = ["name", "description"]
    readonly_fields = ["usage_count", "created_at", "updated_at"]

    fieldsets = (
        ("Template Info", {"fields": ("name", "description", "is_active", "is_default")}),
        ("Design", {"fields": ("orientation", "background_image", "logo_image", "signature_image")}),
        ("Colors", {"fields": ("primary_color", "secondary_color", "text_color")}),
        ("Text", {"fields": ("title_text", "congratulations_message", "footer_text", "signature_name", "signature_title")}),
        ("Elements", {"fields": ("show_trophy", "show_badge", "show_qr_code")}),
        ("Fonts", {"fields": ("title_font_size", "name_font_size", "body_font_size")}),
        ("Stats", {"fields": ("usage_count", "created_at", "updated_at"), "classes": ("collapse",)}),
    )

    actions = ["set_as_default"]

    @action(description="Set as default template")
    def set_as_default(self, request, queryset):
        if queryset.count() != 1:
            self.message_user(request, "Select exactly one template.", level="ERROR")
            return
        CertificateTemplate.objects.update(is_default=False)
        queryset.update(is_default=True)
        self.message_user(request, "Default template updated.")


@admin.register(Certificate)
class CertificateAdmin(ModelAdmin):
    list_display = ["certificate_id", "user_link", "course_link", "issued_date", "status_badge", "download_count"]
    list_filter = ["issued_date", "is_revoked", "template"]
    search_fields = ["certificate_id", "user__email", "course__title", "verification_code"]
    readonly_fields = ["certificate_id", "verification_code", "issued_date", "share_url", "download_count"]
    date_hierarchy = "issued_date"

    fieldsets = (
        ("Certificate", {"fields": ("certificate_id", "verification_code", "issued_date", "share_url")}),
        ("User & Course", {"fields": ("user", "course", "template")}),
        ("Completion", {"fields": ("completion_date", "final_score", "total_xp_earned", "time_spent_minutes", "metadata")}),
        ("PDF", {"fields": ("pdf_file", "download_count")}),
        ("Status", {"fields": ("is_public", "is_revoked", "revoked_reason", "revoked_date")}),
    )

    actions = ["revoke_certificates", "unrevoke_certificates"]

    def user_link(self, obj):
        url = reverse("admin:users_user_change", args=[obj.user.id])
        return format_html('<a href="{}">{}</a>', url, obj.user.email)
    user_link.short_description = "User"

    def course_link(self, obj):
        url = reverse("admin:courses_course_change", args=[obj.course.id])
        return format_html('<a href="{}">{}</a>', url, obj.course.title[:30])
    course_link.short_description = "Course"

    def status_badge(self, obj):
        if obj.is_revoked:
            return format_html('<span style="color:red;font-weight:bold;">❌ REVOKED</span>')
        return format_html('<span style="color:green;font-weight:bold;">✅ VALID</span>')
    status_badge.short_description = "Status"

    @action(description="Revoke selected certificates")
    def revoke_certificates(self, request, queryset):
        from django.utils import timezone
        count = queryset.update(is_revoked=True, revoked_reason="Revoked by admin", revoked_date=timezone.now())
        self.message_user(request, f"{count} certificates revoked.")

    @action(description="Un-revoke selected certificates")
    def unrevoke_certificates(self, request, queryset):
        count = queryset.update(is_revoked=False, revoked_reason="", revoked_date=None)
        self.message_user(request, f"{count} certificates restored.")
