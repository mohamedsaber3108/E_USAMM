"""P19-A4-T6: seat pools. Reserve and assign seats only. Nothing here charges or calls a payment provider.

Atomic: the pool row is locked (SeatPool only, no select_related), and the counter moves with a
conditional update, so a pool never goes over its seats. Release is idempotent.
Lock order: Cohort rows (by id), then the pool.
"""
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import F, Sum
from django.utils import timezone

from . import signup as signup_service
from .models import Cohort, CohortSignup, Program, ProgramEnrollment, SeatAssignment, SeatPool, Sponsor


AR = {
    "invalid_field": "قيمة غير صالحة.",
    "not_found": "غير موجود.",
    "cohort_closed": "الدفعة مغلقة.",
    "cohort_unavailable": "هذه الدفعة غير متاحة للانضمام.",
    "cohort_full": "الدفعة ممتلئة.",
    "sponsor_inactive": "انتهت اتفاقية الراعي.",
    "capacity_exceeded": "ستحجز المجموعات مقاعد أكثر من سعة الدفعة.",
    "no_active_user": "لا يوجد مستخدم نشط بهذا الرقم.",
    "domain_not_allowed": "لا يمكن لهذا النطاق البريدي أخذ مقعد في هذه المجموعة.",
    "already_seated": "المستخدم يحجز مقعدا بالفعل.",
    "pool_full": "لا يوجد مقعد شاغر في هذه المجموعة.",
    "invalid_target": "اختر دفعة أخرى من البرنامج نفسه.",
    "signup_rejected": "تم رفض طلب انضمام هذا المستخدم.",
    "age_confirmation_required": "يجب تأكيد أن المستخدم عمره 18 عاما أو أكثر.",
    "seat_conflict": "تغيرت المجموعة أثناء الطلب. حاول مرة أخرى.",
}


class SeatError(Exception):
    def __init__(self, code, detail="", status=400):
        super().__init__(code)
        self.code, self.detail, self.status = code, detail, status
        self.detail_ar = AR.get(code, "")


def _check_capacity(cohort, seats, exclude_pool_id=None):
    """Pools of one cohort may not reserve more than the cohort capacity (no limit when capacity is empty)."""
    if cohort.capacity is None:
        return
    others = SeatPool.objects.filter(cohort=cohort)
    if exclude_pool_id:
        others = others.exclude(pk=exclude_pool_id)
    reserved = others.aggregate(n=Sum("seats"))["n"] or 0
    if reserved + seats > cohort.capacity:
        raise SeatError("capacity_exceeded", "The pools would reserve more seats than the cohort capacity.", 409)


def create_pool(sponsor_id, cohort_id, seats, domain="", actor=None):
    if isinstance(seats, bool) or not isinstance(seats, int) or not 1 <= seats <= 100_000:
        raise SeatError("invalid_field", "seats")
    with transaction.atomic():
        cohort = Cohort.objects.select_for_update().filter(pk=cohort_id).first()
        sponsor = Sponsor.objects.filter(pk=sponsor_id).first()
        if cohort is None or sponsor is None:
            raise SeatError("not_found", status=404)
        if cohort.status in (Cohort.STATUS_COMPLETED, Cohort.STATUS_ARCHIVED):
            raise SeatError("cohort_closed", "The cohort is closed.", 409)
        _check_capacity(cohort, seats)
        return SeatPool.objects.create(
            sponsor=sponsor, cohort=cohort, seats=seats,
            allowed_email_domain=(domain or "").strip().lower().lstrip("@"), created_by=actor,
        )


def _lock_pool(pool_id):
    pool = SeatPool.objects.select_for_update().filter(pk=pool_id).first()
    if pool is None:
        raise SeatError("not_found", status=404)
    return pool


def assign(pool_id, user_id):
    """Give one user a seat. Returns (assignment, created). A user who already holds one gets it back (idempotent)."""
    with transaction.atomic():
        # Lock order: Cohort first (so two pools cannot over-fill one cohort), then the pool.
        cohort_id = SeatPool.objects.values_list("cohort_id", flat=True).filter(pk=pool_id).first()
        if cohort_id is None:
            raise SeatError("not_found", status=404)
        cohort = Cohort.objects.select_for_update().get(pk=cohort_id)
        pool = _lock_pool(pool_id)
        if pool.cohort_id != cohort.pk:  # the pool was transferred while we waited
            raise SeatError("seat_conflict", "The pool changed. Try again.", 409)
        user = get_user_model().objects.filter(pk=user_id, is_active=True).first()
        if user is None:
            raise SeatError("no_active_user", status=404)
        existing = SeatAssignment.objects.filter(pool=pool, user=user, status=SeatAssignment.STATUS_ACTIVE).first()
        if existing:
            return existing, False
        if Sponsor.objects.filter(pk=pool.sponsor_id).values_list("agreement_status", flat=True).first() == Sponsor.AGREEMENT_ENDED:
            raise SeatError("sponsor_inactive", "The sponsor agreement has ended.", 409)
        if cohort.status in (Cohort.STATUS_COMPLETED, Cohort.STATUS_ARCHIVED):
            raise SeatError("cohort_closed", "The cohort is closed.", 409)
        if cohort.program.status != Program.STATUS_PUBLISHED or cohort.status not in Cohort.JOINABLE:
            raise SeatError("cohort_unavailable", "This cohort is not open for signup.", 409)
        if pool.allowed_email_domain and (user.email or "").lower().rpartition("@")[2] != pool.allowed_email_domain:
            raise SeatError("domain_not_allowed", "This email domain cannot take a seat in this pool.", 403)
        if SeatAssignment.objects.filter(
            pool__cohort_id=pool.cohort_id, user=user, status=SeatAssignment.STATUS_ACTIVE
        ).exists():
            raise SeatError("already_seated", "The user holds a seat in another pool of this cohort.", 409)
        took = SeatPool.objects.filter(pk=pool.pk, seats_used__lt=F("seats")).update(seats_used=F("seats_used") + 1)
        if not took:
            raise SeatError("pool_full", "No free seat in this pool.", 409)
        _enroll_learner(cohort, user)
        return SeatAssignment.objects.create(pool=pool, user=user), True


def _enroll_learner(cohort, user):
    """Tie the seat to a cohort enrolment with the signup service (same rules and same rows as signup)."""
    signup = CohortSignup.objects.filter(cohort=cohort, user=user).first()
    if signup is not None and signup.status == CohortSignup.STATUS_REJECTED:
        raise SeatError("signup_rejected", "This user's signup was rejected.", 403)
    try:
        signup_service.check_adult(user, None)
    except signup_service.SignupError as exc:
        raise SeatError(exc.code, exc.detail, exc.http)
    already = ProgramEnrollment.objects.filter(user=user, cohort=cohort).exclude(
        status=ProgramEnrollment.STATUS_DROPPED
    ).exists()
    if not already and not signup_service._has_seat(cohort):
        raise SeatError("cohort_full", "The cohort has no free seat.", 409)
    if signup is None:
        signup = CohortSignup.objects.create(cohort=cohort, user=user, status=CohortSignup.STATUS_PENDING)
    signup_service._enroll(signup, cohort)


def release(pool_id, user_id):
    """Free a seat. Returns True if one was freed, False if the user held none (idempotent)."""
    with transaction.atomic():
        pool = _lock_pool(pool_id)
        n = SeatAssignment.objects.filter(
            pool=pool, user_id=user_id, status=SeatAssignment.STATUS_ACTIVE
        ).update(status=SeatAssignment.STATUS_RELEASED, released_at=timezone.now())
        if n:
            SeatPool.objects.filter(pk=pool.pk, seats_used__gte=n).update(seats_used=F("seats_used") - n)
        return bool(n)


def transfer(pool_id, to_cohort_id):
    """Move a pool, with its assigned seats, to another cohort of the same program."""
    with transaction.atomic():
        current = SeatPool.objects.values_list("cohort_id", flat=True).filter(pk=pool_id).first()
        if current is None:
            raise SeatError("not_found", status=404)
        ids = sorted({current, to_cohort_id})
        locked = {c.pk: c for c in Cohort.objects.select_for_update().filter(pk__in=ids).order_by("pk")}
        pool = _lock_pool(pool_id)
        src, dst = locked.get(pool.cohort_id), locked.get(to_cohort_id)
        if src is None or dst is None:
            raise SeatError("not_found", status=404)
        if src.pk == dst.pk or src.program_id != dst.program_id:
            raise SeatError("invalid_target", "Pick another cohort of the same program.")
        if dst.status in (Cohort.STATUS_COMPLETED, Cohort.STATUS_ARCHIVED):
            raise SeatError("cohort_closed", "The target cohort is closed.", 409)
        _check_capacity(dst, pool.seats)
        mine = SeatAssignment.objects.filter(pool=pool, status=SeatAssignment.STATUS_ACTIVE).values("user_id")
        if SeatAssignment.objects.filter(
            pool__cohort=dst, user_id__in=mine, status=SeatAssignment.STATUS_ACTIVE
        ).exists():
            raise SeatError("already_seated", "A seated user already holds a seat in the target cohort.", 409)
        pool.cohort = dst
        pool.save(update_fields=["cohort", "updated_at"])
        return pool
