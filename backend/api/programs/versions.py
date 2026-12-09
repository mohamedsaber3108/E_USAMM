"""P19-A3-T1: create, publish and pin program versions; offer a version to a running cohort.

Refusals raise VersionRefused(code, detail, status). Writes are atomic and the
caller records the audit row in the same transaction.
"""
from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from .models import Cohort, Program, ProgramVersion, ProgramVersionOffer


class VersionRefused(Exception):
    def __init__(self, code, detail="", status=400):
        super().__init__(code)
        self.code, self.detail, self.status = code, detail, status


def snapshot_items(program):
    rows = []
    for i in program.items.order_by("order"):
        row = {"order": i.order, "item_type": i.item_type, "required": i.required, "is_capstone": i.is_capstone}
        row["course_id" if i.course_id else "simulation_template_id"] = i.course_id or i.simulation_template_id
        rows.append(row)
    return rows


@transaction.atomic
def create_draft(program, user, changelog_en="", changelog_ar=""):
    locked = Program.objects.select_for_update().get(pk=program.pk)
    last = locked.versions.aggregate(m=Max("number"))["m"] or 0
    return ProgramVersion.objects.create(
        program=locked, number=last + 1, changelog_en=changelog_en, changelog_ar=changelog_ar,
        items_snapshot=snapshot_items(locked), created_by=user,
    )


@transaction.atomic
def publish(version, user):
    v = ProgramVersion.objects.select_for_update().get(pk=version.pk)
    if v.status != ProgramVersion.STATUS_DRAFT:
        raise VersionRefused("not_draft", "Only a draft version can be published.", 409)
    if not (v.changelog_en.strip() or v.changelog_ar.strip()):
        raise VersionRefused("changelog_required", "Write a changelog before publishing.")
    v.status, v.published_by, v.published_at = ProgramVersion.STATUS_PUBLISHED, user, timezone.now()
    v.save(update_fields=["status", "published_by", "published_at"])
    return v


def _check_newer(cohort, version):
    if cohort.version_id and ProgramVersion.objects.get(pk=cohort.version_id).number >= version.number:
        raise VersionRefused("not_newer", "Only a newer version can be offered.", 409)


@transaction.atomic
def offer(cohort, version, user):
    """Create a pending offer. Never pins: a different super admin must approve in decide().

    Returns ("offered", offer).
    """
    c = Cohort.objects.select_for_update().get(pk=cohort.pk)
    if version.program_id != c.program_id:
        raise VersionRefused("wrong_program", "The version belongs to another program.")
    if version.status != ProgramVersion.STATUS_PUBLISHED:
        raise VersionRefused("not_published", "Only a published version can be used.", 409)
    if c.version_id == version.pk:
        raise VersionRefused("already_pinned", "", 409)
    if c.status in (Cohort.STATUS_COMPLETED, Cohort.STATUS_ARCHIVED):
        raise VersionRefused("cohort_closed", "", 409)
    _check_newer(c, version)
    if ProgramVersionOffer.objects.filter(cohort=c, version=version, status="pending").exists():
        raise VersionRefused("offer_pending", "", 409)
    return "offered", ProgramVersionOffer.objects.create(cohort=c, version=version, offered_by=user)


@transaction.atomic
def decide(offer_pk, user, approve):
    # Lock order: cohort row first, then the offer. No select_related on nullable FKs.
    cohort_id = ProgramVersionOffer.objects.values_list("cohort_id", flat=True).get(pk=offer_pk)
    c = Cohort.objects.select_for_update().get(pk=cohort_id)
    o = ProgramVersionOffer.objects.select_for_update().get(pk=offer_pk)
    if o.status != ProgramVersionOffer.STATUS_PENDING:
        raise VersionRefused("already_decided", "", 409)
    if approve:
        if not user.is_superuser:
            raise VersionRefused("superuser_required", "Only a super admin can approve.", 403)
        if o.offered_by_id == user.pk:
            raise VersionRefused("self_approval", "A different super admin must approve this offer.", 403)
        version = ProgramVersion.objects.get(pk=o.version_id)
        if c.status in (Cohort.STATUS_COMPLETED, Cohort.STATUS_ARCHIVED):
            raise VersionRefused("cohort_closed", "", 409)
        if version.program_id != c.program_id or version.status != ProgramVersion.STATUS_PUBLISHED:
            raise VersionRefused("offer_stale", "The version is no longer valid for this cohort.", 409)
        if c.version_id == version.pk:
            raise VersionRefused("already_pinned", "", 409)
        _check_newer(c, version)
        c.version = version
        c.save(update_fields=["version", "updated_at"])
    o.status = ProgramVersionOffer.STATUS_APPROVED if approve else ProgramVersionOffer.STATUS_DECLINED
    o.decided_by, o.decided_at = user, timezone.now()
    o.save(update_fields=["status", "decided_by", "decided_at"])
    return o
