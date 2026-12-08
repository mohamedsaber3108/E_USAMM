"""P19-A1-T4: cohort-scoped query helpers.

Rule: a row with cohort NULL is shared (legacy / default cohort). A row with a
cohort is visible only to a user who belongs to that cohort, as an enrolled
learner or as a CohortMember. When the cohorts flag is off, only NULL rows show.
"""
from django.db.models import Q

from .flags import cohorts_enabled
from .models import Cohort, CohortMember, ProgramEnrollment


STAFF_ROLES = (CohortMember.ROLE_INSTRUCTOR, CohortMember.ROLE_ASSISTANT)


def user_cohort_ids(user, program=None):
    """Ids of cohorts the user belongs to (enrolled or member), optionally within one program."""
    if user is None or not getattr(user, "is_authenticated", False):
        return set()
    # Learners belong to a cohort only through an ACTIVE enrolment in it. A
    # leftover learner CohortMember row grants nothing. Instructors and
    # assistants (CohortMember with a staff role) belong without an enrolment.
    staff = CohortMember.objects.filter(user=user, role__in=STAFF_ROLES)
    enrolled = ProgramEnrollment.objects.filter(user=user, cohort__isnull=False).exclude(
        status=ProgramEnrollment.STATUS_DROPPED
    )
    if program is not None:
        staff = staff.filter(cohort__program=program)
        enrolled = enrolled.filter(program=program)
    return set(staff.values_list("cohort_id", flat=True)) | set(enrolled.values_list("cohort_id", flat=True))


def scope_to_user_cohorts(qs, user, field="cohort", program=None):
    """Keep shared rows (cohort NULL) plus rows of the user's own cohorts. Nothing else."""
    shared = Q(**{f"{field}__isnull": True})
    if not cohorts_enabled():
        return qs.filter(shared)
    ids = user_cohort_ids(user, program)
    return qs.filter(shared | Q(**{f"{field}__in": ids})) if ids else qs.filter(shared)


def joinable_cohort(program, cohort_id):
    """The open cohort of this program with a free seat, or None."""
    try:
        cohort = Cohort.objects.get(pk=int(cohort_id), program=program)
    except (Cohort.DoesNotExist, TypeError, ValueError):
        return None
    if cohort.status not in Cohort.JOINABLE:
        return None
    return cohort


def seats_left(cohort):
    if cohort.capacity is None:
        return None
    taken = cohort.enrollments.exclude(status=ProgramEnrollment.STATUS_DROPPED).count()
    return max(cohort.capacity - taken, 0)
