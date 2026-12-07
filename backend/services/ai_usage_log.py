"""P08 T1 (ADR-P08-007): one AIUsageLog row per model call.

Stores feature, model, token counts, latency, user and success. It never
stores the prompt or the answer text. A failed write is logged and ignored so
it can never break the model call.

shortcut: AIUsageLog token columns are not null, so a missing Converse
usage field is stored as 0 (no migration in T1); move to null if the owner
wants a nullable column.
"""

import logging

logger = logging.getLogger(__name__)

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
        with transaction.atomic():
            return AIUsageLog.objects.create(
                feature=str(feature or "unknown")[:50],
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
