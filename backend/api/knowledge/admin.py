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
    Concept,
    ConceptRelationship,
    CourseConceptMap,
    SourceDocument,
    SourceChunk,
    RightsError,
    CertificationBlueprint,
    BlueprintMapping,
)


class _ReadOnlyAdmin(ModelAdmin):
    """List and view only. Blueprints load from the fixture or the service."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(CertificationBlueprint)
class CertificationBlueprintAdmin(_ReadOnlyAdmin):
    list_display = ["vendor", "exam_code", "version", "title", "domain_count"]
    search_fields = ["vendor", "exam_code", "title"]

    def domain_count(self, obj):
        return len(obj.domains)
    domain_count.short_description = "Domains"


@admin.register(BlueprintMapping)
class BlueprintMappingAdmin(_ReadOnlyAdmin):
    list_display = ["blueprint", "domain_code", "content_type", "object_id"]
    list_filter = ["blueprint", "content_type"]


@admin.register(SourceDocument)
class SourceDocumentAdmin(ModelAdmin):
    """View only. Documents come from the ingest service, never from the admin form."""
    list_display = ["id", "source", "title", "is_active", "content_hash", "created_at"]
    list_filter = ["is_active"]
    search_fields = ["title", "source__title"]
    readonly_fields = [
        "source", "title", "text", "content_hash", "is_active",
        "created_at", "updated_at",
    ]

    def has_add_permission(self, request):
        return False


@admin.register(SourceChunk)
class SourceChunkAdmin(ModelAdmin):
    """View only. Chunks come from the ingest service."""
    list_display = ["id", "document", "order", "heading_path", "tokens", "is_active"]
    list_filter = ["is_active"]
    search_fields = ["heading_path"]
    readonly_fields = [
        "document", "order", "text", "heading_path", "tokens", "checksum",
        "is_active", "created_at", "updated_at",
    ]

    def has_add_permission(self, request):
        return False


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
    list_filter = ["source_type", "credibility", "is_active", "collection", "license"]
    search_fields = ["title", "title_ar", "authors", "description", "isbn_doi", "license"]
    filter_horizontal = ["tags"]
    readonly_fields = [
        "created_at", "updated_at",
        "rights_reviewed_by", "rights_reviewed_at", "ingestion_revoked_at",
    ]
    actions = ["mark_rights_reviewed"]

    @admin.action(description="Mark rights reviewed (stamps me and the time)")
    def mark_rights_reviewed(self, request, queryset):
        done = 0
        for source in queryset:
            try:
                source.mark_rights_reviewed(request.user)
                done += 1
            except RightsError as exc:
                self.message_user(request, f"{source.title}: {exc}", level="error")
        if done:
            self.message_user(request, f"{done} source(s) marked as rights reviewed.")

    fieldsets = (
        (None, {
            "fields": ("title", "title_ar", "source_type", "credibility")
        }),
        ("Source Authority", {
            "fields": ("authority_tier", "recency_decay_domain"),
        }),
        ("Publication Info", {
            "fields": ("authors", "publisher", "publication_date", "isbn_doi", "url", "license")
        }),
        ("Content", {
            "fields": ("description", "description_ar", "key_topics", "language")
        }),
        ("Rights (P15)", {
            "fields": (
                "allowed_use", "visibility", "license_url", "rights_note",
                "vendor", "doc_version", "rights_reviewed_by", "rights_reviewed_at",
                "ingestion_revoked_at",
            )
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


# ============================================================================
# Concept Graph admin (Phase 1.3) — real CRUD, no fake/decorative controls.
# ============================================================================

class ConceptRelationshipInline(admin.TabularInline):
    model = ConceptRelationship
    fk_name = "source_concept"
    extra = 1
    fields = ["target_concept", "relationship_type", "strength"]


@admin.register(Concept)
class ConceptAdmin(ModelAdmin):
    list_display = ["name_en", "name_ar", "domain", "terminology", "created_at"]
    list_filter = ["domain"]
    search_fields = ["name_en", "name_ar", "description"]
    autocomplete_fields = ["terminology"]
    inlines = [ConceptRelationshipInline]


@admin.register(ConceptRelationship)
class ConceptRelationshipAdmin(ModelAdmin):
    list_display = ["source_concept", "relationship_type", "target_concept", "strength"]
    list_filter = ["relationship_type"]
    search_fields = ["source_concept__name_en", "target_concept__name_en"]
    autocomplete_fields = ["source_concept", "target_concept"]


@admin.register(CourseConceptMap)
class CourseConceptMapAdmin(ModelAdmin):
    list_display = ["concept", "content_type", "object_id", "coverage_depth", "created_at"]
    list_filter = ["coverage_depth", "content_type"]
    search_fields = ["concept__name_en"]
    autocomplete_fields = ["concept"]
