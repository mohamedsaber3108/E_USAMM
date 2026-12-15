"""A/B experiments (P27-15).

variant_for(user, kind) returns the learner's arm id for the one running experiment of that kind, or
"default" when the flag is off, the user is anonymous, or nothing runs. A variant only changes
presentation. Nothing here promotes a winner: an admin picks one and the choice changes nothing else.

Results use the first attempt per (learner, card) from CardAttempt after the experiment started.
shortcut: the z-test treats those first attempts as independent, but one learner has many cards, so the
p-value is optimistic. Upgrade to a per-learner or clustered test before trusting a small effect.
"""

import math
import re

from django.db import IntegrityError, transaction
from django.utils import timezone

from api.admin_ai import flags
from services import p27_flags

DEFAULT = "default"
MIN_N_PER_ARM = 100  # first attempts per arm before any p-value is shown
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
    return variants[flags.bucket(f"exp:{experiment.key}", user) * len(variants) // 100]


def variant_for(user, kind):
    from api.analytics.models import Experiment, ExperimentAssignment

    if not enabled() or user is None or not getattr(user, "is_authenticated", False):
        return DEFAULT
    exp = Experiment.objects.filter(kind=kind, status="running").first()
    if exp is None:
        return DEFAULT
    row = ExperimentAssignment.objects.filter(experiment=exp, user=user).first()
    if row is None:
        try:
            with transaction.atomic():
                row = ExperimentAssignment.objects.create(
                    experiment=exp, user=user, variant=pick_variant(exp, user))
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

    arm_of = dict(ExperimentAssignment.objects.filter(experiment=experiment).values_list("user_id", "variant"))
    arms = {v: {"learners": 0, "n": 0, "correct": 0, "hinted": 0, "seconds": 0} for v in experiment.variants}
    for variant in arm_of.values():
        if variant in arms:
            arms[variant]["learners"] += 1
    if arm_of and experiment.started_at:
        qs = CardAttempt.objects.filter(
            enrollment__user_id__in=list(arm_of), created_at__gte=experiment.started_at)
        if experiment.stopped_at:
            qs = qs.filter(created_at__lte=experiment.stopped_at)
        seen = set()
        rows = qs.order_by("created_at", "id").values_list(
            "enrollment__user_id", "card_id", "is_correct", "hint_level_used", "time_spent_sec")
        for user_id, card_id, is_correct, hint_level, seconds in rows[:_ROW_CAP]:
            if (user_id, card_id) in seen:
                continue
            seen.add((user_id, card_id))
            arm = arms.get(arm_of[user_id])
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
           "message": None}
    if not enough:
        out["message"] = "not enough data"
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
    return out


def start(experiment, actor, request=None):
    """draft -> running. ValueError if the state is wrong or another experiment of this kind runs."""
    from api.analytics.models import Experiment
    from api.core.audit import record

    with transaction.atomic():
        exp = Experiment.objects.select_for_update().get(pk=experiment.pk)
        if exp.status != "draft":
            raise ValueError("only a draft experiment can start")
        if Experiment.objects.filter(kind=exp.kind, status="running").exists():
            raise ValueError("another experiment of this kind is running")
        exp.status, exp.started_at = "running", timezone.now()
        try:
            with transaction.atomic():
                exp.save(update_fields=["status", "started_at"])
        except IntegrityError:
            raise ValueError("another experiment of this kind is running")
        record(actor, "experiment_started", "Experiment", object_id=exp.pk, object_repr=exp.key,
               changes={"kind": exp.kind, "variants": exp.variants}, request=request)
    return exp


def stop(experiment, actor, request=None):
    from api.analytics.models import Experiment
    from api.core.audit import record

    with transaction.atomic():
        exp = Experiment.objects.select_for_update().get(pk=experiment.pk)
        if exp.status != "running":
            raise ValueError("only a running experiment can stop")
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
            raise ValueError("pick a winner only after the experiment has stopped")
        if variant not in exp.variants:
            raise ValueError("unknown variant")
        before, exp.winner = exp.winner, variant
        exp.save(update_fields=["winner"])
        record(actor, "experiment_winner_picked", "Experiment", object_id=exp.pk, object_repr=exp.key,
               changes={"before": before, "after": variant}, request=request, reason=reason or None)
    return exp


def create(key, kind, variants, actor, request=None):
    from api.analytics.models import Experiment
    from api.core.audit import record

    if kind not in dict(Experiment.KINDS):
        raise ValueError("unknown kind")
    variants = clean_variants(variants)
    if not isinstance(key, str) or not re.match(r"^[a-z0-9_\-]{1,60}$", key):
        raise ValueError("key must be 1 to 60 characters: a-z, 0-9, _ and -")
    with transaction.atomic():
        try:
            with transaction.atomic():
                exp = Experiment.objects.create(key=key, kind=kind, variants=variants, created_by=actor)
        except IntegrityError:
            raise ValueError("an experiment with this key exists")
        record(actor, "experiment_created", "Experiment", object_id=exp.pk, object_repr=exp.key,
               changes={"kind": kind, "variants": variants}, request=request)
    return exp
