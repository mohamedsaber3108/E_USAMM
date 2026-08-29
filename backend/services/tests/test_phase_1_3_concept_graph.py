"""
Phase 1.3 blocking test: Concept Graph.

Verifies:
1. Concept/ConceptRelationship/CourseConceptMap models work via the ORM.
2. concept_graph_service builds a real RDFLib graph and traverses it
   correctly (prerequisite chain, related concepts).
3. CourseDetailSerializer's related_concepts field genuinely reads from
   the graph for a real Course, without breaking when no concepts exist.
"""

import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.base")

import django
django.setup()

from django.test import TestCase
from django.contrib.contenttypes.models import ContentType


class ConceptGraphModelTest(TestCase):
    """Concept/ConceptRelationship/CourseConceptMap basic ORM behavior."""

    def setUp(self):
        from api.knowledge.models import Concept

        self.c1 = Concept.objects.create(name_en="Variables", name_ar="المتغيرات")
        self.c2 = Concept.objects.create(name_en="Loops", name_ar="الحلقات")
        self.c3 = Concept.objects.create(name_en="Functions", name_ar="الدوال")

    def test_concept_str(self):
        self.assertIn("Variables", str(self.c1))
        self.assertIn("المتغيرات", str(self.c1))

    def test_concept_relationship_prerequisite(self):
        from api.knowledge.models import ConceptRelationship

        rel = ConceptRelationship.objects.create(
            source_concept=self.c2,  # Loops requires Variables
            target_concept=self.c1,
            relationship_type="prerequisite",
        )
        self.assertEqual(rel.relationship_type, "prerequisite")
        self.assertIn("prerequisite", str(rel))

    def test_unique_together_prevents_duplicate_edge(self):
        from django.db import IntegrityError
        from api.knowledge.models import ConceptRelationship

        ConceptRelationship.objects.create(
            source_concept=self.c2, target_concept=self.c1,
            relationship_type="prerequisite",
        )
        with self.assertRaises(IntegrityError):
            ConceptRelationship.objects.create(
                source_concept=self.c2, target_concept=self.c1,
                relationship_type="prerequisite",
            )

    def test_course_concept_map_generic_fk(self):
        from api.knowledge.models import CourseConceptMap
        from api.courses.models import Course, CourseCategory
        from api.users.models import User

        instructor = User.objects.create(
            email="__concept_test_instructor@test.local",
            first_name="Test", last_name="Instructor", is_staff=True,
        )
        category = CourseCategory.objects.create(name="__concept_test_cat__", slug="__concept_test_cat__")
        course = Course.objects.create(
            title="Python Basics", slug="__concept_test_course__",
            description="Test course", category=category, instructor=instructor,
            difficulty="beginner", duration_hours=3,
        )
        mapping = CourseConceptMap.objects.create(
            concept=self.c1,
            content_type=ContentType.objects.get_for_model(course),
            object_id=course.pk,
            coverage_depth="introduces",
        )
        self.assertEqual(mapping.coverage_depth, "introduces")
        self.assertIn(self.c1.name_en, str(mapping))


class ConceptGraphServiceTest(TestCase):
    """RDFLib-backed traversal: prerequisite chains and related concepts."""

    def setUp(self):
        from api.knowledge.models import Concept, ConceptRelationship

        # Chain: Functions requires Loops requires Variables
        self.variables = Concept.objects.create(name_en="Variables", name_ar="المتغيرات")
        self.loops = Concept.objects.create(name_en="Loops", name_ar="الحلقات")
        self.functions = Concept.objects.create(name_en="Functions", name_ar="الدوال")
        self.classes = Concept.objects.create(name_en="Classes", name_ar="الفئات")

        ConceptRelationship.objects.create(
            source_concept=self.loops, target_concept=self.variables,
            relationship_type="prerequisite",
        )
        ConceptRelationship.objects.create(
            source_concept=self.functions, target_concept=self.loops,
            relationship_type="prerequisite",
        )
        ConceptRelationship.objects.create(
            source_concept=self.functions, target_concept=self.classes,
            relationship_type="related",
        )

    def test_build_concept_graph_has_real_triples(self):
        from services.concept_graph_service import build_concept_graph

        g = build_concept_graph()
        self.assertGreater(len(g), 0, "Graph should contain real triples, not be empty")

    def test_prerequisite_chain_walks_correctly(self):
        from services.concept_graph_service import get_prerequisite_chain

        chain = get_prerequisite_chain(self.functions)
        chain_names = [c.name_en for c in chain]
        self.assertIn("Loops", chain_names)
        self.assertIn("Variables", chain_names)
        # Loops (direct prereq) should come before Variables (transitive prereq)
        self.assertLess(chain_names.index("Loops"), chain_names.index("Variables"))

    def test_related_concepts_finds_direct_neighbor(self):
        from services.concept_graph_service import get_related_concepts

        related = get_related_concepts(self.functions)
        related_names = [c.name_en for c in related]
        self.assertIn("Classes", related_names)
        # Prerequisite-only neighbor (Loops) should NOT appear as "related"
        self.assertNotIn("Loops", related_names)

    def test_concept_with_no_relationships_returns_empty(self):
        from services.concept_graph_service import get_prerequisite_chain, get_related_concepts

        self.assertEqual(get_prerequisite_chain(self.variables), [])
        self.assertEqual(get_related_concepts(self.variables), [])


class CourseSerializerConceptIntegrationTest(TestCase):
    """
    Phase 1.3 acceptance criterion: at least one existing feature reads
    from the concept graph without breaking its current behavior.
    """

    def setUp(self):
        from api.courses.models import Course, CourseCategory
        from api.users.models import User
        from api.knowledge.models import Concept, ConceptRelationship, CourseConceptMap

        self.instructor = User.objects.create(
            email="__concept_serializer_test@test.local",
            first_name="Test", last_name="Instructor", is_staff=True,
        )
        self.category = CourseCategory.objects.create(
            name="__concept_serializer_cat__", slug="__concept_serializer_cat__"
        )
        self.course = Course.objects.create(
            title="Intro to Python", slug="__concept_serializer_course__",
            description="A real test course.", category=self.category,
            instructor=self.instructor, difficulty="beginner", duration_hours=4,
        )
        self.course_no_concepts = Course.objects.create(
            title="Course With No Concepts", slug="__concept_serializer_course_empty__",
            description="A course with zero concept mappings.", category=self.category,
            instructor=self.instructor, difficulty="beginner", duration_hours=2,
        )

        self.variables = Concept.objects.create(name_en="Variables", name_ar="المتغيرات")
        self.data_types = Concept.objects.create(name_en="Data Types", name_ar="أنواع البيانات")
        ConceptRelationship.objects.create(
            source_concept=self.variables, target_concept=self.data_types,
            relationship_type="related",
        )
        CourseConceptMap.objects.create(
            concept=self.variables,
            content_type=ContentType.objects.get_for_model(self.course),
            object_id=self.course.pk,
        )

    def test_serializer_returns_covered_and_related_concepts(self):
        from api.courses.serializers import CourseDetailSerializer

        data = CourseDetailSerializer(self.course, context={}).data
        self.assertIn("related_concepts", data)
        covered_names = [c["name_en"] for c in data["related_concepts"]["covered"]]
        related_names = [c["name_en"] for c in data["related_concepts"]["related"]]
        self.assertIn("Variables", covered_names)
        self.assertIn("Data Types", related_names)

    def test_serializer_handles_course_with_no_concepts_gracefully(self):
        """
        Existing behavior preserved: a course with zero CourseConceptMap
        rows (i.e. every course that existed before this feature) must
        not error, and must return empty lists rather than None/crash.
        """
        from api.courses.serializers import CourseDetailSerializer

        data = CourseDetailSerializer(self.course_no_concepts, context={}).data
        self.assertIn("related_concepts", data)
        self.assertEqual(data["related_concepts"]["covered"], [])
        self.assertEqual(data["related_concepts"]["related"], [])
