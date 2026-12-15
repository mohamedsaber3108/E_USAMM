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
    try:
        with transaction.atomic():  # a savepoint: a failed insert must not poison the caller's transaction
            return BuilderCostLog.objects.create(
                job=job, step=step[:40], tokens_in=tokens_in, tokens_out=tokens_out, usd=usd.quantize(Decimal("0.0001"))
            )
    except Exception:
        logger.warning("builder cost log write failed (job_id=%s step=%s)", job.pk, step, exc_info=False)
        return None


def summary(job):
    """Rows and totals for the cost view."""
    rows = list(BuilderCostLog.objects.filter(job=job))
    total = BuilderCostLog.objects.filter(job=job).aggregate(i=Sum("tokens_in"), o=Sum("tokens_out"), u=Sum("usd"))
    return {
        "job_id": job.pk,
        "program_id": job.program_id,
        "tokens_in": total["i"] or 0,
        "tokens_out": total["o"] or 0,
        "usd": str(Decimal(total["u"] or 0).quantize(Decimal("0.0001"))),
        "usd_is_estimate": True,
        "rows": [
            {"id": r.pk, "step": r.step, "tokens_in": r.tokens_in, "tokens_out": r.tokens_out, "usd": str(Decimal(r.usd).quantize(Decimal("0.0001"))),
             "created_at": r.created_at.isoformat()}
            for r in rows
        ],
    }
