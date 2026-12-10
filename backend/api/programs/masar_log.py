"""P22-A3-T3: one audit row for every Masar program answer: role, program, cohort, sources, tokens, cost.

Tokens and cost are not measured here. Each model call already wrote an AIUsageLog row (feature
"learning_coach:<role>", program_id, cohort_id, cost_usd) because the view runs inside
ai_usage_log.program_scope(). This row sums those rows and names the sources.
It never holds the question, the answer or any prompt text.
shortcut: the sum is found by user, program, cohort and start time, so two answers of the same user in the
same cohort at the same moment can share rows; link by id when a column is allowed (needs a migration).
"""
import logging
from decimal import Decimal

from django.db import transaction
from django.db.models import Sum

from api.core.audit import record

logger = logging.getLogger(__name__)

AUDIT_ACTION = "masar_program_call"
MAX_SOURCES = 50


def log_call(user, surface, role, program_id, cohort_id, sources, started_at):
    """Best effort. Returns the audit row or None. A failure here never breaks the answer."""
    try:
        from api.core.models import AIUsageLog

        with transaction.atomic():  # the sums and the write share one savepoint
            rows = AIUsageLog.objects.filter(
                user=user, program_id=program_id, cohort_id=cohort_id, created_at__gte=started_at
            )
            totals = rows.aggregate(tokens=Sum("total_tokens"), cost=Sum("cost_usd"))
            return record(
                user, AUDIT_ACTION, "Cohort", object_id=cohort_id, object_repr=f"{surface} {role}",
                changes={
                    "surface": surface,
                    "role": role,
                    "program_id": program_id,
                    "cohort_id": cohort_id,
                    "sources": list(sources)[:MAX_SOURCES],
                    "model_calls": rows.count(),
                    "total_tokens": int(totals["tokens"] or 0),
                    "cost_usd": str(totals["cost"] if totals["cost"] is not None else Decimal("0")),
                },
                strict=False,
            )
    except Exception as exc:
        logger.warning("masar program log failed: %s", type(exc).__name__)
        return None
