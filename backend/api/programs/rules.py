"""Completion rules of a program (ADR-P10-003).

Slice 1 keys only. Attendance, assignment and final-assessment keys are
rejected on purpose: there is no data behind them yet, and a silent no-op
could let a learner finish early. No cap on the number of items.
"""
from django.core.exceptions import ValidationError

ALLOWED_KEYS = ("min_required_items", "ordered", "requires_sim_verified")


def validate_completion_rules(rules):
    """Raise ValidationError when rules is not a valid slice 1 dict."""
    if rules is None:
        return {}
    if not isinstance(rules, dict):
        raise ValidationError("completion_rules must be an object.")
    unknown = sorted(set(rules) - set(ALLOWED_KEYS))
    if unknown:
        raise ValidationError(f"Unknown completion_rules keys: {', '.join(map(str, unknown))}.")
    n = rules.get("min_required_items")
    if "min_required_items" in rules and n is not None:
        if isinstance(n, bool) or not isinstance(n, int) or n < 1:
            raise ValidationError("min_required_items must be a whole number of 1 or more.")
    for key in ("ordered", "requires_sim_verified"):
        if key in rules and not isinstance(rules[key], bool):
            raise ValidationError(f"{key} must be true or false.")
    return rules


def required_target(rules, required_total):
    """How many required items must be done. Default: all of them."""
    n = (rules or {}).get("min_required_items")
    if n is None:
        return required_total
    return min(n, required_total)
