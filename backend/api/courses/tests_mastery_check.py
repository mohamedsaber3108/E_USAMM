"""P02: Module Mastery Check. Flag ON and OFF, grading, remediation, retry, no answer leaks."""

import json

from django.test import override_settings
from rest_framework.test import APIClient

from api.courses.models import Card, ModuleMasteryCheck
from api.courses.tests_journey_service import JourneyServiceBase, User
from api.knowledge.models import Concept
from api.learning.models import ConceptMastery


class MasteryCheckBase(JourneyServiceBase):
    policy = "free"
    per_concept = 12

    def setUp(self):
        super().setUp()
        self.client = APIClient()
        self.client.force_authenticate(self.learner)
        self.ca = Concept.objects.create(name_en="A")
        self.cb = Concept.objects.create(name_en="B")
        self.cards = []
        for i in range(self.per_concept):
            for concept, tag in ((self.ca, "a"), (self.cb, "b")):
                self.cards.append(self.quiz(f"{tag}q{i}", concept, scenario=(i == 0)))
        self.explain = self.knowledge("ka", self.ca, "explain", "")
        self.worked = self.knowledge("kw", self.ca, "worked_example", "worked_example")

    def quiz(self, cid, concept, scenario=False):
        details = {"options": ["wrong", "right"], "correctAnswer": 1, "explanation": "SECRET-EXPL"}
        if scenario:
            details["scenario"] = True
        return Card.objects.create(
            course=self.course, card_id=cid, lesson=self.l1, order=50, title=cid, content="q",
            card_type="quiz", details=details, concept=concept,
        )

    def knowledge(self, cid, concept, phase, variant):
        return Card.objects.create(
            course=self.course, card_id=cid, lesson=self.l1, order=60, title=cid, content="k",
            card_type="knowledge", details={"explanation": "x"}, concept=concept, phase=phase, variant=variant,
        )

    def url(self, tail=""):
        return f"/api/v1/courses/{self.course.slug}/journey/modules/{self.module.id}/mastery-check/{tail}"

    def start(self):
        return self.client.post(self.url("start/"), {}, format="json")

    def submit(self, check_id, answers):
        return self.client.post(self.url(f"{check_id}/submit/"), {"answers": answers}, format="json")

    def answers_for(self, items, wrong_concept=None, all_wrong=False):
        out = {}
        for item in items:
            card = Card.objects.get(id=item["id"])
            bad = all_wrong or (wrong_concept is not None and card.concept_id == wrong_concept.id)
            out[str(card.id)] = 0 if bad else 1
        return out


@override_settings(JOURNEY_V2_ENABLED=True, MASTERY_CHECK_ENABLED=True)
class MasteryCheckOnTests(MasteryCheckBase):
    def test_start_gives_interleaved_items_with_a_scenario_and_no_answers(self):
        r = self.start()
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(len(data["items"]), 10)
        self.assertTrue(any(i["is_scenario"] for i in data["items"]))
        concepts = {Card.objects.get(id=i["id"]).concept_id for i in data["items"]}
        self.assertEqual(concepts, {self.ca.id, self.cb.id})
        text = json.dumps(data)
        for leak in ("correctAnswer", "SECRET-EXPL", "explanation", '"scenario"'):
            self.assertNotIn(leak, text)
        self.assertEqual(r["Cache-Control"], "no-store")

    def test_start_twice_returns_the_open_check(self):
        first = self.start().json()
        second = self.start().json()
        self.assertEqual(first["check_id"], second["check_id"])
        self.assertEqual(ModuleMasteryCheck.objects.count(), 1)

    def test_all_right_passes_and_updates_concept_mastery(self):
        data = self.start().json()
        r = self.submit(data["check_id"], self.answers_for(data["items"]))
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertTrue(body["passed"])
        self.assertEqual(body["score"], 1.0)
        self.assertIsNone(body["remediation"])
        self.assertEqual(ConceptMastery.objects.filter(user=self.learner).count(), 2)

    def test_threshold_comes_from_module_then_course(self):
        self.module.mastery_threshold = 0.5
        self.module.save()
        data = self.start().json()
        self.assertEqual(data["threshold"], 0.5)

    def test_fail_plans_remediation_from_the_weakest_concept(self):
        data = self.start().json()
        r = self.submit(data["check_id"], self.answers_for(data["items"], wrong_concept=self.ca))
        body = r.json()
        self.assertFalse(body["passed"])
        rem = body["remediation"]
        self.assertEqual(rem["weakest"], {"type": "concept", "id": self.ca.id})
        self.assertEqual(rem["explanation"]["id"], self.explain.id)
        self.assertEqual(rem["worked_example"]["id"], self.worked.id)
        self.assertEqual(len(rem["variants"]), 3)
        shown = {i["id"] for i in data["items"]}
        for v in rem["variants"]:
            self.assertNotIn(v["id"], shown)
            self.assertEqual(Card.objects.get(id=v["id"]).concept_id, self.ca.id)
        self.assertEqual(ModuleMasteryCheck.objects.get().weakest_concept_id, self.ca.id)
        self.assertNotIn("correctAnswer", json.dumps(body))

    def test_retry_uses_different_items(self):
        first = self.start().json()
        self.submit(first["check_id"], self.answers_for(first["items"], all_wrong=True))
        second = self.start().json()
        self.assertNotEqual(first["check_id"], second["check_id"])
        self.assertEqual(second["attempt_no"], 2)
        self.assertFalse({i["id"] for i in first["items"]} & {i["id"] for i in second["items"]})
        self.assertTrue(any(i["is_scenario"] for i in second["items"]))

    def test_submit_twice_is_409(self):
        data = self.start().json()
        answers = self.answers_for(data["items"])
        self.assertEqual(self.submit(data["check_id"], answers).status_code, 200)
        self.assertEqual(self.submit(data["check_id"], answers).status_code, 409)

    def test_bad_answers_are_400_and_the_check_stays_open(self):
        data = self.start().json()
        bad_shape = {str(data["items"][0]["id"]): "not a number"}
        self.assertEqual(self.submit(data["check_id"], bad_shape).status_code, 400)
        outside = {str(self.explain.id): 1}
        self.assertEqual(self.submit(data["check_id"], outside).status_code, 400)
        self.assertEqual(
            self.client.post(self.url(f"{data['check_id']}/submit/"), {"answers": [1]}, format="json").status_code, 400
        )
        self.assertEqual(ModuleMasteryCheck.objects.get().status, "open")

    def test_missing_answers_score_zero(self):
        data = self.start().json()
        r = self.submit(data["check_id"], {})
        self.assertEqual(r.json()["score"], 0.0)
        self.assertFalse(r.json()["passed"])

    def test_status_endpoint(self):
        self.assertEqual(self.client.get(self.url()).json()["attempts"], 0)
        data = self.start().json()
        self.assertEqual(self.client.get(self.url()).json()["open_check_id"], data["check_id"])
        self.submit(data["check_id"], self.answers_for(data["items"]))
        status = self.client.get(self.url()).json()
        self.assertTrue(status["passed"])
        self.assertIsNone(status["open_check_id"])
        self.assertNotIn("items", json.dumps(status))

    def test_access_rules(self):
        self.assertEqual(APIClient().post(self.url("start/"), {}, format="json").status_code, 401)
        other = User.objects.create_user(email="o@t.com", password="Str0ng-Test-Pass!42")
        client = APIClient()
        client.force_authenticate(other)
        self.assertEqual(client.post(self.url("start/"), {}, format="json").status_code, 403)
        missing = f"/api/v1/courses/{self.course.slug}/journey/modules/999999/mastery-check/start/"
        self.assertEqual(self.client.post(missing, {}, format="json").status_code, 404)

    def test_another_learners_check_is_404(self):
        data = self.start().json()
        other = User.objects.create_user(email="o@t.com", password="Str0ng-Test-Pass!42")
        from api.courses.models import CourseEnrollment

        CourseEnrollment.objects.create(user=other, course=self.course)
        client = APIClient()
        client.force_authenticate(other)
        r = client.post(self.url(f"{data['check_id']}/submit/"), {"answers": {}}, format="json")
        self.assertEqual(r.status_code, 404)


@override_settings(JOURNEY_V2_ENABLED=True, MASTERY_CHECK_ENABLED=True)
class MasteryCheckPoolTests(MasteryCheckBase):
    per_concept = 3  # 6 cards: below the 8 minimum

    def test_small_pool_is_409(self):
        r = self.start()
        self.assertEqual((r.status_code, r.json()["code"]), (409, "not_enough_items"))
        self.assertEqual(ModuleMasteryCheck.objects.count(), 0)

    def test_pool_without_a_scenario_item_is_409(self):
        for i in range(6):
            self.quiz(f"x{i}", self.ca)
        for card in Card.objects.filter(course=self.course, card_type="quiz"):
            card.details = {k: v for k, v in card.details.items() if k != "scenario"}
            card.save()
        r = self.start()
        self.assertEqual((r.status_code, r.json()["code"]), (409, "no_scenario_item"))


class MasteryCheckOffTests(MasteryCheckBase):
    def test_flag_off_is_404_on_every_route(self):
        with override_settings(JOURNEY_V2_ENABLED=True, MASTERY_CHECK_ENABLED=False):
            self.assertEqual(self.client.get(self.url()).status_code, 404)
            self.assertEqual(self.start().status_code, 404)
            self.assertEqual(self.submit(1, {}).status_code, 404)
        self.assertEqual(ModuleMasteryCheck.objects.count(), 0)

    def test_flag_off_still_401_for_anonymous_and_default_is_off(self):
        with override_settings(JOURNEY_V2_ENABLED=True, MASTERY_CHECK_ENABLED=False):
            self.assertEqual(APIClient().post(self.url("start/"), {}, format="json").status_code, 401)
        from django.conf import settings

        self.assertFalse(settings.MASTERY_CHECK_ENABLED)

    def test_outline_reports_the_flag_for_the_player_link(self):
        url = f"/api/v1/courses/{self.course.slug}/journey/outline/"
        with override_settings(JOURNEY_V2_ENABLED=True, MASTERY_CHECK_ENABLED=False):
            self.assertIs(self.client.get(url).json()["mastery_check_enabled"], False)
        with override_settings(JOURNEY_V2_ENABLED=True, MASTERY_CHECK_ENABLED=True):
            self.assertIs(self.client.get(url).json()["mastery_check_enabled"], True)

    def test_journey_flag_off_is_404_even_with_check_on(self):
        with override_settings(JOURNEY_V2_ENABLED=False, MASTERY_CHECK_ENABLED=True):
            self.assertEqual(self.start().status_code, 404)
