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
    ChunkDuplicate,
    RightsError,
    CertificationBlueprint,
    BlueprintMapping,
    Term,
)


@admin.register(Term)
class TermAdmin(ModelAdmin):
    """P17 T9 termbase. No data is seeded."""

    list_display = ("en", "ar", "domain", "keep_english_in_parentheses")
    list_filter = ("domain", "keep_english_in_parentheses")
    search_fields = ("en", "ar", "ar_variants")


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
        "is_active", "embedding_model", "embedded_at", "created_at", "updated_at",
    ]
    exclude = ["embedding"]  # a long list of numbers: not shown, not editable

    def has_add_permission(self, request):
        return False


@admin.register(ChunkDuplicate)
class ChunkDuplicateAdmin(ModelAdmin):
    """View only. Chunks left out as duplicates (P15-S2-T02): ids and numbers, no text."""
    list_display = ["id", "document", "order", "kind", "similarity", "matched_chunk", "created_at"]
    list_filter = ["kind"]
    readonly_fields = [
        "document", "order", "checksum", "kind", "similarity", "matched_chunk",
        "created_at", "updated_at",
    ]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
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
        "collection", "is_active", "fetch_error", "created_at"
    ]

    @admin.display(description="Last fetch error / آخر خطأ في الجلب")
    def fetch_error(self, obj):
        return obj.last_fetch_error or "-"
    list_filter = ["source_type", "credibility", "is_active", "collection", "license"]
    search_fields = ["title", "title_ar", "authors", "description", "isbn_doi", "license"]
    filter_horizontal = ["tags"]
    readonly_fields = [
        "created_at", "updated_at",
        "rights_reviewed_by", "rights_reviewed_at", "ingestion_revoked_at",
        "last_fetched_at", "fetch_etag", "fetch_last_modified",
        "last_fetch_error", "last_fetch_error_at",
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
        ("URL fetch / جلب الرابط", {
            "fields": (
                "last_fetched_at", "last_fetch_error", "last_fetch_error_at",
                "fetch_etag", "fetch_last_modified",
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
        "generation_time_ms", "quality_score", "metadata", "created_at",
        "reviewed_by", "reviewed_at",
    ]
    date_hierarchy = "created_at"

    def get_form(self, request, obj=None, **kwargs):
        """Validate with the signed-in user as reviewer, so the form rule sees who approves."""
        form_class = super().get_form(request, obj, **kwargs)
        user = request.user

        class ReviewerAwareForm(form_class):
            def _post_clean(self):
                if self.cleaned_data.get("status") == "approved" and (
                    self.instance.reviewed_by_id is None or "status" in self.changed_data
                ):
                    self.instance.reviewed_by = user
                super()._post_clean()

        return ReviewerAwareForm

    def save_model(self, request, obj, form, change):
        """The reviewer is always the signed-in user; the model enforces who may approve."""
        from django.contrib import messages
        from django.core.exceptions import ValidationError
        from django.utils import timezone

        if obj.status == "approved" and (not change or "status" in form.changed_data):
            obj.reviewed_by = request.user
            obj.reviewed_at = timezone.now()
        try:
            super().save_model(request, obj, form, change)
        except ValidationError as exc:
            # Error only: response_change and log_change skip the "changed successfully" parts.
            request._approval_refused = True
            self.message_user(request, " ".join(exc.messages), level=messages.ERROR)

    def log_change(self, request, obj, message):
        if getattr(request, "_approval_refused", False):
            return None
        return super().log_change(request, obj, message)

    def response_change(self, request, obj):
        if getattr(request, "_approval_refused", False):
            from django.http import HttpResponseRedirect

            return HttpResponseRedirect(request.path)
        return super().response_change(request, obj)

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
