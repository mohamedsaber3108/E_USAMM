from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import (
    SourceTag,
    SourceCollection,
    KnowledgeSource,
    ContentCitation,
    QualityStandard,
    SourceScoreModifier,
    PromptVersion,
    GenerationAudit,
)


@admin.register(SourceTag)
class SourceTagAdmin(ModelAdmin):
    list_display = ["name", "name_ar", "slug"]
    search_fields = ["name", "name_ar"]
    prepopulated_fields = {"slug": ("name",)}


class KnowledgeSourceInline(admin.TabularInline):
    model = KnowledgeSource
    extra = 0
    fields = ["title", "source_type", "credibility", "authors", "url", "is_active"]
    show_change_link = True


@admin.register(SourceCollection)
class SourceCollectionAdmin(ModelAdmin):
    list_display = ["title", "domain", "source_count", "is_active", "created_at"]
    list_filter = ["is_active", "domain"]
    search_fields = ["title", "title_ar", "description"]
    prepopulated_fields = {"slug": ("title",)}
    inlines = [KnowledgeSourceInline]

    def source_count(self, obj):
        return obj.sources.count()
    source_count.short_description = "Sources"


@admin.register(KnowledgeSource)
class KnowledgeSourceAdmin(ModelAdmin):
    list_display = [
        "title", "source_type", "credibility", "authors",
        "collection", "is_active", "created_at"
    ]
    list_filter = ["source_type", "credibility", "is_active", "collection"]
    search_fields = ["title", "title_ar", "authors", "description", "isbn_doi"]
    filter_horizontal = ["tags"]
    readonly_fields = ["created_at", "updated_at"]

    fieldsets = (
        (None, {
            "fields": ("title", "title_ar", "source_type", "credibility")
        }),
        ("Source Authority", {
            "fields": ("authority_tier", "recency_decay_domain"),
        }),
        ("Publication Info", {
            "fields": ("authors", "publisher", "publication_date", "isbn_doi", "url")
        }),
        ("Content", {
            "fields": ("description", "description_ar", "key_topics", "language")
        }),
        ("Organization", {
            "fields": ("collection", "tags", "is_active", "added_by")
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",)
        }),
    )


@admin.register(ContentCitation)
class ContentCitationAdmin(ModelAdmin):
    list_display = ["source", "content_type", "object_id", "citation_context", "created_at"]
    list_filter = ["content_type"]
    search_fields = ["source__title", "quote", "citation_context"]
    raw_id_fields = ["source"]


@admin.register(QualityStandard)
class QualityStandardAdmin(ModelAdmin):
    list_display = [
        "domain", "min_sources_per_course", "min_quality_score",
        "required_minimum_tier", "require_peer_review", "max_ai_temperature"
    ]
    list_filter = ["require_peer_review", "required_minimum_tier"]


@admin.register(SourceScoreModifier)
class SourceScoreModifierAdmin(ModelAdmin):
    list_display = ["source", "modifier_type", "value", "created_at"]
    list_filter = ["modifier_type"]
    search_fields = ["source__title", "rationale"]
    readonly_fields = ["created_at"]


@admin.register(PromptVersion)
class PromptVersionAdmin(ModelAdmin):
    list_display = ["task", "version", "is_active", "created_by", "created_at"]
    list_filter = ["task", "is_active"]
    search_fields = ["prompt_template", "changelog"]
    readonly_fields = ["created_at", "updated_at"]


@admin.register(GenerationAudit)
class GenerationAuditAdmin(ModelAdmin):
    list_display = [
        "id", "content_type", "model_id", "status",
        "quality_score", "generation_time_ms", "created_at"
    ]
    list_filter = ["status", "model_id", "content_type"]
    search_fields = ["model_id", "review_notes"]
    readonly_fields = [
        "content_type", "object_id", "prompt_version", "model_id",
        "temperature", "max_tokens", "input_tokens", "output_tokens",
        "generation_time_ms", "quality_score", "metadata", "created_at"
    ]
    date_hierarchy = "created_at"

    fieldsets = (
        ("Content", {
            "fields": ("content_type", "object_id", "prompt_version")
        }),
        ("Generation Parameters", {
            "fields": ("model_id", "temperature", "max_tokens", "input_tokens", "output_tokens", "generation_time_ms")
        }),
        ("Review", {
            "fields": ("status", "quality_score", "reviewed_by", "reviewed_at", "review_notes")
        }),
        ("Metadata", {
            "fields": ("metadata", "created_at"),
            "classes": ("collapse",)
        }),
    )
