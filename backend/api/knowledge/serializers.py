from django.conf import settings
from rest_framework import serializers
from .models import (
    SourceTag,
    SourceCollection,
    KnowledgeSource,
    ContentCitation,
    QualityStandard,
    PromptVersion,
    GenerationAudit,
    Concept,
    ConceptRelationship,
)


class SourceTagSerializer(serializers.ModelSerializer):
    class Meta:
        model = SourceTag
        fields = ["id", "name", "name_ar", "slug"]


# P15 T2 (ADR-P15-003): rights fields. Staff see all of them; public serializers
# drop the private ones through _INTERNAL_SOURCE_FIELDS below.
RIGHTS_FIELDS = [
    "allowed_use", "visibility", "license_url", "rights_note", "vendor",
    "doc_version", "rights_reviewed_by", "rights_reviewed_at",
    "ingestion_revoked_at",
]
# Rights fields a staff admin may write through the rights action.
RIGHTS_WRITABLE = [
    "allowed_use", "visibility", "license_url", "rights_note", "vendor", "doc_version",
]


class KnowledgeSourceListSerializer(serializers.ModelSerializer):
    source_type_display = serializers.CharField(
        source="get_source_type_display", read_only=True
    )
    tags = SourceTagSerializer(many=True, read_only=True)

    class Meta:
        model = KnowledgeSource
        fields = [
            "id", "title", "title_ar", "source_type", "source_type_display",
            "credibility", "authors", "url", "license", "collection", "tags",
            "is_active", "created_at",
        ] + RIGHTS_FIELDS


class KnowledgeSourceDetailSerializer(serializers.ModelSerializer):
    source_type_display = serializers.CharField(
        source="get_source_type_display", read_only=True
    )
    tags = SourceTagSerializer(many=True, read_only=True)
    citation_count = serializers.SerializerMethodField()

    class Meta:
        model = KnowledgeSource
        fields = [
            "id", "title", "title_ar", "source_type", "source_type_display",
            "credibility", "authors", "publisher", "publication_date",
            "isbn_doi", "url", "license", "description", "description_ar",
            "key_topics", "language", "collection", "tags",
            "is_active", "citation_count", "created_at", "updated_at",
        ] + RIGHTS_FIELDS

    def get_citation_count(self, obj):
        return obj.citations.count()


# Fields hidden from non-staff readers when the public library is on. Rights text
# (license), the private rights note, the machine rule and the review stamp stay
# internal: public readers get no rights field at all (staff only, P15 T2).
_INTERNAL_SOURCE_FIELDS = {
    "license", "is_active", "created_at", "updated_at", "citation_count",
    *RIGHTS_FIELDS,
}


class KnowledgeSourcePublicListSerializer(KnowledgeSourceListSerializer):
    class Meta(KnowledgeSourceListSerializer.Meta):
        fields = [
            f for f in KnowledgeSourceListSerializer.Meta.fields
            if f not in _INTERNAL_SOURCE_FIELDS
        ]


class KnowledgeSourcePublicDetailSerializer(KnowledgeSourceDetailSerializer):
    class Meta(KnowledgeSourceDetailSerializer.Meta):
        fields = [
            f for f in KnowledgeSourceDetailSerializer.Meta.fields
            if f not in _INTERNAL_SOURCE_FIELDS
        ]


class KnowledgeSourceCreateSerializer(serializers.ModelSerializer):
    tag_ids = serializers.PrimaryKeyRelatedField(
        many=True, queryset=SourceTag.objects.all(),
        source="tags", required=False
    )

    class Meta:
        model = KnowledgeSource
        fields = [
            "title", "title_ar", "source_type", "credibility",
            "authors", "publisher", "publication_date", "isbn_doi",
            "url", "license", "description", "description_ar", "key_topics",
            "language", "collection", "tag_ids", "is_active",
        ]

    def create(self, validated_data):
        tags = validated_data.pop("tags", [])
        source = KnowledgeSource.objects.create(
            added_by=self.context["request"].user,
            **validated_data
        )
        if tags:
            source.tags.set(tags)
        return source


class KnowledgeSourceRightsSerializer(serializers.ModelSerializer):
    """Staff write path for rights (P15 T2). Partial update only; the view audits it.

    `reviewed=true` stamps the review with the calling admin (never client-supplied).
    """

    reviewed = serializers.BooleanField(required=False, write_only=True)

    class Meta:
        model = KnowledgeSource
        fields = RIGHTS_WRITABLE + ["reviewed"]
        extra_kwargs = {f: {"required": False} for f in RIGHTS_WRITABLE}


class SourceCollectionSerializer(serializers.ModelSerializer):
    source_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = SourceCollection
        fields = [
            "id", "title", "title_ar", "description", "description_ar",
            "slug", "domain", "is_active", "source_count", "created_at",
        ]


class SourceCollectionDetailSerializer(serializers.ModelSerializer):
    sources = KnowledgeSourceListSerializer(many=True, read_only=True)
    source_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = SourceCollection
        fields = [
            "id", "title", "title_ar", "description", "description_ar",
            "slug", "domain", "is_active", "source_count", "sources",
            "created_at", "updated_at",
        ]


class SourceCollectionPublicDetailSerializer(SourceCollectionDetailSerializer):
    """Non-staff view: sources only when the public library flag is on, active
    rows only, public fields only. Flag off: empty list, so the page still renders."""

    sources = serializers.SerializerMethodField()

    class Meta(SourceCollectionDetailSerializer.Meta):
        fields = [
            f for f in SourceCollectionDetailSerializer.Meta.fields
            if f not in ("is_active", "updated_at")
        ]

    def _rows(self, obj):
        if not getattr(settings, "KB_PUBLIC_LIBRARY_ENABLED", False):
            return []
        return obj.sources.filter(is_active=True)

    def get_sources(self, obj):
        return KnowledgeSourcePublicListSerializer(self._rows(obj), many=True).data

    def get_source_count(self, obj):
        return len(self._rows(obj))

    source_count = serializers.SerializerMethodField()


class ContentCitationSerializer(serializers.ModelSerializer):
    source_title = serializers.CharField(source="source.title", read_only=True)
    source_type = serializers.CharField(source="source.source_type", read_only=True)

    class Meta:
        model = ContentCitation
        fields = [
            "id", "source", "source_title", "source_type",
            "content_type", "object_id", "page_or_section",
            "quote", "citation_context", "created_at",
        ]


QUOTE_SHOWN_USES = ("quote_with_attribution", "redistributable")


class ContentCitationPublicSerializer(serializers.ModelSerializer):
    """P15-S2-T04: learner view of a citation. Stored text (quote) is shown only
    when the source rights allow quoting and the grant is not revoked. A
    metadata_only source shows its title and type, never any text. The link
    shows only for citable or public sources."""

    source_title = serializers.CharField(source="source.title", read_only=True)
    source_title_ar = serializers.CharField(source="source.title_ar", read_only=True)
    source_type = serializers.CharField(source="source.source_type", read_only=True)
    source_url = serializers.SerializerMethodField()
    quote = serializers.SerializerMethodField()

    class Meta:
        model = ContentCitation
        fields = [
            "id", "source", "source_title", "source_title_ar", "source_type",
            "source_url", "page_or_section", "quote", "citation_context",
        ]

    def get_source_url(self, obj):
        return obj.source.url if obj.source.visibility in ("citable", "public") else ""

    def get_quote(self, obj):
        src = obj.source
        if src.allowed_use in QUOTE_SHOWN_USES and src.ingestion_revoked_at is None:
            return obj.quote
        return ""


class QualityStandardSerializer(serializers.ModelSerializer):
    domain_name = serializers.CharField(source="domain.name", read_only=True)

    class Meta:
        model = QualityStandard
        fields = [
            "id", "domain", "domain_name", "min_sources_per_course",
            "min_sources_per_card", "min_quality_score", "min_cards_per_course",
            "min_learning_outcomes", "require_peer_review",
            "max_ai_temperature", "card_distribution", "notes",
            "required_minimum_tier", "recency_penalty_rate",
            "domain_evidence_profile",
        ]


class GenerationAuditSerializer(serializers.ModelSerializer):
    class Meta:
        model = GenerationAudit
        fields = [
            "id", "content_type", "object_id", "prompt_version",
            "model_id", "temperature", "max_tokens",
            "input_tokens", "output_tokens", "generation_time_ms",
            "quality_score", "status", "reviewed_by", "reviewed_at",
            "review_notes", "metadata", "created_at",
        ]
        read_only_fields = [
            "id", "content_type", "object_id", "prompt_version",
            "model_id", "temperature", "max_tokens",
            "input_tokens", "output_tokens", "generation_time_ms",
            "quality_score", "metadata", "created_at",
        ]


class ConceptSerializer(serializers.ModelSerializer):
    domain_name = serializers.CharField(source="domain.name", read_only=True, default=None)

    class Meta:
        model = Concept
        fields = [
            "id", "domain", "domain_name", "name_en", "name_ar",
            "description", "terminology", "created_at", "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]


class ConceptRelationshipSerializer(serializers.ModelSerializer):
    source_name = serializers.CharField(source="source_concept.name_en", read_only=True)
    target_name = serializers.CharField(source="target_concept.name_en", read_only=True)

    class Meta:
        model = ConceptRelationship
        fields = [
            "id", "source_concept", "source_name", "target_concept", "target_name",
            "relationship_type", "strength", "created_at",
        ]
        read_only_fields = ["created_at"]
