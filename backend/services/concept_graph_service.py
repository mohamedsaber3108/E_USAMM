"""
Concept Graph Service (Phase 1.3) — RDFLib-backed graph read/traversal layer
over the Concept/ConceptRelationship/CourseConceptMap models.

The Django models are the source of truth (queryable, admin-editable,
transactional). This module builds an in-memory RDFLib graph FROM those
rows on demand for traversal operations (prerequisite chains, related-concept
discovery) that are naturally graph-shaped rather than relational-shaped.

Nothing here requires a separate graph database service — RDFLib is pure
Python (see docs/CONTENT_KNOWLEDGE_RESEARCH_ROUND2.md §11 for the tooling
decision). For the query volumes this platform operates at, rebuilding the
graph from the DB on each call is simpler and more consistent than
maintaining a second, separately-synced store.
"""

from __future__ import annotations

from typing import Optional

from rdflib import Graph, Namespace, URIRef, Literal
from rdflib.namespace import RDFS, SKOS

EUSAM = Namespace("https://edu.usamif.com/concepts/")
EUSAM_REL = Namespace("https://edu.usamif.com/concept-relations/")


def build_concept_graph(domain=None) -> Graph:
    """
    Build an RDFLib graph from the current Concept/ConceptRelationship rows.

    Args:
        domain: optional Domain instance/id to scope the graph to one domain.
    """
    from api.knowledge.models import Concept, ConceptRelationship

    g = Graph()
    g.bind("eusam", EUSAM)
    g.bind("eusam_rel", EUSAM_REL)
    g.bind("skos", SKOS)

    concepts_qs = Concept.objects.all()
    if domain is not None:
        concepts_qs = concepts_qs.filter(domain=domain)

    concept_ids = set()
    for concept in concepts_qs:
        uri = URIRef(concept.to_rdf_uri())
        concept_ids.add(concept.pk)
        g.add((uri, RDFS.label, Literal(concept.name_en, lang="en")))
        if concept.name_ar:
            g.add((uri, SKOS.altLabel, Literal(concept.name_ar, lang="ar")))
        if concept.description:
            g.add((uri, RDFS.comment, Literal(concept.description)))

    relationships = ConceptRelationship.objects.filter(
        source_concept_id__in=concept_ids
    ).select_related("source_concept", "target_concept")

    for rel in relationships:
        s = URIRef(rel.source_concept.to_rdf_uri())
        o = URIRef(rel.target_concept.to_rdf_uri())
        p = EUSAM_REL[rel.relationship_type]
        g.add((s, p, o))

    return g


def get_prerequisite_chain(concept, *, max_depth: int = 10) -> list:
    """
    Walk the prerequisite chain backwards from a concept using the RDFLib
    graph (i.e. "what must be learned before this concept").

    Returns an ordered list of Concept instances, nearest prerequisite first.
    Cycle-safe (visited set) even though ConceptRelationship's
    unique_together doesn't itself prevent a distant cycle.
    """
    from api.knowledge.models import Concept

    g = build_concept_graph(domain=getattr(concept, "domain_id", None))
    prereq_predicate = EUSAM_REL["prerequisite"]

    chain_uris: list[str] = []
    visited: set[str] = set()
    frontier = [URIRef(concept.to_rdf_uri())]

    depth = 0
    while frontier and depth < max_depth:
        next_frontier = []
        for node in frontier:
            for prereq in g.objects(node, prereq_predicate):
                key = str(prereq)
                if key not in visited:
                    visited.add(key)
                    chain_uris.append(key)
                    next_frontier.append(prereq)
        frontier = next_frontier
        depth += 1

    if not chain_uris:
        return []

    ids = [int(uri.rsplit("/", 1)[-1]) for uri in chain_uris]
    concepts_by_id = {c.pk: c for c in Concept.objects.filter(pk__in=ids)}
    return [concepts_by_id[i] for i in ids if i in concepts_by_id]


def get_related_concepts(concept) -> list:
    """Direct 'related' (non-prerequisite) neighbors of a concept."""
    from api.knowledge.models import Concept

    g = build_concept_graph(domain=getattr(concept, "domain_id", None))
    related_predicate = EUSAM_REL["related"]
    node = URIRef(concept.to_rdf_uri())

    ids = set()
    for obj in g.objects(node, related_predicate):
        ids.add(int(str(obj).rsplit("/", 1)[-1]))
    for subj in g.subjects(related_predicate, node):
        ids.add(int(str(subj).rsplit("/", 1)[-1]))

    return list(Concept.objects.filter(pk__in=ids))


def get_concepts_for_content(content_object) -> list:
    """
    Which Concepts a given Course/Card covers, via CourseConceptMap.
    Pure ORM lookup — no graph traversal needed for this direction.
    """
    from django.contrib.contenttypes.models import ContentType
    from api.knowledge.models import CourseConceptMap

    ct = ContentType.objects.get_for_model(content_object)
    maps = CourseConceptMap.objects.filter(
        content_type=ct, object_id=content_object.pk
    ).select_related("concept")
    return [m.concept for m in maps]
