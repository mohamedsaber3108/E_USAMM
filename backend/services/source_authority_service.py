"""
Source Authority Scoring Service — GRADE-style base + explicit modifiers.

Produces an auditable, explainable score for any source–claim pairing:
  base score (from authority_tier)
  + corroboration bonus (multiple independent sources agree)
  − conflict-of-interest penalty (vendor self-published about own product)
  + practitioner-validation bonus (professionally endorsed)
  − recency penalty (domain-specific decay rate × age in years)

Every modifier is a SourceScoreModifier row — the final score is a
traceable sum, not an opaque number. This directly answers "why did
this claim pass/fail" (directive §15).
"""

from __future__ import annotations

import logging
from datetime import date
from typing import Optional

from django.contrib.contenttypes.models import ContentType

logger = logging.getLogger(__name__)

BASE_SCORES = {
    "official": 90,
    "professional": 70,
    "secondary": 50,
    "community": 30,
}

DECAY_RATES = {
    "slow": 0.02,
    "moderate": 0.05,
    "fast": 0.12,
}

EVIDENCE_PROFILE_DEFAULTS = {
    "literature": 0.40,
    "organizational_data": 0.20,
    "practitioner_judgment": 0.20,
    "stakeholder_values": 0.20,
}


def compute_authority_score(
    source,
    *,
    content_object=None,
    corroborating_source_count: int = 0,
    is_conflict_of_interest: bool = False,
    is_practitioner_validated: bool = False,
    domain_standard=None,
) -> dict:
    """
    Compute a GRADE-style authority score for a source, optionally in the
    context of a specific content object (course/card).

    Returns:
        {
            "base_score": int,
            "modifiers": [{"type": str, "value": int, "rationale": str}, ...],
            "final_score": int,           # clamped 0–100
            "explanation": str,           # human-readable breakdown
            "meets_minimum_tier": bool,   # True if no required_minimum_tier or met
        }
    """
    tier = source.authority_tier or "community"
    base = BASE_SCORES.get(tier, 30)

    modifiers = []

    # --- Recency penalty ---
    decay_domain = source.recency_decay_domain or "moderate"
    rate = DECAY_RATES.get(decay_domain, 0.05)

    if domain_standard and domain_standard.recency_penalty_rate is not None:
        rate = domain_standard.recency_penalty_rate

    if source.publication_date:
        age_years = (date.today() - source.publication_date).days / 365.25
        if age_years > 1:
            penalty = -int(min(rate * age_years * 100, 40))
            if penalty:
                modifiers.append({
                    "type": "recency_penalty",
                    "value": penalty,
                    "rationale": f"Source is {age_years:.1f} years old; decay rate {rate}/yr for {decay_domain} domain",
                })

    # --- Corroboration bonus ---
    if corroborating_source_count >= 3:
        modifiers.append({
            "type": "corroboration_bonus",
            "value": 15,
            "rationale": f"{corroborating_source_count} independent sources corroborate this claim",
        })
    elif corroborating_source_count >= 1:
        modifiers.append({
            "type": "corroboration_bonus",
            "value": 8,
            "rationale": f"{corroborating_source_count} corroborating source(s)",
        })

    # --- Conflict-of-interest penalty ---
    if is_conflict_of_interest:
        modifiers.append({
            "type": "conflict_of_interest_penalty",
            "value": -20,
            "rationale": "Vendor self-published content about their own product/service",
        })

    # --- Practitioner validation bonus ---
    if is_practitioner_validated:
        modifiers.append({
            "type": "practitioner_validation_bonus",
            "value": 10,
            "rationale": "Endorsed by domain practitioners or professionally reviewed",
        })

    # --- Compute final ---
    modifier_total = sum(m["value"] for m in modifiers)
    final = max(0, min(100, base + modifier_total))

    # --- Check minimum tier ---
    tier_order = ["community", "secondary", "professional", "official"]
    meets_minimum = True
    if domain_standard and domain_standard.required_minimum_tier:
        min_idx = tier_order.index(domain_standard.required_minimum_tier)
        cur_idx = tier_order.index(tier)
        meets_minimum = cur_idx >= min_idx

    # --- Build explanation ---
    parts = [f"Base: {base} ({tier})"]
    for m in modifiers:
        sign = "+" if m["value"] >= 0 else ""
        parts.append(f"{sign}{m['value']} {m['type']}: {m['rationale']}")
    parts.append(f"Final: {final}/100")
    if not meets_minimum:
        parts.append(
            f"BLOCKED: domain requires minimum tier '{domain_standard.required_minimum_tier}', "
            f"source is '{tier}'"
        )

    return {
        "base_score": base,
        "modifiers": modifiers,
        "final_score": final,
        "explanation": " | ".join(parts),
        "meets_minimum_tier": meets_minimum,
    }


def persist_modifiers(source, content_object, modifiers: list[dict]) -> list:
    """Save computed modifiers as SourceScoreModifier rows for audit trail."""
    from api.knowledge.models import SourceScoreModifier

    ct = ContentType.objects.get_for_model(content_object)
    created = []
    for m in modifiers:
        obj = SourceScoreModifier.objects.create(
            source=source,
            content_type=ct,
            object_id=content_object.pk,
            modifier_type=m["type"],
            value=m["value"],
            rationale=m["rationale"],
        )
        created.append(obj)
    return created


def compute_evidence_weighted_score(
    source_scores: list[dict],
    domain_standard=None,
) -> dict:
    """
    Aggregate multiple source scores using the CEBMa four-evidence-sources
    weighting from the domain's evidence profile.

    Each entry in source_scores should have:
        {"final_score": int, "evidence_type": str}
    where evidence_type is one of: literature, organizational_data,
    practitioner_judgment, stakeholder_values.

    Returns weighted aggregate score and per-type breakdown.
    """
    profile = EVIDENCE_PROFILE_DEFAULTS.copy()
    if domain_standard and domain_standard.domain_evidence_profile:
        profile.update(domain_standard.domain_evidence_profile)

    by_type = {}
    for entry in source_scores:
        et = entry.get("evidence_type", "literature")
        by_type.setdefault(et, []).append(entry["final_score"])

    weighted_sum = 0.0
    total_weight = 0.0
    breakdown = {}

    for evidence_type, weight in profile.items():
        scores = by_type.get(evidence_type, [])
        if scores:
            avg = sum(scores) / len(scores)
            weighted_sum += avg * weight
            total_weight += weight
            breakdown[evidence_type] = {
                "avg_score": round(avg, 1),
                "count": len(scores),
                "weight": weight,
            }
        else:
            breakdown[evidence_type] = {
                "avg_score": None,
                "count": 0,
                "weight": weight,
            }

    aggregate = round(weighted_sum / total_weight, 1) if total_weight > 0 else 0

    return {
        "aggregate_score": aggregate,
        "breakdown": breakdown,
        "profile_used": profile,
    }
