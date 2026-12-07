# FILE: backend/api/courses/admin.py

from django import forms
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
    CardExperience,
    CourseEnrollment,
    CardProgress,
    CourseReview,
    CourseMedia,
    Certificate,
    CertificateTemplate,
    CourseRequest,
    CourseBundle,
    CourseAssessment,
    AssessmentQuestion,
    AssessmentAttempt,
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
        "quality_badge",
        "is_featured",
        "bilingual_status",
        "price_display",
        "enrollment_count",
        "average_rating",
        "total_cards",
    ]
    list_filter = ["status", "learning_mode", "difficulty", "is_featured", "category", "pricing_type", "is_quality_reviewed"]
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
        (_("Pricing"), {"fields": ["pricing_type", "price", "currency"]}),
        (_("Publishing"), {"fields": ["status", "is_featured", "published_at", "learning_mode"]}),
        (_("SEO"), {
            "fields": ["meta_description", "meta_description_ar"],
            "classes": ["collapse"],
        }),
        (_("Statistics (Read-Only)"), {
            "fields": ["total_cards", "total_points", "enrollment_count", "average_rating"],
            "classes": ["collapse"],
        }),
        (_("Quality Assurance"), {
            "fields": ["quality_score", "is_quality_reviewed", "quality_issues"],
            "classes": ["collapse"],
        }),
    ]

    inlines = [CardInline, CourseMediaInline]
    readonly_fields = ["total_cards", "total_points", "enrollment_count", "average_rating", "quality_issues"]

    actions = [
        "publish_courses",
        "unpublish_courses",
        "feature_courses",
        "trigger_translation",
        "calculate_quality",
        "mark_quality_reviewed",
        export_as_csv,
    ]

    def quality_badge(self, obj):
        """Display quality score with colored badge"""
        score = obj.quality_score
        reviewed = obj.is_quality_reviewed

        if reviewed:
            icon = "✅"
        else:
            icon = ""

        # Color based on score
        if score >= 90:
            color = "#10B981"  # Green - Excellent
        elif score >= 70:
            color = "#3B82F6"  # Blue - Good
        elif score >= 50:
            color = "#F59E0B"  # Amber - Fair
        elif score > 0:
            color = "#EF4444"  # Red - Poor
        else:
            return format_html('<span style="color:#9CA3AF;">—</span>')

        return format_html(
            '<span style="background:{}; color:white; padding:3px 8px; border-radius:4px; font-weight:600; font-size:11px;">{} {}</span>',
            color, icon, score,
        )
    quality_badge.short_description = _("Quality")
    quality_badge.admin_order_field = "quality_score"

    def bilingual_status(self, obj):
        has_ar = bool(obj.title_ar and obj.description_ar)
        if has_ar:
            return format_html('<span style="color:green;">✅ EN+AR</span>')
        return format_html('<span style="color:orange;">⚠️ EN only</span>')
    bilingual_status.short_description = _("Languages")

    def price_display(self, obj):
        if obj.pricing_type == "free":
            return format_html('<span style="color: green;">FREE</span>')
        # Show the row's own currency (EGP base by default) — never a hardcoded '$'.
        currency = getattr(obj, "currency", None) or "EGP"
        return format_html("<strong>{} {}</strong>", currency, obj.price)
    price_display.short_description = _("Price")

    def save_model(self, request, obj, form, change):
        """A plain status edit to Published goes through the same quality gate."""
        if obj.status == "published" and "status" in form.changed_data:
            from services.quality_assurance_service import PublishBlocked, ensure_publishable
            if obj.pk:
                try:
                    ensure_publishable(obj)
                except PublishBlocked as blocked:
                    obj.status = type(obj).objects.filter(pk=obj.pk).values_list("status", flat=True).first() or "draft"
                    self.message_user(
                        request,
                        f"Not published: quality gate blocked it: {'; '.join(map(str, blocked.blocking_issues))}",
                        level="ERROR",
                    )
            else:
                obj.status = "draft"
                self.message_user(request, "New courses are saved as draft. Publish after adding cards.", level="WARNING")
        super().save_model(request, obj, form, change)

    @action(description="Publish selected courses")
    def publish_courses(self, request, queryset):
        from django.utils import timezone
        from services.quality_assurance_service import PublishBlocked, ensure_publishable
        count = 0
        for course in queryset:
            try:
                ensure_publishable(course)
            except PublishBlocked as blocked:
                self.message_user(
                    request,
                    f"Skipped '{course.title}': quality gate blocked publishing: {'; '.join(map(str, blocked.blocking_issues))}",
                    level="WARNING",
                )
                continue
            course.status = "published"
            course.published_at = timezone.now()
            course.save(update_fields=["status", "published_at"])
            count += 1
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

    @action(description="📊 Calculate quality scores")
    def calculate_quality(self, request, queryset):
        """Calculate quality scores for selected courses"""
        def calculate_course_quality(course):
            score = 0
            issues = []

            # Title (10 points)
            if course.title and course.title.strip():
                score += 5
            else:
                issues.append("Missing title")
            if course.title_ar and course.title_ar.strip():
                score += 5
            else:
                issues.append("Missing Arabic title")

            # Description (10 points)
            if course.description and len(course.description) >= 100:
                score += 5
            elif course.description:
                score += 3
                issues.append("Description too short")
            else:
                issues.append("Missing description")
            if course.description_ar and len(course.description_ar) >= 100:
                score += 5
            elif course.description_ar:
                score += 3
            else:
                issues.append("Missing Arabic description")

            # Thumbnail (10 points)
            if course.thumbnail:
                score += 10
            else:
                issues.append("Missing thumbnail")

            # Card Count (20 points)
            card_count = course.cards.filter(is_active=True).count()
            if card_count >= 20:
                score += 20
            elif card_count >= 10:
                score += 15
                issues.append(f"Low card count ({card_count})")
            elif card_count >= 5:
                score += 10
            else:
                issues.append(f"Critical: Only {card_count} cards")

            # Card Quality (30 points)
            cards = course.cards.filter(is_active=True)
            if cards.exists():
                ar_titles = cards.exclude(title_ar__isnull=True).exclude(title_ar='').count()
                ar_content = cards.exclude(content_ar__isnull=True).exclude(content_ar='').count()
                ar_title_ratio = ar_titles / card_count if card_count > 0 else 0
                ar_content_ratio = ar_content / card_count if card_count > 0 else 0

                if ar_title_ratio >= 0.9:
                    score += 10
                elif ar_title_ratio >= 0.5:
                    score += 5
                    issues.append(f"Incomplete Arabic card titles ({int(ar_title_ratio*100)}%)")

                if ar_content_ratio >= 0.9:
                    score += 10
                elif ar_content_ratio >= 0.5:
                    score += 5
                else:
                    issues.append(f"Most cards missing Arabic content")

                card_types = set(cards.values_list('card_type', flat=True))
                if len(card_types) >= 3:
                    score += 10
                elif len(card_types) >= 2:
                    score += 5

            # Metadata (10 points)
            if course.learning_outcomes or course.what_you_learn:
                score += 5
            if course.duration_hours > 0:
                score += 3
            if course.category:
                score += 2

            # Publishing (10 points)
            if course.status == 'published':
                score += 5
            if course.published_at:
                score += 5

            return min(score, 100), issues

        count = 0
        for course in queryset:
            score, issues = calculate_course_quality(course)
            course.quality_score = score
            course.quality_issues = issues
            course.save(update_fields=['quality_score', 'quality_issues'])
            count += 1

        self.message_user(request, f"Quality scores calculated for {count} courses.")

    @action(description="✅ Mark as quality reviewed")
    def mark_quality_reviewed(self, request, queryset):
        """Mark selected courses as quality reviewed"""
        count = queryset.update(is_quality_reviewed=True)
        self.message_user(request, f"{count} courses marked as quality reviewed.")


# ============================================================================
# CARDS
# ============================================================================


class CardAdminForm(forms.ModelForm):
    class Meta:
        model = Card
        fields = "__all__"

    def clean(self):
        cleaned = super().clean()
        course = cleaned.get("course")
        objectives = cleaned.get("objectives")
        if course and objectives:
            if any(o.course_id != course.pk for o in objectives):
                self.add_error(
                    "objectives", _("Objectives must belong to the card's course.")
                )
        return cleaned


@admin.register(Card)
class CardAdmin(ModelAdmin):
    form = CardAdminForm
    filter_horizontal = ["objectives"]
    raw_id_fields = ["concept"]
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
        (_("Learning links"), {"fields": ["objectives", "concept"]}),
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


@admin.register(CardExperience)
class CardExperienceAdmin(ModelAdmin):
    """P17 T4. The scene spec is checked by the T1 validator in the model clean()."""

    list_display = ("card", "status", "version", "updated_by", "updated_at")
    list_filter = ("status",)
    raw_id_fields = ("card",)
    readonly_fields = ("updated_by", "created_at", "updated_at")
    actions = ["publish_selected"]

    def save_model(self, request, obj, form, change):
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)

    # Superusers only. Each spec is validated again before it goes live.
    @admin.action(description="Publish selected card experiences")
    def publish_selected(self, request, queryset):
        from django.contrib import messages
        from services.scene_spec import validate_scene_spec

        if not request.user.is_superuser:
            self.message_user(request, "Only a super admin can publish.", level=messages.ERROR)
            return
        done = 0
        for exp in queryset.exclude(status=CardExperience.STATUS_PUBLISHED):
            errors = validate_scene_spec(exp.spec)
            if errors:
                self.message_user(request, f"{exp}: not published, {errors[0]}", level=messages.ERROR)
                continue
            exp.status = CardExperience.STATUS_PUBLISHED
            exp.updated_by = request.user
            exp.save(update_fields=["status", "updated_by", "updated_at"])
            done += 1
        self.message_user(request, f"{done} published.")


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

    @action(description="Reset progress to 0%%")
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
    list_display = ["name", "is_active", "is_default", "orientation", "preview_thumbnail", "usage_count", "updated_at"]
    list_filter = ["is_active", "is_default", "orientation"]
    search_fields = ["name", "description"]
    readonly_fields = ["usage_count", "created_at", "updated_at", "preview_html"]

    fieldsets = (
        ("Template Info", {"fields": ("name", "description", "is_active", "is_default")}),
        ("Design", {"fields": ("orientation", "background_image", "logo_image", "signature_image")}),
        ("Colors", {"fields": ("primary_color", "secondary_color", "text_color")}),
        ("Text", {"fields": ("title_text", "congratulations_message", "footer_text", "signature_name", "signature_title")}),
        ("Elements", {"fields": ("show_trophy", "show_badge", "show_qr_code")}),
        ("Fonts", {"fields": ("title_font_size", "name_font_size", "body_font_size")}),
        ("Preview", {"fields": ("preview_html",), "classes": ("collapse",)}),
        ("Stats", {"fields": ("usage_count", "created_at", "updated_at"), "classes": ("collapse",)}),
    )

    actions = ["set_as_default", "activate_templates", "deactivate_templates"]

    def preview_thumbnail(self, obj):
        if obj.background_image:
            return format_html(
                '<img src="{}" style="width:60px;height:40px;object-fit:cover;border-radius:4px;border:1px solid #e5e7eb;" />',
                obj.background_image.url
            )
        return format_html('<div style="width:60px;height:40px;background:#f3f4f6;border-radius:4px;display:flex;align-items:center;justify-content:center;color:#9ca3af;font-size:10px;">No BG</div>')
    preview_thumbnail.short_description = _("Preview")

    def preview_html(self, obj):
        """Generate an HTML preview of the certificate template"""
        if not obj.pk:
            return format_html('<span style="color:#9ca3af;">Save template to see preview</span>')
        
        primary = obj.primary_color or "#1e40af"
        secondary = obj.secondary_color or "#3b82f6"
        text_color = obj.text_color or "#1f2937"
        
        html = f'''
        <div style="border:2px solid #e5e7eb;border-radius:8px;overflow:hidden;max-width:600px;">
            <div style="background:{primary};color:white;padding:20px;text-align:center;">
                <div style="font-size:{obj.title_font_size or 24}px;font-weight:bold;">{obj.title_text or "Certificate of Completion"}</div>
            </div>
            <div style="padding:30px;text-align:center;background:linear-gradient(135deg,{secondary}11,{primary}11);">
                <div style="font-size:{obj.body_font_size or 14}px;color:{text_color};margin-bottom:15px;">
                    {obj.congratulations_message or "This is to certify that"}
                </div>
                <div style="font-size:{obj.name_font_size or 28}px;font-weight:bold;color:{primary};margin:15px 0;">
                    John Doe
                </div>
                <div style="font-size:{obj.body_font_size or 14}px;color:{text_color};">
                    has successfully completed the course
                </div>
                <div style="font-size:18px;font-weight:600;color:{secondary};margin:10px 0;">
                    Sample Course Title
                </div>
                <div style="margin-top:20px;padding-top:20px;border-top:1px solid #e5e7eb;">
                    <div style="font-weight:600;">{obj.signature_name or "Instructor Name"}</div>
                    <div style="font-size:12px;color:#6b7280;">{obj.signature_title or "Title"}</div>
                </div>
            </div>
        </div>
        '''
        return format_html(html)
    preview_html.short_description = _("Template Preview")

    @action(description="Set as default template")
    def set_as_default(self, request, queryset):
        if queryset.count() != 1:
            self.message_user(request, "Select exactly one template.", level="ERROR")
            return
        # update() skips save(), so enforce the approved-only rule here.
        if queryset.exclude(status=CertificateTemplate.STATUS_APPROVED).exists():
            self.message_user(
                request,
                "Only approved templates can be the default. Nothing was changed.",
                level="ERROR",
            )
            return
        CertificateTemplate.objects.update(is_default=False)
        queryset.update(is_default=True)
        self.message_user(request, "Default template updated.")

    def save_model(self, request, obj, form, change):
        # The edit form must not make a retired template live or default either.
        if obj.status != CertificateTemplate.STATUS_APPROVED:
            obj.is_active = False
            obj.is_default = False
        super().save_model(request, obj, form, change)

    @action(description="Activate selected templates")
    def activate_templates(self, request, queryset):
        if queryset.exclude(status=CertificateTemplate.STATUS_APPROVED).exists():
            self.message_user(
                request,
                "Only approved templates can be activated. Nothing was changed.",
                level="ERROR",
            )
            return
        count = queryset.update(is_active=True)
        self.message_user(request, f"{count} templates activated.")

    @action(description="Deactivate selected templates")
    def deactivate_templates(self, request, queryset):
        count = queryset.update(is_active=False)
        self.message_user(request, f"{count} templates deactivated.")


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


# ============================================================================
# COURSE REQUESTS
# ============================================================================


@admin.register(CourseRequest)
class CourseRequestAdmin(ModelAdmin):
    """
    Admin interface for Course Requests.
    
    Course requests are automatically created when Masar AI cannot find
    a suitable course for a user's learning goal.
    """
    
    list_display = [
        "title",
        "category",
        "status_badge",
        "priority_badge",
        "quality_score_display",
        "demand_count",
        "requested_by",
        "created_at",
    ]
    list_filter = ["status", "priority", "category", "difficulty", "created_at"]
    search_fields = ["title", "title_ar", "reason", "requested_by__email", "industry"]
    readonly_fields = [
        "conversation_context_display",
        "quality_score_display",
        "generation_progress_display",
        "created_at",
        "updated_at",
        "approved_at",
        "generated_at",
        "auto_approved",
    ]
    date_hierarchy = "created_at"
    
    fieldsets = [
        (_("Request Details"), {
            "fields": [
                "title", "title_ar", "category", "industry", "difficulty",
                "learning_objectives", "target_audience", "required_skills",
            ],
        }),
        (_("Reason & Context"), {
            "fields": ["reason", "conversation_context_display"],
            "classes": ["collapse"],
        }),
        (_("Status & Priority"), {
            "fields": ["status", "priority", "demand_count"],
        }),
        (_("Requester"), {
            "fields": ["requested_by"],
        }),
        (_("Generated Course"), {
            "fields": ["generated_course", "generated_at", "generation_progress_display"],
        }),
        (_("Quality Assessment"), {
            "fields": ["quality_score_display"],
            "classes": ["collapse"],
        }),
        (_("Admin Management"), {
            "fields": ["admin_notes", "auto_approved", "approved_at"],
            "classes": ["collapse"],
        }),
    ]
    
    actions = [
        "approve_requests",
        "approve_and_generate",
        "reject_requests",
        "generate_courses",
        "generate_single_course",
        "publish_generated_courses",
        "set_high_priority",
        "set_critical_priority",
    ]
    
    def status_badge(self, obj):
        """Display status with colored badge"""
        colors = {
            "pending": "#F59E0B",      # Amber
            "approved": "#10B981",     # Green
            "generating": "#3B82F6",   # Blue
            "generated": "#8B5CF6",    # Purple
            "published": "#059669",    # Emerald
            "rejected": "#EF4444",     # Red
        }
        color = colors.get(obj.status, "#6B7280")
        return format_html(
            '<span style="background:{}; color:white; padding:4px 10px; border-radius:6px; font-weight:600; font-size:11px;">{}</span>',
            color, obj.get_status_display(),
        )
    status_badge.short_description = _("Status")
    status_badge.admin_order_field = "status"
    
    def priority_badge(self, obj):
        """Display priority with colored badge"""
        colors = {
            "low": "#9CA3AF",       # Gray
            "medium": "#F59E0B",    # Amber
            "high": "#F97316",      # Orange
            "critical": "#DC2626",  # Red
        }
        color = colors.get(obj.priority, "#6B7280")
        return format_html(
            '<span style="background:{}; color:white; padding:3px 8px; border-radius:4px; font-weight:600; font-size:10px;">{}</span>',
            color, obj.get_priority_display().upper(),
        )
    priority_badge.short_description = _("Priority")
    priority_badge.admin_order_field = "priority"
    
    def conversation_context_display(self, obj):
        """Display conversation context as formatted JSON"""
        if not obj.conversation_context:
            return format_html('<span style="color:#9CA3AF;">No context available</span>')
        
        import json
        formatted = json.dumps(obj.conversation_context, indent=2, ensure_ascii=False)
        return format_html(
            '<pre style="background:#1F2937; color:#E5E7EB; padding:12px; border-radius:6px; overflow-x:auto; font-size:12px; max-height:300px;">{}</pre>',
            formatted,
        )
    conversation_context_display.short_description = _("Conversation Context")
    
    def generated_course_link(self, obj):
        """Link to generated course if exists"""
        if obj.generated_course:
            url = reverse("admin:courses_course_change", args=[obj.generated_course.id])
            return format_html(
                '<a href="{}" style="color:#10B981; font-weight:600;">→ {}</a>',
                url, obj.generated_course.title,
            )
        return format_html('<span style="color:#9CA3AF;">Not generated yet</span>')
    generated_course_link.short_description = _("Generated Course")
    
    def quality_score_display(self, obj):
        """Display quality score with visual indicator"""
        score_data = obj.quality_score
        if not score_data or not isinstance(score_data, dict):
            return format_html('<span style="color:#9CA3AF;">—</span>')
        
        total = score_data.get("total", 0)
        passed = score_data.get("passed", False)
        
        # Color based on score
        if total >= 85:
            color = "#10B981"  # Green
            icon = "✅"
        elif total >= 70:
            color = "#F59E0B"  # Amber
            icon = "⚠️"
        else:
            color = "#EF4444"  # Red
            icon = "❌"
        
        # Build detailed breakdown
        completeness = score_data.get("completeness", 0)
        balance = score_data.get("balance", 0)
        translations = score_data.get("translations", 0)
        
        details_html = f'''
        <div style="font-size:12px; color:#6B7280; margin-top:4px;">
            <div>Completeness: {completeness}/40</div>
            <div>Balance: {balance}/30</div>
            <div>Translations: {translations}/30</div>
        </div>
        '''
        
        return format_html(
            '<div style="font-weight:600;">{} <span style="color:{};">{}/100</span>{}</div>',
            icon, color, total, details_html
        )
    quality_score_display.short_description = _("Quality Score")
    
    def generation_progress_display(self, obj):
        """Display generation progress with visual bar"""
        progress = obj.generation_progress or 0
        status = obj.generation_status or ""
        
        if obj.status not in ["generating", "generated"]:
            return format_html('<span style="color:#9CA3AF;">—</span>')
        
        # Progress bar color
        if progress >= 100:
            color = "#10B981"  # Green
        elif progress >= 50:
            color = "#3B82F6"  # Blue
        else:
            color = "#F59E0B"  # Amber
        
        return format_html(
            '<div style="width:150px;">'
            '<div style="background:#E5E7EB; border-radius:4px; overflow:hidden; height:20px;">'
            '<div style="width:{}%; background:{}; height:100%; text-align:center; color:white; font-size:11px; font-weight:600;">{}%</div>'
            '</div>'
            '<div style="font-size:10px; color:#6B7280; margin-top:2px;">{}</div>'
            '</div>',
            progress, color, progress, status
        )
    generation_progress_display.short_description = _("Generation Progress")
    
    @action(description="🤖 Generate single course with AI")
    def generate_single_course(self, request, queryset):
        """
        Generate a single course with AI and redirect to progress view.
        This action is designed for generating one course at a time with detailed feedback.
        """
        if queryset.count() != 1:
            self.message_user(
                request,
                "Please select exactly one course request to generate.",
                level="WARNING"
            )
            return
        
        course_request = queryset.first()
        
        # Check if can be generated
        if course_request.status not in ["pending", "approved"]:
            self.message_user(
                request,
                f"Cannot generate: status is '{course_request.get_status_display()}'. Only pending or approved requests can be generated.",
                level="ERROR"
            )
            return
        
        # Approve if pending
        if course_request.status == "pending":
            course_request.approve(auto=False)
        
        # Start generation
        import django_rq
        from tasks.course_generation_tasks import generate_course_from_request
        
        course_request.start_generation()
        queue = django_rq.get_queue("default")
        job = queue.enqueue(generate_course_from_request, course_request.id, request.user.id)
        
        self.message_user(
            request,
            f"🚀 Course generation started for '{course_request.title}'. "
            f"Job ID: {job.id}. The course will be generated in the background.",
        )
    
    @action(description="✅ Approve selected requests")
    def approve_requests(self, request, queryset):
        """Approve selected course requests"""
        from django.utils import timezone
        count = 0
        for req in queryset.filter(status="pending"):
            req.approve(auto=False)
            count += 1
        self.message_user(request, f"{count} course requests approved.")
    
    @action(description="🚀 Approve & Generate courses (one-click)")
    def approve_and_generate(self, request, queryset):
        """
        One-click action: Approve pending requests and immediately queue for generation.
        This is the primary workflow for admins to quickly generate courses.
        """
        import django_rq
        from tasks.course_generation_tasks import generate_course_from_request
        
        queue = django_rq.get_queue("default")
        pending = queryset.filter(status="pending")
        approved = queryset.filter(status="approved")
        
        approved_count = 0
        queued_count = 0
        
        # Approve pending requests
        for req in pending:
            req.approve(auto=False)
            approved_count += 1
        
        # Queue all approved (including newly approved) for generation
        all_approved = queryset.filter(status="approved")
        for req in all_approved:
            req.start_generation()
            queue.enqueue(generate_course_from_request, req.id, request.user.id)
            queued_count += 1
        
        if approved_count > 0 and queued_count > 0:
            self.message_user(
                request,
                f"✅ Approved {approved_count} requests and queued {queued_count} for generation.",
            )
        elif queued_count > 0:
            self.message_user(
                request,
                f"🚀 {queued_count} course generation jobs queued.",
            )
        else:
            self.message_user(
                request,
                "No pending or approved requests to process.",
                level="WARNING"
            )
    
    @action(description="❌ Reject selected requests")
    def reject_requests(self, request, queryset):
        """Reject selected course requests"""
        count = 0
        for req in queryset.filter(status__in=["pending", "approved"]):
            req.reject(reason="Rejected by admin")
            count += 1
        self.message_user(request, f"{count} course requests rejected.")
    
    @action(description="🤖 Generate courses for approved requests")
    def generate_courses(self, request, queryset):
        """Trigger AI course generation for approved requests via background queue"""
        import django_rq
        from tasks.course_generation_tasks import generate_course_from_request

        queue = django_rq.get_queue("default")
        approved = queryset.filter(status="approved")
        count = 0
        for req in approved:
            req.start_generation()
            queue.enqueue(generate_course_from_request, req.id, request.user.id)
            count += 1

        self.message_user(
            request,
            f"{count} course generation jobs queued. Courses will be generated in the background."
        )
    
    @action(description="📢 Publish generated courses")
    def publish_generated_courses(self, request, queryset):
        """
        Publish courses that have been generated (status='generated').
        This makes the course visible in the catalog and notifies the requester.
        """
        from django.utils import timezone
        from api.courses.models import Course
        
        generated = queryset.filter(status="generated")
        published_count = 0
        skipped = 0

        from services.quality_assurance_service import PublishBlocked, ensure_publishable

        for req in generated:
            if req.generated_course:
                course = req.generated_course
                try:
                    ensure_publishable(course)
                except PublishBlocked as blocked:
                    skipped += 1
                    self.message_user(
                        request,
                        f"Skipped '{course.title}': quality gate blocked publishing: "
                        f"{'; '.join(map(str, blocked.blocking_issues))}",
                        level="WARNING",
                    )
                    continue
                course.status = "published"
                course.published_at = timezone.now()
                course.save(update_fields=["status", "published_at"])
                req.mark_published()
                published_count += 1

        if published_count > 0:
            msg = f"📢 {published_count} courses published and now visible in the catalog."
            if skipped:
                msg += f" {skipped} skipped by the quality gate."
            self.message_user(request, msg)
        else:
            self.message_user(
                request,
                "No generated courses to publish. Select requests with status 'Generated'.",
                level="WARNING"
            )
    
    @action(description="🔥 Set priority to High")
    def set_high_priority(self, request, queryset):
        """Set priority to high for selected requests"""
        count = queryset.update(priority="high")
        self.message_user(request, f"{count} requests set to High priority.")
    
    @action(description="🚨 Set priority to Critical")
    def set_critical_priority(self, request, queryset):
        """Set priority to critical for selected requests"""
        count = queryset.update(priority="critical")
        self.message_user(request, f"{count} requests set to Critical priority.")


# ============================================================================
# COURSE BUNDLES
# ============================================================================


@admin.register(CourseBundle)
class CourseBundleAdmin(ModelAdmin):
    """Admin interface for Course Bundles"""

    list_display = [
        "title",
        "user",
        "course_count",
        "skill_level",
        "is_active",
        "is_official",
        "show_on_landing",
        "price_display",
        "enrolled_at",
    ]
    list_filter = ["is_active", "is_official", "show_on_landing", "skill_level", "pricing_type", "created_at"]
    search_fields = ["title", "title_ar", "user__email", "user__first_name", "user__last_name"]
    readonly_fields = ["enrolled_at", "created_at", "updated_at", "ai_conversation_context"]
    filter_horizontal = ["courses"]

    fieldsets = [
        (
            _("Basic Information"),
            {
                "fields": [
                    "title",
                    "title_ar",
                    "description",
                    "description_ar",
                    "user",
                    "is_active",
                    "is_official",
                    "show_on_landing",
                ]
            },
        ),
        (
            _("Courses"),
            {
                "fields": ["courses"],
            },
        ),
        (
            _("Learning Context"),
            {
                "fields": [
                    "skill_level",
                    "learning_goal",
                    "ai_conversation_context",
                ]
            },
        ),
        (
            _("Pricing"),
            {
                "fields": ["pricing_type", "price", "currency"],
            },
        ),
        (
            _("Metadata"),
            {
                "fields": ["enrolled_at", "created_at", "updated_at"],
                "classes": ["collapse"],
            },
        ),
    ]

    def course_count(self, obj):
        """Display number of courses in bundle"""
        return obj.courses.count()
    course_count.short_description = _("Courses")

    def price_display(self, obj):
        """Display bundle price"""
        if obj.pricing_type == "free":
            return format_html('<span style="color: green;">FREE</span>')
        symbol = obj.currency or "EGP"  # currency code, never a hardcoded '$'
        return format_html("<strong>{} {}</strong>", symbol, obj.price)
    price_display.short_description = _("Price")

    @action(description="✅ Activate selected bundles")
    def activate_bundles(self, request, queryset):
        """Activate selected bundles"""
        count = queryset.update(is_active=True)
        self.message_user(request, f"{count} bundles activated.")

    @action(description="❌ Deactivate selected bundles")
    def deactivate_bundles(self, request, queryset):
        """Deactivate selected bundles"""
        count = queryset.update(is_active=False)
        self.message_user(request, f"{count} bundles deactivated.")

# ============================================================================
# EXCEL IMPORT ACTION
# ============================================================================

from django.contrib import admin
from django.shortcuts import render, redirect
from django.urls import path
from django import forms

try:
    import openpyxl
except ImportError:
    openpyxl = None

class ExcelImportForm(forms.Form):
    excel_file = forms.FileField(label='Excel File')

@admin.action(description="Import from Excel template")
def import_excel_action(modeladmin, request, queryset):
    return redirect('admin:import_excel')

# Add to CourseAdmin
CourseAdmin.actions = list(CourseAdmin.actions or []) + [import_excel_action]

# Custom admin view for Excel upload
class ExcelImportView:
    def excel_import_view(self, request):
        if request.method == 'POST':
            form = ExcelImportForm(request.POST, request.FILES)
            if form.is_valid():
                excel_file = request.FILES['excel_file']
                # Process file
                from django.core.management import call_command
                import tempfile
                with tempfile.NamedTemporaryFile(delete=False) as tmp:
                    tmp.write(excel_file.read())
                    tmp.flush()
                    call_command('import_from_excel', tmp.name)
                self.message_user(request, "Import successful!")
                return redirect('..')
        else:
            form = ExcelImportForm()
        
        return render(request, 'admin/excel_import.html', {'form': form})


# ============================================================================
# ASSESSMENT ADMIN
# ============================================================================


class AssessmentQuestionInline(TabularInline):
    model = AssessmentQuestion
    extra = 0
    fields = ('order', 'question_type', 'difficulty', 'question_text', 'points', 'is_active')
    readonly_fields = ('question_type', 'difficulty')
    ordering = ('order',)


@admin.register(CourseAssessment)
class CourseAssessmentAdmin(ModelAdmin):
    list_display = ('course', 'passing_score', 'max_attempts', 'question_count', 'is_active', 'generated_at')
    list_filter = ('is_active',)
    search_fields = ('course__title',)
    inlines = [AssessmentQuestionInline]
    fieldsets = (
        (None, {'fields': ('course', 'title', 'title_ar', 'description', 'description_ar')}),
        ('Settings', {'fields': ('passing_score', 'max_attempts', 'time_limit_minutes', 'question_count', 'shuffle_questions', 'shuffle_options', 'show_correct_answers')}),
        ('Status', {'fields': ('is_active', 'generated_at')}),
    )


@admin.register(AssessmentAttempt)
class AssessmentAttemptAdmin(ModelAdmin):
    list_display = ('user', 'assessment', 'attempt_number', 'status', 'score', 'passed', 'started_at')
    list_filter = ('status', 'passed')
    search_fields = ('user__email', 'assessment__course__title')
    readonly_fields = ('user', 'assessment', 'attempt_number', 'answers', 'questions_presented', 'score', 'correct_answers', 'started_at', 'submitted_at')
