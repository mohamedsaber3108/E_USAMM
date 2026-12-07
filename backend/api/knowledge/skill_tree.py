"""P03 skill tree: read-only graph of a domain's concepts with the learner's level per node.

Kill switch: settings.SKILL_TREE_ENABLED, else the SKILL_TREE_ENABLED env var. Off by default.
Off means the endpoint answers 404 (after auth, so anonymous callers still get 401).
Level (0 to 4) is the higher of two signals: ConceptMastery.p_mastery, and the mean of a
simulation competency whose name equals the concept name (case-insensitive).
"""
import os

from django.conf import settings
from django.http import Http404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Concept, ConceptRelationship

_TRUE = ("1", "true", "yes", "on")
MAX_LEVEL = 4
MAX_NODES = 300


def skill_tree_enabled() -> bool:
    value = getattr(settings, "SKILL_TREE_ENABLED", None)
    if value is None:
        value = os.getenv("SKILL_TREE_ENABLED", "")
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in _TRUE


def level_from(p: float) -> int:
    """Map a 0 to 1 score to a level 0 to 4."""
    try:
        p = float(p)
    except (TypeError, ValueError):
        return 0
    return max(0, min(MAX_LEVEL, int(p * (MAX_LEVEL + 1))))


def _competency_means(user) -> dict:
    from api.simulations.models import SimulationAssessment

    best = {}
    rows = SimulationAssessment.objects.filter(session__user=user).values_list("competencies", flat=True)
    for comp in rows:
        if not isinstance(comp, dict):
            continue
        for name, val in comp.items():
            mean = val.get("mean") if isinstance(val, dict) else None
            if isinstance(mean, (int, float)):
                key = str(name).strip().lower()
                best[key] = max(best.get(key, 0.0), float(mean))
    return best


class SkillTreeView(APIView):
    permission_classes = [IsAuthenticated]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not skill_tree_enabled():
            raise Http404

    def get(self, request):
        from api.learning.models import ConceptMastery

        slug = request.query_params.get("domain", "").strip()
        concepts = Concept.objects.select_related("domain")
        if slug:
            concepts = concepts.filter(domain__slug=slug)
        concepts = list(concepts.order_by("name_en")[:MAX_NODES])
        ids = {c.id for c in concepts}

        mastery = dict(
            ConceptMastery.objects.filter(user=request.user, concept_id__in=ids).values_list(
                "concept_id", "p_mastery"
            )
        )
        comps = _competency_means(request.user)
        nodes = []
        for c in concepts:
            p = max(mastery.get(c.id, 0.0), comps.get(c.name_en.strip().lower(), 0.0))
            nodes.append(
                {
                    "id": c.id,
                    "name_en": c.name_en,
                    "name_ar": c.name_ar,
                    "domain": c.domain.slug if c.domain_id else None,
                    "level": level_from(p),
                }
            )
        edges = [
            {"source": s, "target": t, "type": rt}
            for s, t, rt in ConceptRelationship.objects.filter(
                source_concept_id__in=ids, target_concept_id__in=ids
            ).values_list("source_concept_id", "target_concept_id", "relationship_type")
        ]
        return Response({"max_level": MAX_LEVEL, "nodes": nodes, "edges": edges})
