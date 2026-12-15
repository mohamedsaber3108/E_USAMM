"""P27-13a: LiaScript import job. Runs as an rq job.

parse (services.lia_import) -> model conversion (services.lia_convert, AI kill switch and budgets apply)
-> DRAFT course -> run_quality_bar. The course is never published here; the real publish field is
Course.status, and this job leaves it "draft" with published_at empty, whatever the Quality Bar says.
A failing gate keeps the draft and stores the reasons on the job. Any refusal or error ends the job as
"failed" with a short code. The draft course, its cards and the "done" row are written in ONE
transaction, so an error leaves no half-made course behind.

The queued -> running step is one conditional UPDATE, so a retry or a second worker never runs a job twice.

In tests call run_lia_import_job() directly: it needs no Redis.
"""
import logging

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from django.utils.text import slugify

from services import lia_messages

logger = logging.getLogger(__name__)

JOB_TIMEOUT = 900
FEATURE = "course_enhancement:lia_import"  # TaskType.COURSE_ENHANCEMENT plus the lia_import tag
PERMISSION = "lia_import.manage"


def _unique_slug(base, job_id):
    from api.courses.models import Course

    base = (slugify(base) or "lia-import")[:190]
    slug, n = base, 1
    while Course.objects.filter(slug=slug).exists():
        n += 1
        slug = "%s-%d" % (base, n)
    return slug if slug != "lia-import" else "lia-import-%d" % job_id


def _gate_summary(result):
    return {
        "mode": result.get("mode"),
        "overall": result.get("overall"),
        "reasons": [
            {"gate": g.get("gate"), "name": g.get("name"), "status": g.get("status"), "reason": g.get("reason", "")}
            for g in result.get("gates", []) if g.get("status") in ("fail", "warn", "not_run")
        ],
    }


def _make_draft_course(job, parsed, cards, description_ar=""):
    from api.courses.models import Card, Course, CourseCategory

    category = (CourseCategory.objects.filter(parent__isnull=False).first()
                or CourseCategory.objects.first())
    if category is None:
        return None
    title = (parsed.get("title") or "Imported course")[:200]
    with transaction.atomic():
        course = Course.objects.create(
            title=title, slug=_unique_slug(title, job.pk),
            description="Draft imported from a LiaScript file. Needs human review before publishing.",
            description_ar=description_ar,
            category=category, instructor=job.user, status="draft", published_at=None,
            duration_hours=1,  # required field; a reviewer sets the real value
            language=(parsed.get("language") or "en")[:10],
        )
        for n, c in enumerate(cards, 1):
            details = dict(c["details"])
            details["ai_draft"] = True
            details["reviewed_by"] = None  # a human sets this when they review the card
            Card.objects.create(
                course=course, card_id="l%d" % n, card_type=c["type"], title=c["title"], content=c["content"],
                title_ar=c["title_ar"], content_ar=c["content_ar"], details=details,
                details_ar=c["details_ar"], estimated_seconds=c["seconds"], order=n, is_active=True,
            )
        course.calculate_totals()
    return course


def _finish(job, status, error="", **fields):
    job.status, job.error = status, error[:100]
    job.source_text = ""  # the upload is not kept; the hash is
    job.finished_at = timezone.now()
    for k, v in fields.items():
        setattr(job, k, v)
    job.save()
    from api.core import audit

    audit.record(job.user, "lia_import.finish", "LiaImportJob", str(job.pk), str(job), strict=False,
                 changes={"status": status, "error": error[:100], "course_id": job.result_course_id,
                          "ai_calls": job.ai_calls})
    return {"ok": status == job.STATUS_DONE, "error": error}


def _cost(job, started):
    from api.core.models import AIUsageLog

    if job.user_id is None:
        return 0
    return AIUsageLog.objects.filter(
        feature=FEATURE, user_id=job.user_id, created_at__gte=started,
    ).aggregate(s=Sum("cost_usd"))["s"] or 0


def run_lia_import_job(job_id: int):
    from api.core.permission_catalogue import has_catalogue_permission
    from api.decks.ai_builder import DeckAIError
    from api.knowledge.models import LiaImportJob
    from services import lia_convert
    from services.lia_import import parse_lia
    from services.p27_flags import flag_on
    from services.quality_bar import run_quality_bar

    started = timezone.now()
    # Atomic claim: only one caller can move the row from queued to running.
    claimed = LiaImportJob.objects.filter(pk=job_id, status=LiaImportJob.STATUS_QUEUED).update(
        status=LiaImportJob.STATUS_RUNNING, started_at=started, updated_at=started)
    if claimed != 1:
        return {"ok": False, "error": "not_queued"}  # never run a row twice
    job = LiaImportJob.objects.select_related("user").get(pk=job_id)
    stats = {"calls": 0}

    def fail(code, **fields):
        # Count and cost are saved on every end, also when the AI call raised.
        fields.setdefault("ai_calls", stats["calls"])
        fields.setdefault("ai_cost_usd", _cost(job, started))
        fields.setdefault("result_course_id", None)  # a rolled-back draft must not stay linked in memory
        return _finish(job, LiaImportJob.STATUS_FAILED, code, **fields)

    try:
        if not flag_on("LIA_IMPORT_ENABLED"):
            return fail("flag_off")
        if job.user is None:
            return fail("user_gone")
        if not has_catalogue_permission(job.user, PERMISSION):
            return fail("permission_lost")
        if not (job.rights_attested and job.attested_by_id and job.licence_text.strip()):
            return fail("no_attestation")
        parsed = parse_lia(job.source_text)
        warnings = list(parsed["warnings"])
        if parsed["status"] != "ok":
            return fail("rejected", warnings=["rejected: " + r for r in parsed["reasons"]] + warnings)
        try:
            out = lia_convert.convert(parsed, job.user, stats)
        except DeckAIError as exc:
            return fail(exc.code, warnings=warnings)
        warnings += out["warnings"]
        # No Arabic description comes from the parser today. Leave it empty and say so; never machine-translate.
        description_ar = (parsed.get("description_ar") or "").strip()
        if not description_ar:
            warnings.append(lia_messages.DESC_AR_WARNING)
        extra = {"ai_calls": out["calls"], "warnings": warnings}
        if not out["cards"]:
            return fail("no_usable_cards", **extra)
        with transaction.atomic():  # course, cards and the done row commit together or not at all
            course = _make_draft_course(job, parsed, out["cards"], description_ar)
            if course is None:
                return fail("no_category", **extra)
            try:
                gate = _gate_summary(run_quality_bar(course))
            except Exception as exc:  # the draft stays; the job says the gate could not run
                logger.error("lia import %s: quality bar failed: %s", job_id, type(exc).__name__)
                gate = {"overall": "not_run", "reasons": [{"reason": "quality bar could not run"}]}
            gate["patterns"] = out["patterns"]
            gate["dropped_cards"] = out["dropped"]
            # Never published here, whatever the gate said.
            course.refresh_from_db()
            if course.status != "draft" or course.published_at is not None:
                course.status, course.published_at = "draft", None
                course.save(update_fields=["status", "published_at"])
            return _finish(job, LiaImportJob.STATUS_DONE, result_course_id=course.pk, gate_result=gate,
                           ai_cost_usd=_cost(job, started), **extra)
    except Exception as exc:  # the job must end; class name only, no file text. The atomic block above rolled back.
        logger.error("lia import %s failed: %s", job_id, type(exc).__name__)
        return fail(type(exc).__name__)


def enqueue_lia_import_job(job_id: int):
    import django_rq

    return django_rq.get_queue("default").enqueue(run_lia_import_job, job_id, job_timeout=JOB_TIMEOUT)
