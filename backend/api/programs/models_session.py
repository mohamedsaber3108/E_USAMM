"""P19-A8-T2..T5: session checklist, attendance and post-session survey.

Imported at the bottom of models.py. Every row hangs off one ProgramSession,
and a session with a cohort is only reachable through that cohort.
"""
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q


class SessionChecklistItem(models.Model):
    KIT = "kit_reviewed"
    MATERIALS = "materials_released"
    LINK = "link_tested"
    KEY_CHOICES = [
        (KIT, "Kit reviewed"),
        (MATERIALS, "Materials released"),
        (LINK, "Room or link tested"),
    ]
    KEYS = tuple(k for k, _ in KEY_CHOICES)

    session = models.ForeignKey("programs.ProgramSession", on_delete=models.CASCADE, related_name="checklist")
    key = models.CharField(max_length=24, choices=KEY_CHOICES)
    done = models.BooleanField(default=False)
    done_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    done_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["session_id", "id"]
        constraints = [
            models.UniqueConstraint(fields=["session", "key"], name="programs_checklist_session_key_uniq"),
        ]


class SessionAttendance(models.Model):
    STATUS_PRESENT = "present"
    STATUS_ABSENT = "absent"
    STATUS_EXCUSED = "excused"
    STATUS_CHOICES = [
        (STATUS_PRESENT, "Present"),
        (STATUS_ABSENT, "Absent"),
        (STATUS_EXCUSED, "Excused"),
    ]
    METHOD_QR = "qr"
    METHOD_MANUAL = "manual"
    METHOD_CHOICES = [(METHOD_QR, "QR check-in"), (METHOD_MANUAL, "Marked by staff")]

    session = models.ForeignKey("programs.ProgramSession", on_delete=models.CASCADE, related_name="attendance")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="session_attendance")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_PRESENT)
    method = models.CharField(max_length=10, choices=METHOD_CHOICES, default=METHOD_QR)
    marked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    checked_in_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["session_id", "id"]
        constraints = [
            models.UniqueConstraint(fields=["session", "user"], name="programs_attendance_session_user_uniq"),
        ]


def _rating():
    return models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])


class SessionSurvey(models.Model):
    """1-minute survey: three 1-5 ratings and a comment. One per learner and session."""

    session = models.ForeignKey("programs.ProgramSession", on_delete=models.CASCADE, related_name="surveys")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="session_surveys")
    q1 = _rating()  # clarity of the content
    q2 = _rating()  # instructor
    q3 = _rating()  # would recommend
    comment = models.TextField(blank=True, default="", max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["session_id", "id"]
        constraints = [
            models.UniqueConstraint(fields=["session", "user"], name="programs_survey_session_user_uniq"),
            models.CheckConstraint(
                name="programs_survey_ratings_1_5",
                check=Q(q1__gte=1, q1__lte=5, q2__gte=1, q2__lte=5, q3__gte=1, q3__lte=5),
            ),
        ]
