from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.courses.models import Domain
from api.learning.models import ConceptMastery
from api.simulations.models import SimulationAssessment, SimulationSession, SimulationTemplate

from .models import Concept, ConceptRelationship
from .skill_tree import level_from

URL = "/api/v1/knowledge/skill-tree/"


class _Base(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(email="st@t.com", password="Str0ng-Test-Pass!42")
        self.other = User.objects.create_user(email="st2@t.com", password="Str0ng-Test-Pass!42")
        self.dom = Domain.objects.create(name="Data", slug="data", icon="x")
        self.a = Concept.objects.create(domain=self.dom, name_en="Variables", name_ar="متغيرات")
        self.b = Concept.objects.create(domain=self.dom, name_en="Loops")
        self.c = Concept.objects.create(name_en="Elsewhere")
        ConceptRelationship.objects.create(
            source_concept=self.a, target_concept=self.b, relationship_type="prerequisite"
        )
        self.client = APIClient()


@override_settings(SKILL_TREE_ENABLED=True)
class SkillTreeOnTests(_Base):
    def test_anonymous_gets_401(self):
        self.assertEqual(self.client.get(URL).status_code, 401)

    def test_nodes_edges_and_domain_filter(self):
        self.client.force_authenticate(self.user)
        r = self.client.get(URL, {"domain": "data"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual({n["name_en"] for n in r.data["nodes"]}, {"Variables", "Loops"})
        self.assertEqual(len(r.data["edges"]), 1)
        self.assertEqual(r.data["edges"][0]["type"], "prerequisite")
        self.assertTrue(all(n["level"] == 0 for n in r.data["nodes"]))

    def test_level_from_mastery_only_for_own_user(self):
        ConceptMastery.objects.create(user=self.user, concept=self.a, p_mastery=0.85)
        ConceptMastery.objects.create(user=self.other, concept=self.b, p_mastery=1.0)
        self.client.force_authenticate(self.user)
        nodes = {n["name_en"]: n["level"] for n in self.client.get(URL, {"domain": "data"}).data["nodes"]}
        self.assertEqual(nodes, {"Variables": 4, "Loops": 0})

    def test_level_from_simulation_competency(self):
        t = SimulationTemplate.objects.create(title="T", slug="t", description="d", difficulty="intermediate")
        s = SimulationSession.objects.create(user=self.user, template=t, status="completed", engine_version=2)
        SimulationAssessment.objects.create(session=s, competencies={"loops": {"mean": 0.45, "n": 3}})
        self.client.force_authenticate(self.user)
        nodes = {n["name_en"]: n["level"] for n in self.client.get(URL, {"domain": "data"}).data["nodes"]}
        self.assertEqual(nodes["Loops"], 2)

    def test_level_from_bounds(self):
        self.assertEqual(level_from(-1), 0)
        self.assertEqual(level_from(5), 4)
        self.assertEqual(level_from("x"), 0)


@override_settings(SKILL_TREE_ENABLED=False)
class SkillTreeOffTests(_Base):
    def test_off_is_404_for_learner(self):
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.get(URL).status_code, 404)

    def test_off_anonymous_still_401(self):
        self.assertEqual(self.client.get(URL).status_code, 401)
