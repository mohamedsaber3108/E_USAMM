"""P08 T1 (ADR-P08-007): one AIUsageLog row per model call.

Stores feature, model, token counts, latency, user and success. It never
stores the prompt or the answer text. A failed write is logged and ignored so
it can never break the model call.

shortcut: AIUsageLog token columns are not null, so a missing Converse
usage field is stored as 0 (no migration in T1); move to null if the owner
wants a nullable column.
"""

import contextlib
import contextvars
import logging
from decimal import Decimal

logger = logging.getLogger(__name__)

# P19-A3-T6: set by a program generation job so each call it makes is logged
# against the program (and cohort). Outside the block both stay None.
_scope = contextvars.ContextVar("ai_usage_program_scope", default=(None, None, None))


@contextlib.contextmanager
def program_scope(program_id, cohort_id=None, role=None):
    """role (P22-A3-T3): learner, instructor or staff. It is added to the feature name, e.g. learning_coach:staff."""
    token = _scope.set((program_id, cohort_id, role))
    try:
        yield
    finally:
        _scope.reset(token)


_tag = contextvars.ContextVar("ai_usage_feature_tag", default="")


@contextlib.contextmanager
def feature_tag(tag):
    """AI cost control: add ":tag" to the feature name of every call inside the block (e.g. evaluation:translation).

    Lets two callers that share one TaskType be told apart in the usage log and in feature groups.
    """
    token = _tag.set(tag)
    try:
        yield
    finally:
        _tag.reset(token)


def full_feature(feature):
    """The feature text as it is stored: task, then the tag, then the program role (learning_coach:staff)."""
    out = str(feature or "unknown")
    for part in (_tag.get(), _scope.get()[2]):
        if part:
            out = f"{out}:{part}"
    return out[:50]


def _cost_usd(model_id, tokens_in, tokens_out):
    """USD from the price tables in ai_service. None when the model has no price."""
    from services.ai_budget import _prices

    price = _prices().get(model_id)
    if price is None:
        return None
    return round(Decimal(str((tokens_in or 0) / 1000 * price[0] + (tokens_out or 0) / 1000 * price[1])), 6)

ERROR_MAX = 200


def _count(usage, key):
    value = usage.get(key) if isinstance(usage, dict) else None
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


def record_call(feature, model_id, response=None, latency_ms=0, success=True, error=None):
    """Write one usage row. Returns the row, or None if the write failed."""
    try:
        from api.core.models import AIUsageLog
        from services.ai_budget import _user_id
        from services.pii_masking import mask_pii

        usage = response.get("usage") if isinstance(response, dict) else None
        tokens_in = _count(usage, "inputTokens")
        tokens_out = _count(usage, "outputTokens")
        total = _count(usage, "totalTokens")
        if total is None and (tokens_in is not None or tokens_out is not None):
            total = (tokens_in or 0) + (tokens_out or 0)

        user_id = _user_id.get()
        if isinstance(user_id, int) and user_id:
            from django.contrib.auth import get_user_model

            # An unknown id must not break the foreign key; log it as no user.
            if not get_user_model().objects.filter(pk=user_id).exists():
                user_id = None
        message = mask_pii(str(error))[:ERROR_MAX] if error is not None else ""

        from django.db import transaction

        # Savepoint: a DB error rolls back only this insert, so the caller's
        # outer transaction stays usable.
        program_id, cohort_id, _role = _scope.get()
        feature = full_feature(feature)
        with transaction.atomic():
            return AIUsageLog.objects.create(
                program_id=program_id,
                cohort_id=cohort_id,
                # AI cost control: always written (None only when the model has no listed price).
                cost_usd=_cost_usd(str(model_id or "")[:100], tokens_in, tokens_out),
                feature=feature,
                model_id=str(model_id or "")[:100],
                input_tokens=tokens_in or 0,
                output_tokens=tokens_out or 0,
                total_tokens=total or 0,
                latency_ms=max(int(latency_ms or 0), 0),
                user_id=user_id if isinstance(user_id, int) else None,
                success=bool(success),
                error_message=message,
            )
    except Exception as exc:  # never break the model call
        logger.warning("AI usage log write failed: %s", type(exc).__name__)
        return None
