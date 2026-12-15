"""B1c: builder cost log (A3-T4). Every builder AI call is logged to BuilderCostLog with its real token counts.

The AI gateway already writes one AIUsageLog row per model call (tokens, estimated USD, program). This module
only READS those rows back for the one call the builder just made, and copies the sums to BuilderCostLog for the
job. A signal receiver collects the rows made inside `capture()`. It runs in the same thread and context, so
another admin's parallel call is never mixed in. No number is made up: a call with no usage reply logs 0 tokens,
and a model with no list price logs 0 USD (the AIUsageLog row keeps cost_usd empty in that case).

shortcut: USD is the gateway's estimate from list prices, not the AWS bill. Use the bill when it has an API.
shortcut: a call that runs in another thread (a worker pool inside the gateway) is not seen. None does today.
"""
import contextlib
import contextvars
import logging
from decimal import Decimal

from django.db import transaction
from django.db.models import Sum
from django.db.models.signals import post_save

from api.core.models import AIUsageLog

from .models_builder import BuilderCostLog

logger = logging.getLogger(__name__)

_rows = contextvars.ContextVar("builder_cost_rows", default=None)

UNPRICED = "|nopr"  # step suffix: the model had no list price, so the USD is unknown (not zero)
REASON_EN = "price unknown for model"
REASON_AR = "سعر النموذج غير معروف"


def _on_usage(sender, instance, created, **kwargs):
    rows = _rows.get()
    if created and rows is not None:
        rows.append(instance)


post_save.connect(_on_usage, sender=AIUsageLog, dispatch_uid="programs_builder_cost_capture")


@contextlib.contextmanager
def capture(job, step):
    """Collect the AIUsageLog rows the gateway writes inside the block, then log them for the job.

    The log is written even when the block raises (the money was spent). A failed log write is warned about and
    never breaks the caller.
    """
    rows = []
    token = _rows.set(rows)
    try:
        yield rows
    finally:
        _rows.reset(token)
        log_rows(job, step, rows)


def log_rows(job, step, rows):
    """One BuilderCostLog row for the step. Nothing is written when the gateway wrote no usage row."""
    if not rows:
        return None
    tokens_in = sum(r.input_tokens or 0 for r in rows)
    tokens_out = sum(r.output_tokens or 0 for r in rows)
    usd = sum((r.cost_usd or Decimal(0) for r in rows), Decimal(0))
    unpriced = any(r.cost_usd is None for r in rows)
    # shortcut: BuilderCostLog.usd is not nullable and B1c adds no migration, so "price unknown" is kept as a suffix
    # on the step. Make usd nullable in the next programs migration and drop the suffix.
    step = step[: 40 - len(UNPRICED)] + UNPRICED if unpriced else step[:40]
    try:
        with transaction.atomic():  # a savepoint: a failed insert must not poison the caller's transaction
            return BuilderCostLog.objects.create(
                job=job, step=step, tokens_in=tokens_in, tokens_out=tokens_out, usd=usd.quantize(Decimal("0.0001"))
            )
    except Exception:
        logger.warning("builder cost log write failed (job_id=%s step=%s)", job.pk, step, exc_info=False)
        return None


def summary(job):
    """Rows and totals for the cost view."""
    rows = list(BuilderCostLog.objects.filter(job=job))
    total = BuilderCostLog.objects.filter(job=job).aggregate(i=Sum("tokens_in"), o=Sum("tokens_out"), u=Sum("usd"))
    out_rows = []
    for r in rows:
        unknown = r.step.endswith(UNPRICED)
        out_rows.append({
            "id": r.pk, "step": r.step[: -len(UNPRICED)] if unknown else r.step,
            "tokens_in": r.tokens_in, "tokens_out": r.tokens_out,
            "usd": None if unknown else _q(r.usd), "usd_reason": REASON_EN if unknown else "",
            "usd_reason_ar": REASON_AR if unknown else "", "created_at": r.created_at.isoformat(),
        })
    unknown_any = any(r["usd"] is None for r in out_rows)
    return {
        "job_id": job.pk,
        "program_id": job.program_id,
        "tokens_in": total["i"] or 0,
        "tokens_out": total["o"] or 0,
        # a total with an unknown part is unknown: the known part is shown on its own, never as the whole
        "usd": None if unknown_any else _q(total["u"] or 0),
        "usd_known_part": _q(total["u"] or 0),
        "usd_reason": REASON_EN if unknown_any else "",
        "usd_reason_ar": REASON_AR if unknown_any else "",
        "usd_is_estimate": True,
        "rows": out_rows,
    }


def _q(value):
    return str(Decimal(value).quantize(Decimal("0.0001")))


def program_summary(program_id):
    """Builder AI cost of one program, summed from the gateway's own AIUsageLog rows (all jobs of the program)."""
    rows = AIUsageLog.objects.filter(program_id=program_id, feature__contains=":program_builder")
    total = rows.aggregate(i=Sum("input_tokens"), o=Sum("output_tokens"), u=Sum("cost_usd"))
    unpriced = rows.filter(cost_usd__isnull=True).count()
    return {
        "program_id": program_id,
        "calls": rows.count(),
        "tokens_in": total["i"] or 0,
        "tokens_out": total["o"] or 0,
        "usd": None if unpriced else _q(total["u"] or 0),
        "usd_known_part": _q(total["u"] or 0),
        "unpriced_calls": unpriced,
        "usd_reason": REASON_EN if unpriced else "",
        "usd_reason_ar": REASON_AR if unpriced else "",
        "usd_is_estimate": True,
    }
