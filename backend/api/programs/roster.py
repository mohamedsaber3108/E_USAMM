"""P19-A4: cohort roster. The import adapter (P24 registry), and remove / move of one member.

The adapter enrols people who already have an account. People without one are skipped: make
them first with the people import. The learner belongs to the cohort through an ACTIVE program
enrolment in it (see cohort_scope), so enrol = enrolment + learner CohortMember row.

Undo removes only what this batch added, and keeps anyone with progress, a certificate, a
finished or dropped enrolment, or an order (shortcut: orders carry no program link, so any
order of that user keeps them; there is no attendance table yet, add it here when there is one).
"""
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from api.core.audit import record
from api.people.adapters import REGISTRY, ImportAdapter, register

from . import services
from .models import Cohort, CohortMember, ProgramCertificate, ProgramEnrollment, ProgramItemProgress

ADAPTER_NAME = "cohort_roster"
CLOSED = (Cohort.STATUS_COMPLETED, Cohort.STATUS_ARCHIVED)


class RosterRefused(Exception):
    def __init__(self, code, detail="", status=400):
        super().__init__(code)
        self.code, self.detail, self.status = code, detail, status


def seats_taken(cohort):
    return cohort.enrollments.exclude(status=ProgramEnrollment.STATUS_DROPPED).count()


def cohort_problems(cohort, today=None):
    """Why nobody can be added to this cohort now (empty list = fine)."""
    today = today or timezone.localdate()
    problems = []
    if cohort is None:
        return ["The cohort does not exist."]
    if cohort.status in CLOSED:
        problems.append("The cohort is closed.")
    if cohort.ends_on and cohort.ends_on < today:
        problems.append("The cohort has already ended.")
    return problems


def _in_use(enrollment, cohort):
    """True when removing this enrolment could lose someone's work or money."""
    from api.payments.models import Order

    if enrollment.status != ProgramEnrollment.STATUS_ACTIVE or enrollment.progress_percentage:
        return True
    if enrollment.item_progress.exclude(status=ProgramItemProgress.STATUS_NOT_STARTED).exists():
        return True
    if ProgramCertificate.objects.filter(user_id=enrollment.user_id, program_id=cohort.program_id, cohort=cohort).exists():
        return True
    return Order.objects.filter(user_id=enrollment.user_id).exists()


def _cohort_of(batch):
    return Cohort.objects.filter(pk=(batch.target or {}).get("cohort_id")).first()


def _user_ids(batch):
    return {r.existing.get("id") for r in batch.rows.filter(status="existing") if (r.existing or {}).get("kind") == "user"}


def _would_enrol(batch, cohort):
    """Accounts in the batch that have no enrolment yet in this cohort or anywhere in its program."""
    users = _user_ids(batch)
    busy = set(
        ProgramEnrollment.objects.filter(user_id__in=users, program_id=cohort.program_id)
        .filter(Q(cohort=cohort) | ~Q(status=ProgramEnrollment.STATUS_DROPPED))
        .values_list("user_id", flat=True)
    )
    return users - busy


class CohortRosterAdapter(ImportAdapter):
    """Registered in people.adapters.REGISTRY (see apps.ready). Same four steps as the people kind."""

    name = ADAPTER_NAME
    actions = ("enrol",)
    actionable = ("existing",)  # only rows that match an account are work

    def validate(self, batch, action):
        from .flags import cohorts_enabled

        problems = []
        if action not in self.actions:
            problems.append("Unknown action.")
        if not cohorts_enabled():
            problems.append("Cohorts are off.")
        cohort = _cohort_of(batch)
        problems += cohort_problems(cohort)
        if cohort is not None and cohort.capacity is not None:
            n = len(_would_enrol(batch, cohort))
            if n > max(cohort.capacity - seats_taken(cohort), 0):
                problems.append("The cohort does not have enough free seats.")
        return problems

    def preview(self, batch):
        cohort = _cohort_of(batch)
        users = _user_ids(batch)
        would = _would_enrol(batch, cohort) if cohort else set()
        return {
            "counts": batch.counts, "actions": list(self.actions),
            "cohort_id": cohort.pk if cohort else None,
            "would_enrol": len(would),
            "already_in_cohort": len(users) - len(would),
            "no_account": batch.rows.filter(status="new").count(),
            "seats_left": None if not cohort or cohort.capacity is None else max(cohort.capacity - seats_taken(cohort), 0),
        }

    def apply(self, batch, row, ctx):
        if row.status == "duplicate":
            return "skipped_duplicate", ""
        if row.status == "new" or (row.existing or {}).get("kind") == "contact":
            return "skipped_no_account", ""
        if row.status != "existing":
            return "error", (row.reasons or ["invalid"])[0][:40]
        # Lock the cohort row first (no select_related: Postgres cannot lock a nullable join).
        cohort = Cohort.objects.select_for_update().filter(pk=(batch.target or {}).get("cohort_id")).first()
        if cohort_problems(cohort):
            return "error", "cohort_closed"
        user = get_user_model().objects.filter(pk=row.existing.get("id"), is_active=True).first()
        if user is None:
            return "error", "no_active_user"
        row.user = user
        mine = ProgramEnrollment.objects.filter(user=user, program_id=cohort.program_id)
        here = mine.filter(cohort=cohort).first()
        if here is not None:
            return ("skipped_removed" if here.status == ProgramEnrollment.STATUS_DROPPED else "skipped_existing"), ""
        if mine.exclude(status=ProgramEnrollment.STATUS_DROPPED).exists():
            return "skipped_other_cohort", ""  # use move, so progress and certificates stay together
        if cohort.capacity is not None and seats_taken(cohort) >= cohort.capacity:
            return "error", "cohort_full"
        enrollment = ProgramEnrollment.objects.create(
            user=user, program_id=cohort.program_id, cohort=cohort, status=ProgramEnrollment.STATUS_ACTIVE
        )
        CohortMember.objects.get_or_create(cohort=cohort, user=user, role=CohortMember.ROLE_LEARNER)
        services.recompute(enrollment)
        return "enrolled", ""

    def undo(self, batch, row, ctx):
        if row.outcome != "enrolled":
            return row.outcome
        cohort = _cohort_of(batch)
        if cohort is None or row.user_id is None:
            return "undone"
        enrollment = ProgramEnrollment.objects.select_for_update().filter(
            user_id=row.user_id, program_id=cohort.program_id, cohort=cohort
        ).first()
        if enrollment is None:
            return "undone"
        if enrollment.enrolled_at < batch.created_at or _in_use(enrollment, cohort):
            return "kept_in_use"
        enrollment.delete()  # progress rows go with it; nothing else points here (checked above)
        CohortMember.objects.filter(cohort=cohort, user_id=row.user_id, role=CohortMember.ROLE_LEARNER).delete()
        return "undone"

def get_adapter_preview(batch):
    return REGISTRY[ADAPTER_NAME].preview(batch)


def register_adapter():
    if ADAPTER_NAME not in REGISTRY:
        register(CohortRosterAdapter())


# ------------------------------------------------------------------ list, remove, move

def roster_rows(cohort, status=None, role=None):
    """Learners (from enrolments) and staff members (CohortMember) of one cohort, as plain dicts."""
    out = []
    if role in (None, "", CohortMember.ROLE_LEARNER):
        qs = cohort.enrollments.select_related("user").order_by("id")
        if status:
            qs = qs.filter(status=status)
        for e in qs:
            out.append({
                "user_id": e.user_id, "email": e.user.email, "name": e.user.get_full_name(),
                "role": CohortMember.ROLE_LEARNER, "status": e.status,
                "progress": e.progress_percentage, "joined_at": e.enrolled_at.isoformat(),
            })
    if role in (None, "", CohortMember.ROLE_INSTRUCTOR, CohortMember.ROLE_ASSISTANT) and status in (None, "", "active"):
        qs = cohort.members.select_related("user").exclude(role=CohortMember.ROLE_LEARNER).order_by("id")
        if role:
            qs = qs.filter(role=role)
        for m in qs:
            out.append({
                "user_id": m.user_id, "email": m.user.email, "name": m.user.get_full_name(),
                "role": m.role, "status": "active", "progress": None, "joined_at": m.added_at.isoformat(),
            })
    return out


def remove_member(actor, cohort_id, user_id, role=CohortMember.ROLE_LEARNER, request=None):
    """Learner: the enrolment becomes dropped (kept, so progress and certificates stay). Staff role: row removed."""
    with transaction.atomic():
        cohort = Cohort.objects.select_for_update().filter(pk=cohort_id).first()
        if cohort is None:
            raise RosterRefused("not_found", status=404)
        if role == CohortMember.ROLE_LEARNER:
            e = ProgramEnrollment.objects.select_for_update().filter(user_id=user_id, cohort=cohort).first()
            if e is None:
                raise RosterRefused("not_found", status=404)
            # A finished or certificated learner keeps their record: never turn it into "dropped".
            # shortcut: no attendance table exists yet; add its check here when there is one.
            if e.status == ProgramEnrollment.STATUS_COMPLETED:
                raise RosterRefused("already_completed", "This learner finished the program and cannot be removed.", 409)
            if ProgramCertificate.objects.filter(user_id=user_id, program_id=cohort.program_id, cohort=cohort).exists():
                raise RosterRefused("has_certificate", "A certificate was issued in this cohort.", 409)
            if e.status != ProgramEnrollment.STATUS_DROPPED:
                e.status = ProgramEnrollment.STATUS_DROPPED
                e.save(update_fields=["status"])
            CohortMember.objects.filter(cohort=cohort, user_id=user_id, role=role).delete()
        else:
            n, _ = CohortMember.objects.filter(cohort=cohort, user_id=user_id, role=role).delete()
            if not n:
                raise RosterRefused("not_found", status=404)
        record(actor, "cohort_member_removed", "Cohort", object_id=cohort.pk,
               changes={"user_id": user_id, "role": role}, request=request)


def move_member(actor, cohort_id, user_id, to_cohort_id, request=None):
    """Move one learner to another cohort of the same program. Progress goes with the enrolment."""
    ids = sorted({cohort_id, to_cohort_id})
    with transaction.atomic():
        locked = {c.pk: c for c in Cohort.objects.select_for_update().filter(pk__in=ids).order_by("pk")}
        src, dst = locked.get(cohort_id), locked.get(to_cohort_id)
        if src is None or dst is None:
            raise RosterRefused("not_found", status=404)
        if src.pk == dst.pk or src.program_id != dst.program_id:
            raise RosterRefused("invalid_target", "Pick another cohort of the same program.")
        problems = cohort_problems(dst)
        if problems:
            raise RosterRefused("cohort_closed", problems[0], 409)
        e = ProgramEnrollment.objects.select_for_update().filter(user_id=user_id, cohort=src).first()
        if e is None or e.status == ProgramEnrollment.STATUS_DROPPED:
            raise RosterRefused("not_found", status=404)
        if ProgramEnrollment.objects.filter(user_id=user_id, cohort=dst).exists():
            raise RosterRefused("already_in_target", "", 409)
        if ProgramCertificate.objects.filter(user_id=user_id, program_id=src.program_id, cohort=src).exists():
            raise RosterRefused("has_certificate", "A certificate was issued in this cohort.", 409)
        if dst.capacity is not None and seats_taken(dst) >= dst.capacity:
            raise RosterRefused("cohort_full", "", 409)
        e.cohort = dst
        e.save(update_fields=["cohort"])
        CohortMember.objects.filter(cohort=src, user_id=user_id, role=CohortMember.ROLE_LEARNER).delete()
        CohortMember.objects.get_or_create(cohort=dst, user_id=user_id, role=CohortMember.ROLE_LEARNER)
        record(actor, "cohort_member_moved", "Cohort", object_id=src.pk,
               changes={"user_id": user_id, "to_cohort_id": dst.pk}, request=request)
