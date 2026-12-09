"""P19-A2-T2: what a learner may see of a cohort's materials.

One place decides. A row reaches a learner only when ALL of these hold:
visibility is published or scheduled, every release rule is met, and the row
is shared by the program (cohort NULL) or belongs to this very cohort.
"""
from django.db.models import Q
from django.utils import timezone

from .models import ProgramMaterial


def is_learner_member(user, cohort):
    """Staff roles of the cohort, or a learner with a live enrolment in it."""
    from .cohort_scope import user_cohort_ids

    return cohort.pk in user_cohort_ids(user, cohort.program)


def learner_materials(cohort, now=None):
    now = now or timezone.now()
    rows = (
        ProgramMaterial.objects.filter(program_id=cohort.program_id, visibility__in=ProgramMaterial.LEARNER_VISIBLE)
        .filter(Q(cohort__isnull=True) | Q(cohort=cohort))
        .select_related("release_session")
        .order_by("order", "id")
    )
    return [m for m in rows if m.is_released(now)]


def learner_payload(m, lang):
    """Only the fields a learner needs. No visibility, no release rule, no ids of other things."""
    ar = (lang or "").lower().startswith("ar")
    return {
        "id": m.pk,
        "kind": m.kind,
        "title": (m.title_ar if ar and m.title_ar else m.title_en),
        "description": (m.description_ar if ar and m.description_ar else m.description_en),
        "url": m.url,
        "order": m.order,
    }
