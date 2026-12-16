"""Lecture decks (P21-A1, ADR-P21-001).

A deck is an ordered list of existing courses.Card rows. The card scene comes
from courses.CardExperience. There is no second card engine and no slide format.
"""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from api.core.models import TimeStampedModel


class Deck(TimeStampedModel):
    STATUS_DRAFT = "draft"
    STATUS_PUBLISHED = "published"
    STATUS_CHOICES = [(STATUS_DRAFT, "Draft"), (STATUS_PUBLISHED, "Published")]

    title = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True)
    course = models.ForeignKey(
        "courses.Course", null=True, blank=True, on_delete=models.PROTECT, related_name="decks"
    )
    lesson = models.ForeignKey(
        "courses.Lesson", null=True, blank=True, on_delete=models.SET_NULL, related_name="decks"
    )
    program = models.ForeignKey(
        "programs.Program", null=True, blank=True, on_delete=models.PROTECT, related_name="decks"
    )
    cohort = models.ForeignKey(
        "programs.Cohort", null=True, blank=True, on_delete=models.PROTECT, related_name="decks"
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="owned_decks"
    )
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=STATUS_DRAFT, db_index=True)
    # P21-A7: AI-built deck. It stays draft until staff approve it (approved_by is set only by the approve route).
    ai_generated = models.BooleanField(default=False)
    ai_report = models.JSONField(default=dict, blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="approved_decks"
    )
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"Deck {self.pk} {self.title} ({self.status})"

    def clean(self):
        if self.lesson_id and self.course_id and self.lesson.module.course_id != self.course_id:
            raise ValidationError({"lesson": "The lesson belongs to another course."})
        if self.cohort_id and not self.program_id:
            raise ValidationError({"cohort": "A cohort needs a program."})
        if self.cohort_id and self.cohort.program_id != self.program_id:
            raise ValidationError({"cohort": "The cohort belongs to another program."})


class DeckCard(models.Model):
    deck = models.ForeignKey(Deck, on_delete=models.CASCADE, related_name="deck_cards")
    card = models.ForeignKey("courses.Card", on_delete=models.PROTECT, related_name="deck_cards")
    order = models.PositiveIntegerField(default=0)
    # Presenter only (P21-A4). Never sent by the learner read; only the presenter payload carries them.
    speaker_notes = models.TextField(blank=True, default="")
    speaker_notes_ar = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["deck_id", "order", "id"]
        constraints = [
            models.UniqueConstraint(fields=["deck", "card"], name="decks_deckcard_unique_card"),
            models.UniqueConstraint(fields=["deck", "order"], name="decks_deckcard_unique_order"),
        ]

    def __str__(self):
        return f"DeckCard deck={self.deck_id} card={self.card_id} #{self.order}"

    def clean(self):
        if self.deck_id and self.card_id and self.deck.course_id and self.card.course_id != self.deck.course_id:
            raise ValidationError({"card": "The card belongs to another course."})


class DeckSettings(models.Model):
    DENSITY_CHOICES = [("light", "Light"), ("standard", "Standard"), ("dense", "Dense")]
    INTERACTION_CHOICES = [("low", "Low"), ("medium", "Medium"), ("high", "High")]

    deck = models.OneToOneField(Deck, on_delete=models.CASCADE, related_name="settings")
    target_minutes = models.PositiveIntegerField(default=60)
    target_card_count = models.PositiveIntegerField(default=25)
    density = models.CharField(max_length=10, choices=DENSITY_CHOICES, default="standard")
    interaction_level = models.CharField(max_length=10, choices=INTERACTION_CHOICES, default="medium")
    languages = models.JSONField(default=list, blank=True)  # for example ["en", "ar"]

    def __str__(self):
        return f"DeckSettings deck={self.deck_id}"


class ProgramDeckSettings(TimeStampedModel):
    """Per-program lecture deck defaults (P21-A1-T4, E1). One row per program.

    Lives in `decks`, not in programs/models.py. No row means the defaults below apply.
    Deck generation (B1b) reads these; this model only stores them.
    """

    program = models.OneToOneField("programs.Program", on_delete=models.CASCADE, related_name="deck_settings")
    lectures_count = models.PositiveIntegerField(default=12)
    lecture_minutes = models.PositiveIntegerField(default=60)
    cards_per_lecture = models.PositiveIntegerField(default=25)
    density = models.CharField(max_length=10, choices=DeckSettings.DENSITY_CHOICES, default="standard")
    interaction_level = models.CharField(max_length=10, choices=DeckSettings.INTERACTION_CHOICES, default="medium")
    languages = models.JSONField(default=list, blank=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )

    def __str__(self):
        return f"ProgramDeckSettings program={self.program_id}"


class LiveSession(TimeStampedModel):
    """One live run of a deck (P21-A5-T3). The server owns the state: card index, status, version.

    The join code is the capability for the audience. It is random, short-lived (the presenter can rotate it)
    and never derived from an id.
    """

    STATUS_OPEN = "open"
    STATUS_PAUSED = "paused"
    STATUS_ENDED = "ended"
    STATUS_CHOICES = [(STATUS_OPEN, "Open"), (STATUS_PAUSED, "Paused"), (STATUS_ENDED, "Ended")]

    deck = models.ForeignKey(Deck, on_delete=models.PROTECT, related_name="live_sessions")
    presenter = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="presented_live_sessions"
    )
    code = models.CharField(max_length=12, unique=True)
    code_rotated_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=8, choices=STATUS_CHOICES, default=STATUS_OPEN, db_index=True)
    current_index = models.PositiveIntegerField(default=0)
    version = models.PositiveIntegerField(default=1)  # +1 on every change the audience must see
    ended_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"LiveSession {self.pk} deck={self.deck_id} {self.status} #{self.current_index}"


class LiveParticipant(models.Model):
    """A signed-in learner who joined with the code. `number` is the only label shown to others (no name, no email)."""

    session = models.ForeignKey(LiveSession, on_delete=models.CASCADE, related_name="participants")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="live_participations")
    number = models.PositiveIntegerField()
    joined_at = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["session_id", "number"]
        constraints = [
            models.UniqueConstraint(fields=["session", "user"], name="decks_liveparticipant_unique_user"),
            models.UniqueConstraint(fields=["session", "number"], name="decks_liveparticipant_unique_number"),
        ]

    def __str__(self):
        return f"LiveParticipant session={self.session_id} #{self.number}"


class LiveResponse(models.Model):
    """An answer to the card on screen. A choice is one per participant and card. Open text waits for the presenter."""

    KIND_CHOICE = "choice"
    KIND_TEXT = "text"
    KIND_CHOICES = [(KIND_CHOICE, "Choice"), (KIND_TEXT, "Open text")]
    STATUS_PENDING = "pending"
    STATUS_APPROVED = "approved"
    STATUS_HIDDEN = "hidden"
    STATUS_CHOICES = [(STATUS_PENDING, "Pending"), (STATUS_APPROVED, "Approved"), (STATUS_HIDDEN, "Hidden")]

    session = models.ForeignKey(LiveSession, on_delete=models.CASCADE, related_name="responses")
    participant = models.ForeignKey(LiveParticipant, on_delete=models.CASCADE, related_name="responses")
    card_pk = models.PositiveIntegerField()  # courses.Card id: stays valid if the deck card list is edited
    kind = models.CharField(max_length=8, choices=KIND_CHOICES)
    choice = models.PositiveSmallIntegerField(null=True, blank=True)
    text = models.CharField(max_length=280, blank=True, default="")
    status = models.CharField(max_length=8, choices=STATUS_CHOICES, default=STATUS_APPROVED)
    moderated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    moderated_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]
        indexes = [models.Index(fields=["session", "card_pk", "kind", "status"], name="decks_liveresp_lookup")]
        constraints = [
            models.UniqueConstraint(
                fields=["participant", "card_pk"],
                condition=models.Q(kind="choice"),
                name="decks_liveresponse_one_choice",
            ),
        ]

    def __str__(self):
        return f"LiveResponse {self.pk} {self.kind} {self.status}"
