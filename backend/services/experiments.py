"""A/B experiments (P27-15).

variant_for(user, kind) returns the learner's arm id for the one running experiment of that kind, or
"default" when the flag is off, the user is anonymous, or nothing runs. A variant only changes
presentation. Nothing here promotes a winner: an admin picks one and the choice changes nothing else.

Results use the first attempt per (learner, card) from CardAttempt after the experiment started.
shortcut: the z-test treats those first attempts as independent, but one learner has many cards, so the
p-value is optimistic. Upgrade to a per-learner or clustered test before trusting a small effect.
"""

import hashlib
import math
import re

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Count, F, OuterRef, Subquery
from django.utils import timezone

from services import p27_flags

DEFAULT = "default"
MIN_N_PER_ARM = 100  # first attempts per arm before any p-value is shown
ALPHA = 0.05  # a winner needs p below this


class ExperimentError(ValueError):
    """An admin-facing error with an English and an Arabic text."""

    def __init__(self, en, ar, conflict=False):
        super().__init__(en)
        self.en, self.ar, self.conflict = en, ar, conflict


_RUNNING = ExperimentError("another experiment of this kind is running",
                           "توجد تجربة أخرى من هذا النوع قيد التشغيل", conflict=True)


def explain():
    return {
        "en": (
            "n is how many first tries we counted in an arm. p is the chance of seeing a gap this big "
            f"if both arms were really the same: below {ALPHA} means the gap is probably real. "
            f"Each arm needs n of at least {MIN_N_PER_ARM} before p is shown."
        ),
        "ar": (
            "n هو عدد المحاولات الأولى التي حسبناها في كل مجموعة. p هو احتمال ظهور فرق بهذا الحجم "
            f"لو كانت المجموعتان متماثلتين فعلا: إذا كان أقل من {ALPHA} فالفرق غالبا حقيقي. "
            f"تحتاج كل مجموعة إلى n لا يقل عن {MIN_N_PER_ARM} قبل عرض p."
        ),
    }
MIN_VARIANTS, MAX_VARIANTS = 2, 5
_ID = re.compile(r"^[a-z0-9_\-]{1,40}$")  # same rule as services.hint_strategy
_ROW_CAP = 200_000  # shortcut: results read at most this many attempts; page or aggregate in SQL if exceeded


def enabled():
    return p27_flags.flag_on("EXPERIMENTS_ENABLED")


def clean_variants(raw):
    """Return the list of variant ids or raise ValueError."""
    if not isinstance(raw, (list, tuple)) or not MIN_VARIANTS <= len(raw) <= MAX_VARIANTS:
        raise ValueError(f"variants must be a list of {MIN_VARIANTS} to {MAX_VARIANTS} ids")
    out = []
    for v in raw:
        if not isinstance(v, str) or not _ID.match(v):
            raise ValueError("a variant id must be 1 to 40 characters: a-z, 0-9, _ and -")
        out.append(v)
    if len(set(out)) != len(out):
        raise ValueError("variant ids must be different")
    return out


def pick_variant(experiment, user):
    """Stable arm for (experiment, user): the same inputs always give the same arm."""
    variants = experiment.variants
    # Salted with the server secret, the experiment id and key: arms cannot be guessed from a user id,
    # and the same learner lands in unrelated arms in different experiments.
    raw = f"{settings.SECRET_KEY}:exp:{experiment.pk}:{experiment.key}:{user.pk}".encode()
    bucket = int.from_bytes(hashlib.sha256(raw).digest()[:4], "big") % 100
    return variants[bucket * len(variants) // 100]


def variant_for(user, kind):
    from api.analytics.models import Experiment, ExperimentAssignment

    if not enabled() or user is None or not getattr(user, "is_authenticated", False):
        return DEFAULT
    exp = Experiment.objects.filter(kind=kind, status="running").first()
    if exp is None:
        return DEFAULT
    row = ExperimentAssignment.objects.filter(experiment=exp, user=user).first()
    if row is None:
        arm = pick_variant(exp, user)
        try:
            with transaction.atomic():
                row = ExperimentAssignment.objects.create(experiment=exp, user=user, variant=arm)
        except IntegrityError:  # a parallel request made it first
            row = ExperimentAssignment.objects.filter(experiment=exp, user=user).first()
            if row is None:
                return DEFAULT
    return row.variant if row.variant in exp.variants else DEFAULT


def two_proportion_z(x1, n1, x2, n2):
    """Two-sided two-proportion z-test with a pooled rate. Returns {"z", "p", "diff"} (diff = p2 - p1)."""
    if n1 <= 0 or n2 <= 0:
        raise ValueError("both arms need at least one observation")
    p1, p2 = x1 / n1, x2 / n2
    pooled = (x1 + x2) / (n1 + n2)
    se = math.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
    if se == 0:
        return {"z": 0.0, "p": 1.0, "diff": p2 - p1}
    z = (p2 - p1) / se
    return {"z": z, "p": math.erfc(abs(z) / math.sqrt(2)), "diff": p2 - p1}


def results(experiment):
    """Per-arm counts and, once every arm has MIN_N_PER_ARM first attempts, a test of each arm vs the first."""
    from api.analytics.models import ExperimentAssignment
    from api.courses.models import CardAttempt

    arms = {v: {"learners": 0, "n": 0, "correct": 0, "hinted": 0, "seconds": 0} for v in experiment.variants}
    for row in (ExperimentAssignment.objects.filter(experiment=experiment)
                .values("variant").annotate(c=Count("id"))):
        if row["variant"] in arms:
            arms[row["variant"]]["learners"] += row["c"]
    if experiment.started_at:
        # A subquery on the assignment row (no big IN list). Only attempts made after the learner's
        # own assignment and inside the experiment window count.
        mine = ExperimentAssignment.objects.filter(experiment=experiment, user_id=OuterRef("enrollment__user_id"))
        qs = (CardAttempt.objects
              .annotate(arm=Subquery(mine.values("variant")[:1]), assigned_at=Subquery(mine.values("created_at")[:1]))
              .filter(arm__isnull=False, created_at__gte=F("assigned_at"))
              .filter(created_at__gte=experiment.started_at))
        if experiment.stopped_at:
            qs = qs.filter(created_at__lte=experiment.stopped_at)
        seen = set()
        rows = qs.order_by("created_at", "id").values_list(
            "enrollment__user_id", "card_id", "is_correct", "hint_level_used", "time_spent_sec", "arm")
        for user_id, card_id, is_correct, hint_level, seconds, variant in rows[:_ROW_CAP]:
            if (user_id, card_id) in seen:
                continue
            seen.add((user_id, card_id))
            arm = arms.get(variant)
            if arm is None:
                continue
            arm["n"] += 1
            arm["correct"] += 1 if is_correct else 0
            arm["hinted"] += 1 if hint_level else 0
            arm["seconds"] += seconds or 0
    for arm in arms.values():
        n = arm["n"]
        arm["success_rate"] = arm["correct"] / n if n else None
        arm["hint_rate"] = arm["hinted"] / n if n else None
        arm["mean_seconds"] = arm["seconds"] / n if n else None
    enough = all(a["n"] >= MIN_N_PER_ARM for a in arms.values())
    out = {"key": experiment.key, "status": experiment.status, "winner": experiment.winner,
           "min_n_per_arm": MIN_N_PER_ARM, "arms": arms, "enough_data": enough, "tests": None,
           "message": None, "message_ar": None, "explain": explain(), "significant": False}
    if not enough:
        out["message"] = "not enough data"
        out["message_ar"] = "لا توجد بيانات كافية"
        return out
    control = experiment.variants[0]
    c = arms[control]
    out["tests"] = {
        v: {
            "success": two_proportion_z(c["correct"], c["n"], arms[v]["correct"], arms[v]["n"]),
            "hint": two_proportion_z(c["hinted"], c["n"], arms[v]["hinted"], arms[v]["n"]),
        }
        for v in experiment.variants[1:]
    }
    out["significant"] = any(t["success"]["p"] < ALPHA for t in out["tests"].values())
    return out


def start(experiment, actor, request=None):
    """draft -> running. ValueError if the state is wrong or another experiment of this kind runs."""
    from api.analytics.models import Experiment
    from api.core.audit import record

    with transaction.atomic():
        exp = Experiment.objects.select_for_update().get(pk=experiment.pk)
        if exp.status != "draft":
            raise ExperimentError("only a draft experiment can start", "يمكن بدء التجربة المسودة فقط")
        if Experiment.objects.filter(kind=exp.kind, status="running").exists():
            raise _RUNNING
        exp.status, exp.started_at = "running", timezone.now()
        try:
            with transaction.atomic():
                exp.save(update_fields=["status", "started_at"])
        except IntegrityError:
            raise _RUNNING
        record(actor, "experiment_started", "Experiment", object_id=exp.pk, object_repr=exp.key,
               changes={"kind": exp.kind, "variants": exp.variants}, request=request)
    return exp


def stop(experiment, actor, request=None):
    from api.analytics.models import Experiment
    from api.core.audit import record

    with transaction.atomic():
        exp = Experiment.objects.select_for_update().get(pk=experiment.pk)
        if exp.status != "running":
            raise ExperimentError("only a running experiment can stop", "يمكن إيقاف التجربة الجارية فقط")
        exp.status, exp.stopped_at = "stopped", timezone.now()
        exp.save(update_fields=["status", "stopped_at"])
        record(actor, "experiment_stopped", "Experiment", object_id=exp.pk, object_repr=exp.key,
               changes={"kind": exp.kind}, request=request)
    return exp


def pick_winner(experiment, variant, actor, request=None, reason=""):
    """Record the admin's choice on a stopped experiment. It changes nothing else (no promotion)."""
    from api.analytics.models import Experiment
    from api.core.audit import record

    with transaction.atomic():
        exp = Experiment.objects.select_for_update().get(pk=experiment.pk)
        if exp.status != "stopped":
            raise ExperimentError("pick a winner only after the experiment has stopped",
                                  "اختر الفائز بعد إيقاف التجربة فقط")
        if not isinstance(variant, str) or variant not in exp.variants:
            raise ExperimentError("unknown variant", "مجموعة غير معروفة")
        res = results(exp)
        if not res["enough_data"]:
            low = [f"{k}: n={a['n']}" for k, a in res["arms"].items() if a["n"] < MIN_N_PER_ARM]
            raise ExperimentError(
                f"not enough data: every arm needs n of at least {MIN_N_PER_ARM} ({', '.join(low)})",
                f"لا توجد بيانات كافية: تحتاج كل مجموعة إلى n لا يقل عن {MIN_N_PER_ARM}")
        if not res["significant"]:
            raise ExperimentError(
                f"not significant: no arm beats the first with p below {ALPHA}",
                f"الفرق غير دال: لا توجد مجموعة تتفوق على الأولى بقيمة p أقل من {ALPHA}")
        before, exp.winner = exp.winner, variant
        exp.save(update_fields=["winner"])
        record(actor, "experiment_winner_picked", "Experiment", object_id=exp.pk, object_repr=exp.key,
               changes={"before": before, "after": variant}, request=request, reason=reason or None)
    return exp


def create(key, kind, variants, actor, request=None):
    from api.analytics.models import Experiment
    from api.core.audit import record

    if not isinstance(kind, str) or kind not in dict(Experiment.KINDS):
        raise ExperimentError("unknown kind", "نوع غير معروف")
    try:
        variants = clean_variants(variants)
    except ValueError as e:
        raise ExperimentError(str(e), "يجب أن تكون المجموعات قائمة من 2 إلى 5 معرفات مختلفة (a-z و 0-9 و _ و -)")
    if not isinstance(key, str) or not re.match(r"^[a-z0-9_\-]{1,60}$", key):
        raise ExperimentError("key must be 1 to 60 characters: a-z, 0-9, _ and -",
                              "يجب أن يكون المفتاح من 1 إلى 60 حرفا: a-z و 0-9 و _ و -")
    with transaction.atomic():
        try:
            with transaction.atomic():
                exp = Experiment.objects.create(key=key, kind=kind, variants=variants, created_by=actor)
        except IntegrityError:
            raise ExperimentError("an experiment with this key exists", "توجد تجربة بهذا المفتاح")
        record(actor, "experiment_created", "Experiment", object_id=exp.pk, object_repr=exp.key,
               changes={"kind": kind, "variants": variants}, request=request)
    return exp
