"""P19-A7-T2/T3: upload checks, grading maths and the grader-queue claim.

Upload limits (OA-27, default taken, owner may change): 10 MB, a type allow-list,
private storage. Settings PROGRAMS_ASSIGNMENT_MAX_UPLOAD_BYTES overrides the size.
The stored name is random (models_assignment.submission_upload_to). Files are read
back only through the authenticated download views, never through a public URL.
"""
import os
import re
from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.db.models import Exists, OuterRef, Q
from django.utils import timezone

from .models_assignment import Submission

DEFAULT_MAX_UPLOAD = 10 * 1024 * 1024
CLAIM_TTL = timedelta(minutes=30)
MAX_TEXT = 20_000

# extension -> (download content type, magic prefixes or None for text-like)
ALLOWED_FILES = {
    "pdf": ("application/pdf", (b"%PDF-",)),
    "png": ("image/png", (b"\x89PNG\r\n\x1a\n",)),
    "jpg": ("image/jpeg", (b"\xff\xd8\xff",)),
    "jpeg": ("image/jpeg", (b"\xff\xd8\xff",)),
    "docx": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document", (b"PK\x03\x04",)),
    "pptx": ("application/vnd.openxmlformats-officedocument.presentationml.presentation", (b"PK\x03\x04",)),
    "xlsx": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", (b"PK\x03\x04",)),
    "txt": ("text/plain", None),
    "md": ("text/plain", None),
    "csv": ("text/csv", None),
}


class UploadError(Exception):
    def __init__(self, code):
        self.code = code


def max_upload_bytes():
    return int(getattr(settings, "PROGRAMS_ASSIGNMENT_MAX_UPLOAD_BYTES", DEFAULT_MAX_UPLOAD))


def safe_name(name):
    """Base name only, letters digits dot dash underscore, at most 100 chars. Display only."""
    base = os.path.basename((name or "").replace("\\", "/"))
    base = re.sub(r"[^\w.\-]", "_", base, flags=re.ASCII).lstrip(".")
    return base[:100] or "file"


def extension(name):
    base = safe_name(name)
    return base.rsplit(".", 1)[-1].lower() if "." in base else ""


def check_upload(f):
    """Raise UploadError(code) unless the file is within size and type limits. Returns the extension."""
    if f.size is None or f.size <= 0:
        raise UploadError("file_empty")
    if f.size > max_upload_bytes():
        raise UploadError("file_too_large")
    ext = extension(f.name)
    if ext not in ALLOWED_FILES:
        raise UploadError("file_type_not_allowed")
    head = f.read(16)
    f.seek(0)
    magic = ALLOWED_FILES[ext][1]
    if magic is None:
        if b"\x00" in f.read(4096):
            f.seek(0)
            raise UploadError("file_type_mismatch")
        f.seek(0)
    elif not any(head.startswith(m) for m in magic):
        raise UploadError("file_type_mismatch")
    return ext


def download_type(sub):
    return ALLOWED_FILES.get(extension(sub.file.name), ("application/octet-stream", None))[0]


def final_points(assignment, points, is_late):
    """Points after the late penalty, rounded to 2 places."""
    if is_late and assignment.late_penalty_percent:
        points = points * (Decimal(100) - Decimal(assignment.late_penalty_percent)) / Decimal(100)
    return points.quantize(Decimal("0.01"))


def score_from_rubric(rubric, scores):
    """(total, error_code). scores is {criterion key: points}. Every criterion must be scored, within its max."""
    if not isinstance(scores, dict):
        return None, "rubric_scores_invalid"
    total = Decimal(0)
    keys = set()
    for crit in rubric.criteria:
        key = str(crit.get("key"))
        keys.add(key)
        if key not in scores:
            return None, "rubric_score_missing"
        try:
            value = Decimal(str(scores[key]))
        except (InvalidOperation, ValueError):
            return None, "rubric_scores_invalid"
        if not value.is_finite() or value < 0 or value > Decimal(str(crit.get("max_points", 0))):
            return None, "rubric_score_out_of_range"
        total += value
    if set(scores) - keys:
        return None, "rubric_scores_invalid"
    return total, None


def validate_criteria(criteria):
    """Error code or None for a rubric criteria list."""
    if not isinstance(criteria, list) or not (1 <= len(criteria) <= 20):
        return "rubric_invalid"
    seen = set()
    for c in criteria:
        if not isinstance(c, dict) or not c.get("key") or str(c["key"]) in seen:
            return "rubric_invalid"
        seen.add(str(c["key"]))
        mp = c.get("max_points")
        if isinstance(mp, bool) or not isinstance(mp, (int, float)) or mp < 0 or mp > 1000:
            return "rubric_invalid"
        if not str(c.get("title_en", "")).strip() or len(str(c.get("title_en"))) > 200:
            return "rubric_invalid"
        levels = c.get("levels", [])
        if not isinstance(levels, list) or len(levels) > 10:
            return "rubric_invalid"
        for lv in levels:
            if not isinstance(lv, dict) or isinstance(lv.get("points"), bool) or not isinstance(lv.get("points"), (int, float)):
                return "rubric_invalid"
    return None


def queue_for_cohort(cohort, assignment_id=None):
    """Latest attempt per learner, not yet released, oldest first (submitted_at, id)."""
    newer = Submission.objects.filter(
        assignment=OuterRef("assignment"), user=OuterRef("user"), attempt__gt=OuterRef("attempt")
    )
    qs = (
        Submission.objects.filter(assignment__cohort=cohort)
        .annotate(has_newer=Exists(newer))
        .filter(has_newer=False)
        .exclude(grade__status="released")
        .select_related("assignment", "user", "claimed_by")
        .order_by("submitted_at", "id")
    )
    if assignment_id:
        qs = qs.filter(assignment_id=assignment_id)
    return qs


def claim(submission_pk, cohort, user, now=None):
    """Atomic claim. True when the user now holds it (same user again is a no-op success)."""
    now = now or timezone.now()
    free = Q(claimed_by__isnull=True) | Q(claimed_by=user) | Q(claimed_at__lt=now - CLAIM_TTL)
    n = (
        Submission.objects.filter(pk=submission_pk, assignment__cohort=cohort)
        .filter(free)
        .exclude(grade__status="released")
        .update(claimed_by=user, claimed_at=now)
    )
    return n == 1
