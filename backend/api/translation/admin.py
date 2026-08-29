"""
Translation Pipeline Admin - Unfold integration.
"""

from django.contrib import admin
from unfold.admin import ModelAdmin
from unfold.decorators import action
from .models import TranslationJob, TranslationGlossary


@admin.register(TranslationJob)
class TranslationJobAdmin(ModelAdmin):
    list_display = ["content_type", "object_id", "status", "triggered_by", "retry_count", "created_at"]
    list_filter = ["status", "content_type", "triggered_by", "flagged_for_review"]
    search_fields = ["object_id"]
    readonly_fields = ["fields_translated", "error_message"]

    actions = ["retry_failed_jobs", "translate_all_courses"]

    @action(description="Retry failed translation jobs")
    def retry_failed_jobs(self, request, queryset):
        from .engine import translate_course_async
        count = 0
        for job in queryset.filter(status="failed", retry_count__lt=3):
            translate_course_async(job.object_id, triggered_by="manual_retry")
            count += 1
        self.message_user(request, f"Queued {count} jobs for retry.")

    @action(description="Translate ALL courses missing Arabic content")
    def translate_all_courses(self, request, queryset):
        from api.courses.models import Course
        from .engine import translate_course_async

        courses = Course.objects.filter(
            status="published", title_ar=""
        ) | Course.objects.filter(
            status="published", description_ar=""
        )
        count = 0
        for course in courses.distinct()[:50]:  # Max 50 at a time
            translate_course_async(course.id, triggered_by="bulk")
            count += 1
        self.message_user(request, f"Queued {count} courses for translation.")


@admin.register(TranslationGlossary)
class TranslationGlossaryAdmin(ModelAdmin):
    list_display = ["term_en", "term_ar", "context", "domain", "render_mode", "authority_tier"]
    search_fields = ["term_en", "term_ar", "abbreviation_en"]
    list_filter = ["context", "render_mode", "authority_tier", "domain"]
    readonly_fields = ["source_uri", "source_license"]
