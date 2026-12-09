"""P19-A2-T1: course materials of a cohort, with visibility and release rules.

cohort NULL means shared by every cohort of the program. Imported at the bottom of models.py.
Learners only ever get `published` or `scheduled` rows that are released. `instructor_only`
and `internal` never leave the staff API.
"""
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from .sessions import validate_http_url


class ProgramMaterial(models.Model):
    VIS_PUBLISHED = "published"
    VIS_SCHEDULED = "scheduled"
    VIS_INSTRUCTOR = "instructor_only"
    VIS_INTERNAL = "internal"
    VISIBILITY_CHOICES = [
        (VIS_PUBLISHED, "Published to learners"),
        (VIS_SCHEDULED, "Published when released"),
        (VIS_INSTRUCTOR, "Instructors only"),
        (VIS_INTERNAL, "Internal (staff only)"),
    ]
    # Visibilities a learner may ever see.
    LEARNER_VISIBLE = (VIS_PUBLISHED, VIS_SCHEDULED)

    KIND_SLIDES = "slides"
    KIND_READING = "reading"
    KIND_VIDEO = "video"
    KIND_LINK = "link"
    KIND_FILE = "file"
    KIND_DECK = "deck"
    KIND_CHOICES = [
        (KIND_SLIDES, "Slides"),
        (KIND_READING, "Reading"),
        (KIND_VIDEO, "Video"),
        (KIND_LINK, "Link"),
        (KIND_FILE, "File"),
        (KIND_DECK, "Deck"),
    ]

    program = models.ForeignKey("programs.Program", on_delete=models.CASCADE, related_name="materials")
    cohort = models.ForeignKey(
        "programs.Cohort", null=True, blank=True, on_delete=models.PROTECT, related_name="materials"
    )
    kind = models.CharField(max_length=12, choices=KIND_CHOICES, default=KIND_LINK)
    # P19-A2-T5: kind "deck" points to a lecture deck. SET_NULL so removing a deck never breaks the path.
    deck = models.ForeignKey(
        "decks.Deck", null=True, blank=True, on_delete=models.SET_NULL, related_name="program_materials"
    )
    title_en = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True, default="")
    description_en = models.TextField(blank=True, default="")
    description_ar = models.TextField(blank=True, default="")
    # Blank only for kind "deck" (the serializer requires a url for every other kind).
    url = models.URLField(max_length=500, blank=True, default="", validators=[validate_http_url])
    order = models.PositiveIntegerField(default=0)
    visibility = models.CharField(max_length=16, choices=VISIBILITY_CHOICES, default=VIS_INTERNAL, db_index=True)
    # Release rules. Both optional; when both are set, both must be met.
    release_at = models.DateTimeField(null=True, blank=True)
    release_session = models.ForeignKey(
        "programs.ProgramSession", null=True, blank=True, on_delete=models.SET_NULL, related_name="released_materials"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["program_id", "order", "id"]
        indexes = [models.Index(fields=["cohort", "visibility"])]

    def __str__(self):
        return f"{self.title_en} ({self.visibility})"

    def clean(self):
        if self.cohort_id and self.cohort.program_id != self.program_id:
            raise ValidationError({"cohort": "The cohort belongs to another program."})
        if self.release_session_id and self.release_session.program_id != self.program_id:
            raise ValidationError({"release_session": ValidationError(
                "The session belongs to another program.", code="release_session_other_program")})
        if self.deck_id:
            if self.deck.program_id != self.program_id:
                raise ValidationError({"deck": ValidationError("The deck belongs to another program.", code="deck_other_program")})
            if self.deck.cohort_id and self.deck.cohort_id != self.cohort_id:
                raise ValidationError({"deck": ValidationError("The deck belongs to another cohort.", code="deck_other_cohort")})
        sc = self.release_session.cohort_id if self.release_session_id else None
        if sc is not None and sc != self.cohort_id:
            raise ValidationError({"release_session": ValidationError(
                "The session belongs to another cohort.", code="release_session_other_cohort")})
        if self.visibility == self.VIS_SCHEDULED and not (self.release_at or self.release_session_id):
            raise ValidationError(
                "A scheduled material needs a release time or a release session.", code="scheduled_needs_release")

    def save(self, *args, **kwargs):
        # Same-cohort rule holds for every writer, not only the API.
        if self.release_session_id or self.deck_id:
            self.clean()
        super().save(*args, **kwargs)

    def is_released(self, now=None):
        """True when every release rule that is set has been met. No rule means released."""
        now = now or timezone.now()
        if self.release_at and self.release_at > now:
            return False
        if self.release_session_id:
            start = self.release_session.starts_at
            # A session with no start time never releases anything (safe default).
            if start is None or start > now:
                return False
        return True
