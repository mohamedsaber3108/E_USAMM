"""P19-A4-T1/T5: cohort signup modes, capacity, waitlist.

Seats live on ProgramEnrollment (not dropped = a taken seat). CohortSignup is the
request record. Every function that changes seats runs inside transaction.atomic()
and locks the cohort row first (Cohort only, no select_related, so Postgres
accepts it). Paid programs only record an intent here; RQ-021 creates the order.
"""
from django.db import connection, transaction
from django.db.models import Q
from django.utils import timezone

from . import services
from .models import Cohort, CohortMember, CohortSignup, Program, ProgramCertificate, ProgramEnrollment

S = CohortSignup


class SignupError(Exception):
    def __init__(self, code, detail, http=400):
        super().__init__(detail)
        self.code, self.detail, self.http = code, detail, http


def lock_cohort(cohort_id):
    return Cohort.objects.select_for_update().get(pk=cohort_id)


def seats_free(cohort):
    """Free seats, or None for no limit. Call with the cohort row locked."""
    if cohort.capacity is None:
        return None
    taken = cohort.enrollments.exclude(status=ProgramEnrollment.STATUS_DROPPED).count()
    return max(cohort.capacity - taken, 0)


def _has_seat(cohort):
    free = seats_free(cohort)
    return free is None or free > 0


def check_adult(user, confirm_18):
    """18+ gate: the profile must hold a confirmation, or the request must give one now."""
    profile = getattr(user, "profile", None)
    if profile is None:
        raise SignupError("age_confirmation_required", "Confirm that you are 18 or older.", 403)
    if profile.age_confirmed_at is not None:
        return
    if confirm_18 is not True:
        raise SignupError("age_confirmation_required", "Confirm that you are 18 or older.", 403)
    profile.age_confirmed_at = timezone.now()
    profile.save(update_fields=["age_confirmed_at"])


def _enroll(signup, cohort):
    enrollment, _ = ProgramEnrollment.objects.get_or_create(user=signup.user, program=cohort.program, cohort=cohort)
    if enrollment.status == ProgramEnrollment.STATUS_DROPPED:
        enrollment.status = ProgramEnrollment.STATUS_ACTIVE
        enrollment.save(update_fields=["status"])
    CohortMember.objects.get_or_create(cohort=cohort, user=signup.user, role=CohortMember.ROLE_LEARNER)
    signup.status = S.STATUS_ENROLLED
    signup.save(update_fields=["status", "updated_at"])
    return enrollment


def _queue(signup):
    signup.status = S.STATUS_WAITLISTED
    signup.queued_at = timezone.now()
    signup.save(update_fields=["status", "queued_at", "updated_at"])


def _admit(signup, cohort):
    """A person who is allowed in: a seat if one is free, else the waitlist."""
    if _has_seat(cohort):
        _enroll(signup, cohort)
    else:
        _queue(signup)


def promote_waitlist(cohort):
    """Move waitlisted people, oldest first, into free seats. Call with the cohort locked."""
    moved = []
    for signup in S.objects.filter(cohort=cohort, status=S.STATUS_WAITLISTED).order_by("queued_at", "id"):
        if not _has_seat(cohort):
            break
        _enroll(signup, cohort)
        moved.append(signup)
    return moved


def request_signup(user, cohort_id, confirm_18=None):
    """Learner signup. Returns the CohortSignup. Raises SignupError."""
    with transaction.atomic():
        cohort = lock_cohort(cohort_id)
        program = cohort.program
        if program.status != Program.STATUS_PUBLISHED or cohort.status not in Cohort.JOINABLE:
            raise SignupError("cohort_unavailable", "This cohort is not open for signup.", 400)
        signup = S.objects.filter(cohort=cohort, user=user).first()
        if signup and signup.status in (S.STATUS_ENROLLED, S.STATUS_PENDING, S.STATUS_WAITLISTED, S.STATUS_PAYMENT_INTENT):
            return signup  # idempotent
        if signup and signup.status == S.STATUS_REJECTED:
            raise SignupError("signup_rejected", "Your signup was rejected.", 403)
        if cohort.signup_mode == Cohort.SIGNUP_CLOSED:
            raise SignupError("signup_closed", "Signup is closed for this cohort.", 403)
        invited = signup is not None and signup.status == S.STATUS_INVITED
        if cohort.signup_mode == Cohort.SIGNUP_INVITE_ONLY and not invited:
            raise SignupError("invite_only", "This cohort is by invitation only.", 403)
        check_adult(user, confirm_18)
        if signup is None:
            signup = S.objects.create(cohort=cohort, user=user, status=S.STATUS_PENDING)
        if cohort.signup_mode == Cohort.SIGNUP_APPROVAL and not invited:
            # Staff approval comes first, also for paid programs.
            signup.status = S.STATUS_PENDING
            signup.save(update_fields=["status", "updated_at"])
        elif program.access_mode != Program.ACCESS_FREE:
            # Intent only. No seat, no enrolment: RQ-021 turns it into an order.
            signup.status = S.STATUS_PAYMENT_INTENT
            signup.save(update_fields=["status", "updated_at"])
        else:
            _admit(signup, cohort)
        return signup


def decide(signup_id, staff, approve):
    """Staff approve or reject. Returns (signup, previous_status). Raises SignupError."""
    with transaction.atomic():
        cohort_id = S.objects.values_list("cohort_id", flat=True).filter(pk=signup_id).first()
        if cohort_id is None:
            raise SignupError("not_found", "No such signup.", 404)
        cohort = lock_cohort(cohort_id)
        signup = S.objects.select_for_update().get(pk=signup_id)
        if signup.user_id == staff.pk:
            raise SignupError("self_decision", "You cannot decide your own signup.", 403)
        if signup.status != S.STATUS_PENDING:
            raise SignupError("not_pending", "Only a pending signup can be decided.", 409)
        previous = signup.status
        signup.decided_by = staff
        signup.decided_at = timezone.now()
        if approve and cohort.program.access_mode != Program.ACCESS_FREE:
            # Approved, but a paid program only records the intent (RQ-021 makes the order).
            signup.status = S.STATUS_PAYMENT_INTENT
            signup.save(update_fields=["status", "decided_by", "decided_at", "updated_at"])
        elif approve:
            _admit(signup, cohort)
            signup.save(update_fields=["decided_by", "decided_at", "updated_at"])
        else:
            signup.status = S.STATUS_REJECTED
            signup.save(update_fields=["status", "decided_by", "decided_at", "updated_at"])
        return signup, previous


def withdraw(user, cohort_id):
    """Learner leaves (or leaves the queue). A freed seat goes to the waitlist."""
    with transaction.atomic():
        cohort = lock_cohort(cohort_id)
        signup = S.objects.filter(cohort=cohort, user=user).first()
        if signup is None or signup.status in (S.STATUS_WITHDRAWN, S.STATUS_REJECTED):
            raise SignupError("not_found", "No signup to withdraw.", 404)
        if signup.status == S.STATUS_ENROLLED:
            # Lock order everywhere: Cohort first, then the enrolment.
            rows = list(
                ProgramEnrollment.objects.select_for_update().filter(user=user, program=cohort.program, cohort=cohort)
            )
            # A finished or certificated learner keeps their record (same rule as roster remove_member).
            if any(e.status == ProgramEnrollment.STATUS_COMPLETED for e in rows):
                raise SignupError("already_completed", "You finished this program and cannot withdraw.", 409)
            # A certificate with no cohort (legacy) or one linked to this enrolment counts too.
            if ProgramCertificate.objects.filter(
                Q(cohort=cohort) | Q(cohort__isnull=True) | Q(enrollment__in=rows),
                user=user,
                program=cohort.program,
            ).exists():
                raise SignupError("has_certificate", "A certificate was issued, so you cannot withdraw.", 409)
            for e in rows:
                if e.status != ProgramEnrollment.STATUS_DROPPED:
                    e.status = ProgramEnrollment.STATUS_DROPPED
                    e.save(update_fields=["status"])
        _end_learner_membership(cohort, user.pk)
        signup.status = S.STATUS_WITHDRAWN
        signup.save(update_fields=["status", "updated_at"])
        promote_waitlist(cohort)
        return signup


def _end_learner_membership(cohort, user_id):
    """The model has no inactive flag, so the learner-role row is removed."""
    CohortMember.objects.filter(cohort=cohort, user_id=user_id, role=CohortMember.ROLE_LEARNER).delete()


def lock_cohort_before_enrollment_save(sender, instance, **kwargs):
    """pre_save: inside a transaction, take the Cohort lock before the enrolment row is written."""
    if instance.cohort_id is not None and instance.pk and connection.in_atomic_block:
        lock_cohort(instance.cohort_id)


def on_enrollment_saved(sender, instance, **kwargs):
    """Auto-promote: a cohort enrolment that is saved as dropped frees a seat."""
    if instance.cohort_id is None or instance.status != ProgramEnrollment.STATUS_DROPPED:
        return
    with transaction.atomic():
        cohort = lock_cohort(instance.cohort_id)
        _end_learner_membership(cohort, instance.user_id)
        S.objects.filter(cohort=cohort, user_id=instance.user_id, status=S.STATUS_ENROLLED).update(
            status=S.STATUS_WITHDRAWN, updated_at=timezone.now()
        )
        promote_waitlist(cohort)


def refresh(signup):
    """Keep progress fresh for a learner who just got a seat."""
    enrollment = ProgramEnrollment.objects.filter(
        user=signup.user, program=signup.cohort.program, cohort=signup.cohort
    ).first()
    if enrollment and signup.status == S.STATUS_ENROLLED:
        services.recompute(enrollment)
