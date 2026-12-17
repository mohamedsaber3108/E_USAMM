from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Deck, DeckSettings, ProgramDeckSettings

LANGS = {"en", "ar"}


class ProgramDeckSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProgramDeckSettings
        fields = ["lectures_count", "lecture_minutes", "cards_per_lecture", "density", "interaction_level", "languages"]

    def validate_lectures_count(self, v):
        if not 1 <= v <= 200:
            raise serializers.ValidationError("Use 1 to 200 lectures.")
        return v

    def validate_lecture_minutes(self, v):
        if not 5 <= v <= 240:
            raise serializers.ValidationError("Use 5 to 240 minutes.")
        return v

    def validate_cards_per_lecture(self, v):
        if not 1 <= v <= 200:
            raise serializers.ValidationError("Use 1 to 200 cards.")
        return v

    def validate_languages(self, v):
        if not isinstance(v, list) or not v or any(x not in LANGS for x in v):
            raise serializers.ValidationError('Use a non-empty list from "en", "ar".')
        return sorted(set(v))


class DeckSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeckSettings
        fields = ["target_minutes", "target_card_count", "density", "interaction_level", "languages"]

    def validate_target_minutes(self, v):
        if not 5 <= v <= 240:
            raise serializers.ValidationError("Use 5 to 240 minutes.")
        return v

    def validate_target_card_count(self, v):
        if not 1 <= v <= 200:
            raise serializers.ValidationError("Use 1 to 200 cards.")
        return v

    def validate_languages(self, v):
        if not isinstance(v, list) or not v or any(x not in LANGS for x in v):
            raise serializers.ValidationError('Use a non-empty list from "en", "ar".')
        return sorted(set(v))


class DeckSerializer(serializers.ModelSerializer):
    settings = DeckSettingsSerializer(read_only=True)
    card_ids = serializers.SerializerMethodField()

    class Meta:
        model = Deck
        fields = [
            "id", "title", "title_ar", "course", "lesson", "program", "cohort",
            "owner", "status", "settings", "card_ids", "created_at", "updated_at",
            "ai_generated", "ai_report", "approved_by", "approved_at",
        ]
        read_only_fields = ["id", "owner", "created_at", "updated_at", "ai_generated", "ai_report", "approved_by", "approved_at"]

    def get_card_ids(self, obj):
        return [dc.card_id for dc in obj.deck_cards.all()]

    def validate(self, attrs):
        probe = Deck(**{**{f: getattr(self.instance, f) for f in ("course", "lesson", "program", "cohort")}, **attrs}
                     if self.instance else attrs)
        try:
            probe.clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.message_dict)
        return attrs


class DeckListSerializer(DeckSerializer):
    """Admin list row (E6): the deck plus titles to show and a card count. Every old field stays."""

    program_title = serializers.CharField(source="program.title_en", default=None, read_only=True)
    program_title_ar = serializers.CharField(source="program.title_ar", default=None, read_only=True)
    course_title = serializers.CharField(source="course.title", default=None, read_only=True)
    card_count = serializers.SerializerMethodField()

    class Meta(DeckSerializer.Meta):
        fields = DeckSerializer.Meta.fields + ["program_title", "program_title_ar", "course_title", "card_count"]

    def get_card_count(self, obj):
        return len(obj.deck_cards.all())


class DeckNoteItemSerializer(serializers.Serializer):
    card_id = serializers.IntegerField(min_value=1)
    speaker_notes = serializers.CharField(required=False, allow_blank=True, max_length=5000)
    speaker_notes_ar = serializers.CharField(required=False, allow_blank=True, max_length=5000)


class DeckNotesSerializer(serializers.Serializer):
    notes = DeckNoteItemSerializer(many=True, allow_empty=False, max_length=200)


class DeckCardsSerializer(serializers.Serializer):
    card_ids = serializers.ListField(child=serializers.IntegerField(min_value=1), max_length=200)

    def validate_card_ids(self, ids):
        if len(set(ids)) != len(ids):
            raise serializers.ValidationError("A card can appear once in a deck.")
        return ids
