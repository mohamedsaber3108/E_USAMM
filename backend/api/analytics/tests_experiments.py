"""P27-15: A/B experiments backend."""

from datetime import timedelta
from unittest.mock import patch

from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import IntegrityError, connection, transaction
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient

from api.access.models import Grant
from api.analytics.models import Experiment, ExperimentAssignment
from api.core.models import AdminAuditLog
from api.courses.models import Card, CardAttempt, CourseEnrollment
from api.courses.tests_journey_models import JourneyModelsBase
from services import experiments, hint_strategy, learner_data_registry

BASE = "/api/v1/analytics/admin/experiments/"
ON = override_settings(EXPERIMENTS_ENABLED=True)
SIGNIFICANT = {"enough_data": True, "significant": True, "arms": {}}


def _user(email, **kw):
    return get_user_model().objects.create_user(email=email, password="pw-12345-x", **kw)


def _exp(key="e1", kind="hint_strategy", variants=("default", "wording_b"), status="draft"):
    return Experiment.objects.create(key=key, kind=kind, variants=list(variants), status=status)


class StatsTests(TestCase):
    def test_known_numbers(self):
        r = experiments.two_proportion_z(50, 100, 70, 100)
        self.assertAlmostEqual(r["z"], 2.8868, places=3)
        self.assertAlmostEqual(r["p"], 0.0039, places=4)
        self.assertAlmostEqual(r["diff"], 0.2)

    def test_equal_arms_give_p_one(self):
        r = experiments.two_proportion_z(10, 40, 10, 40)
        self.assertEqual((r["z"], r["p"]), (0.0, 1.0))

    def test_all_same_outcome_does_not_divide_by_zero(self):
        self.assertEqual(experiments.two_proportion_z(20, 20, 20, 20)["p"], 1.0)

    def test_empty_arm_is_an_error(self):
        with self.assertRaises(ValueError):
            experiments.two_proportion_z(0, 0, 1, 2)


@ON
class AssignmentTests(TestCase):
    def test_stable_and_in_arms(self):
        exp = _exp(status="running")
        u = _user("a@example.com")
        first = experiments.variant_for(u, "hint_strategy")
        self.assertIn(first, exp.variants)
        for _ in range(3):
            self.assertEqual(experiments.variant_for(u, "hint_strategy"), first)
        self.assertEqual(ExperimentAssignment.objects.filter(user=u).count(), 1)
        self.assertEqual(experiments.pick_variant(exp, u), first)

    def test_arms_are_salted_per_experiment(self):
        users = [_user(f"s{i}@example.com") for i in range(40)]
        e1 = _exp("e1", "hint_strategy")
        e2 = _exp("e2", "card_variant")
        a1 = [experiments.pick_variant(e1, u) for u in users]
        a2 = [experiments.pick_variant(e2, u) for u in users]
        self.assertNotEqual(a1, a2)  # not the same split in both experiments
        self.assertEqual(a1, [experiments.pick_variant(e1, u) for u in users])  # still stable
        with override_settings(SECRET_KEY="another-secret-for-this-test"):
            self.assertNotEqual(a1, [experiments.pick_variant(e1, u) for u in users])

    def test_parallel_assignment_race_keeps_the_first_row(self):
        exp = _exp(status="running")
        u = _user("race@example.com")

        def rival(experiment, user):  # another request wins between our read and our insert
            ExperimentAssignment.objects.create(experiment=experiment, user=user, variant="wording_b")
            return "default"

        with patch.object(experiments, "pick_variant", side_effect=rival):
            got = experiments.variant_for(u, "hint_strategy")  # our insert hits the unique key
        self.assertEqual(got, "wording_b")
        self.assertEqual(ExperimentAssignment.objects.filter(experiment=exp, user=u).count(), 1)
        self.assertEqual(experiments.variant_for(u, "hint_strategy"), "wording_b")

    def test_both_arms_get_learners(self):
        exp = _exp(status="running")
        arms = {experiments.pick_variant(exp, _user(f"u{i}@example.com")) for i in range(40)}
        self.assertEqual(arms, {"default", "wording_b"})

    def test_default_when_nothing_runs_or_anonymous(self):
        u = _user("a@example.com")
        _exp(status="draft")
        self.assertEqual(experiments.variant_for(u, "hint_strategy"), "default")
        _exp("e2", "card_variant", status="running")
        self.assertEqual(experiments.variant_for(u, "hint_strategy"), "default")
        _exp("e3", status="running")
        from django.contrib.auth.models import AnonymousUser

        self.assertEqual(experiments.variant_for(AnonymousUser(), "hint_strategy"), "default")
        self.assertEqual(experiments.variant_for(None, "hint_strategy"), "default")

    @override_settings(EXPERIMENTS_ENABLED=False)
    def test_no_assignment_while_flag_off(self):
        _exp(status="running")
        u = _user("a@example.com")
        self.assertEqual(experiments.variant_for(u, "hint_strategy"), "default")
        self.assertEqual(ExperimentAssignment.objects.count(), 0)

    def test_one_running_per_kind_in_database(self):
        _exp("e1", status="running")
        with self.assertRaises(IntegrityError), transaction.atomic():
            _exp("e2", status="running")
        _exp("e3", "card_variant", status="running")  # another kind is fine

    def test_unique_user_experiment(self):
        exp = _exp(status="running")
        u = _user("a@example.com")
        ExperimentAssignment.objects.create(user=u, experiment=exp, variant="default")
        with self.assertRaises(IntegrityError), transaction.atomic():
            ExperimentAssignment.objects.create(user=u, experiment=exp, variant="wording_b")

    def test_provider_is_wired_into_the_hint_seam(self):
        apps.get_app_config("analytics").ready()  # other tests may have removed the provider
        exp = _exp(variants=("default", "wording_b"), status="running")
        u = _user("a@example.com")
        self.assertEqual(hint_strategy.variant_for(u, "hint_strategy"), experiments.pick_variant(exp, u))

    def test_assignment_is_in_the_learner_data_registry(self):
        self.assertIn(("analytics.ExperimentAssignment", "user"), learner_data_registry.LEARNER_DATA)
        exp = _exp(status="running")
        u = _user("a@example.com")
        experiments.variant_for(u, "hint_strategy")
        rows = learner_data_registry.collect_learner_rows(u)
        self.assertEqual(rows["analytics.ExperimentAssignment"].count(), 1)
        self.assertEqual(exp.assignments.count(), 1)


@ON
class ApiTests(TestCase):
    def setUp(self):
        self.admin = _user("adm@example.com", is_staff=True)
        Grant.objects.create(user=self.admin, code="experiments.manage")
        self.plain_staff = _user("st@example.com", is_staff=True)
        self.learner = _user("le@example.com")
        self.c = APIClient()

    def login(self, user):
        self.c.force_authenticate(get_user_model().objects.get(pk=user.pk))

    def test_403_without_the_code(self):
        exp = _exp()
        for user in (self.plain_staff, self.learner):
            self.login(user)
            self.assertEqual(self.c.get(BASE).status_code, 403)
            self.assertEqual(self.c.post(BASE, {"key": "x", "kind": "hint_strategy", "variants": ["a", "b"]},
                                         format="json").status_code, 403)
            for tail in ("", "start/", "stop/", "winner/"):
                method = self.c.get if tail == "" else self.c.post
                self.assertEqual(method(f"{BASE}{exp.pk}/{tail}").status_code, 403, tail)
        self.assertEqual(Experiment.objects.count(), 1)

    def test_anonymous_gets_401(self):
        self.assertEqual(self.c.get(BASE).status_code, 401)
        self.assertEqual(self.c.post(BASE, {}, format="json").status_code, 401)
        self.assertEqual(self.c.get(f"{BASE}1/").status_code, 401)

    def test_non_string_kind_and_list_body_are_400_not_500(self):
        self.login(self.admin)
        for body in (
            {"key": "k", "kind": ["hint_strategy"], "variants": ["a", "b"]},
            {"key": "k", "kind": {"a": 1}, "variants": ["a", "b"]},
            {"key": "k", "kind": 5, "variants": ["a", "b"]},
            {"key": ["k"], "kind": "hint_strategy", "variants": ["a", "b"]},
            {"key": "k", "kind": "hint_strategy", "variants": "ab"},
            {"key": "k", "kind": "hint_strategy", "variants": [["a"], ["b"]]},
            ["hint_strategy"],
            "text",
        ):
            r = self.c.post(BASE, body, format="json")
            self.assertEqual(r.status_code, 400, body)
            self.assertTrue(r.json()["detail"] and r.json()["detail_ar"], body)
        exp = _exp(status="stopped")
        r = self.c.post(f"{BASE}{exp.pk}/winner/", ["wording_b"], format="json")
        self.assertEqual(r.status_code, 400)
        r = self.c.post(f"{BASE}{exp.pk}/winner/", {"variant": ["wording_b"]}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(Experiment.objects.count(), 1)

    def test_admin_errors_have_english_and_arabic(self):
        self.login(self.admin)
        exp = _exp(status="draft")
        for r in (
            self.c.post(f"{BASE}{exp.pk}/stop/"),
            self.c.post(f"{BASE}{exp.pk}/winner/", {"variant": "default"}, format="json"),
            self.c.post(BASE, {"key": "k", "kind": "bogus", "variants": ["a", "b"]}, format="json"),
            self.c.post(BASE, {"key": "Bad Key", "kind": "hint_strategy", "variants": ["a", "b"]}, format="json"),
            self.c.post(BASE, {"key": "k", "kind": "hint_strategy", "variants": ["a"]}, format="json"),
        ):
            body = r.json()
            self.assertEqual(r.status_code, 400)
            self.assertTrue(body["detail"].isascii(), body)
            self.assertFalse(body["detail_ar"].isascii(), body)
        _exp("e2", status="running")
        r = self.c.post(f"{BASE}{exp.pk}/start/")
        self.assertEqual(r.status_code, 409)
        self.assertFalse(r.json()["detail_ar"].isascii())

    @override_settings(EXPERIMENTS_ENABLED=False)
    def test_flag_off_is_404_for_the_admin_but_403_still_first(self):
        self.login(self.admin)
        self.assertEqual(self.c.get(BASE).status_code, 404)
        self.login(self.learner)
        self.assertEqual(self.c.get(BASE).status_code, 403)

    def test_create_start_stop_winner_with_audit(self):
        self.login(self.admin)
        r = self.c.post(BASE, {"key": "hint-wording", "kind": "hint_strategy",
                               "variants": ["default", "wording_b"]}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        pk = r.json()["id"]
        self.assertEqual(self.c.post(f"{BASE}{pk}/winner/", {"variant": "default"}, format="json").status_code, 400)
        self.assertEqual(self.c.post(f"{BASE}{pk}/stop/").status_code, 400)
        self.assertEqual(self.c.post(f"{BASE}{pk}/start/").json()["status"], "running")
        self.assertEqual(self.c.post(f"{BASE}{pk}/start/").status_code, 400)
        self.assertEqual(self.c.post(f"{BASE}{pk}/stop/").json()["status"], "stopped")
        self.assertEqual(self.c.post(f"{BASE}{pk}/winner/", {"variant": "nope"}, format="json").status_code, 400)
        with patch.object(experiments, "results", return_value=SIGNIFICANT):
            r = self.c.post(f"{BASE}{pk}/winner/", {"variant": "wording_b", "reason": "better"}, format="json")
        self.assertEqual(r.json()["winner"], "wording_b")
        rows = AdminAuditLog.objects.filter(model_name="Experiment").order_by("id")
        self.assertEqual(
            [a.action for a in rows],
            ["experiment_created", "experiment_started", "experiment_stopped", "experiment_winner_picked"])
        self.assertTrue(all(a.user_id == self.admin.pk for a in rows))
        self.assertEqual(rows.last().changes["after"], "wording_b")

    def test_winner_changes_nothing_else(self):
        exp = _exp(status="stopped")
        self.login(self.admin)
        with patch.object(experiments, "results", return_value=SIGNIFICANT):
            self.c.post(f"{BASE}{exp.pk}/winner/", {"variant": "wording_b"}, format="json")
        exp.refresh_from_db()
        self.assertEqual((exp.status, exp.variants), ("stopped", ["default", "wording_b"]))
        self.assertEqual(experiments.variant_for(_user("n@example.com"), "hint_strategy"), "default")

    def test_second_running_of_a_kind_is_refused(self):
        _exp("e1", status="running")
        other = _exp("e2")
        self.login(self.admin)
        r = self.c.post(f"{BASE}{other.pk}/start/")
        self.assertEqual(r.status_code, 409)
        other.refresh_from_db()
        self.assertEqual(other.status, "draft")
        self.assertFalse(AdminAuditLog.objects.filter(action="experiment_started").exists())

    def test_bad_input(self):
        self.login(self.admin)
        for body in (
            {"key": "k", "kind": "bogus", "variants": ["a", "b"]},
            {"key": "k", "kind": "hint_strategy", "variants": ["a"]},
            {"key": "k", "kind": "hint_strategy", "variants": ["a", "a"]},
            {"key": "k", "kind": "hint_strategy", "variants": ["a", "B C"]},
            {"key": "Bad Key", "kind": "hint_strategy", "variants": ["a", "b"]},
        ):
            self.assertEqual(self.c.post(BASE, body, format="json").status_code, 400, body)
        self.assertEqual(Experiment.objects.count(), 0)
        self.assertEqual(AdminAuditLog.objects.filter(model_name="Experiment").count(), 0)

    def test_learner_gets_no_arm_data_from_any_experiment_route(self):
        exp = _exp(status="running")
        experiments.variant_for(self.learner, "hint_strategy")
        self.login(self.learner)
        for path in (BASE, f"{BASE}{exp.pk}/"):
            r = self.c.get(path)
            self.assertEqual(r.status_code, 403)
            self.assertNotIn("wording_b", r.content.decode())


@ON
class WinnerGateTests(JourneyModelsBase):
    """Picking a winner needs n >= 100 in every arm and a significant gap."""

    def setUp(self):
        super().setUp()
        self.exp = _exp(status="stopped")
        Experiment.objects.filter(pk=self.exp.pk).update(started_at=self.exp.created_at)
        self.exp.refresh_from_db()
        Card.objects.bulk_create([
            Card(course=self.course, card_id=f"k{i}", card_type="knowledge", title=f"C{i}", content="c", order=i)
            for i in range(1, 101)
        ])
        self.cards = list(Card.objects.filter(course=self.course).order_by("order"))
        self.admin = _user("adm@example.com", is_staff=True)
        Grant.objects.create(user=self.admin, code="experiments.manage")
        self.c = APIClient()
        self.c.force_authenticate(get_user_model().objects.get(pk=self.admin.pk))

    def _arm(self, n, variant, correct):
        u = _user(f"w{variant}{n}@example.com")
        ExperimentAssignment.objects.create(user=u, experiment=self.exp, variant=variant)
        en = CourseEnrollment.objects.create(user=u, course=self.course)
        CardAttempt.objects.bulk_create([
            CardAttempt(enrollment=en, card=card, is_correct=i < correct, time_spent_sec=5)
            for i, card in enumerate(self.cards[:n])
        ])

    def _winner(self, variant="wording_b"):
        return self.c.post(f"{BASE}{self.exp.pk}/winner/", {"variant": variant}, format="json")

    def test_99_in_one_arm_is_refused_100_is_allowed(self):
        self._arm(100, "default", 50)
        self._arm(99, "wording_b", 90)
        res = experiments.results(self.exp)
        self.assertEqual((res["arms"]["default"]["n"], res["arms"]["wording_b"]["n"]), (100, 99))
        self.assertFalse(res["enough_data"])
        r = self._winner()
        self.assertEqual(r.status_code, 400)
        self.assertIn("not enough data", r.json()["detail"])
        self.assertIn("n=99", r.json()["detail"])
        self.assertFalse(r.json()["detail_ar"].isascii())
        self.exp.refresh_from_db()
        self.assertFalse(self.exp.winner)
        self._arm(1, "wording_b", 1)  # a second learner with one more first attempt makes n=100
        ok = self._winner()
        self.assertEqual(ok.status_code, 200, ok.content)
        self.assertEqual(ok.json()["winner"], "wording_b")

    def test_enough_data_but_not_significant_is_refused(self):
        self._arm(100, "default", 50)
        self._arm(100, "wording_b", 51)
        res = experiments.results(self.exp)
        self.assertTrue(res["enough_data"])
        self.assertFalse(res["significant"])
        r = self._winner()
        self.assertEqual(r.status_code, 400)
        self.assertIn("not significant", r.json()["detail"])
        self.assertFalse(r.json()["detail_ar"].isascii())
        self.exp.refresh_from_db()
        self.assertFalse(self.exp.winner)

    def test_enough_and_significant_is_accepted(self):
        self._arm(100, "default", 50)
        self._arm(100, "wording_b", 80)
        self.assertTrue(experiments.results(self.exp)["significant"])
        self.assertEqual(self._winner().status_code, 200)


@ON
class ResultsTests(JourneyModelsBase):
    def setUp(self):
        super().setUp()
        self.exp = _exp(status="running")
        self.exp.started_at = self.exp.created_at
        self.exp.save()
        self.cards = [
            Card.objects.create(course=self.course, card_id=f"k{i}", card_type="knowledge",
                                title=f"C{i}", content="c", order=i)
            for i in range(1, 4)
        ]

    def _learner(self, n, variant, correct_flags):
        u = _user(f"r{n}@example.com")
        ExperimentAssignment.objects.create(user=u, experiment=self.exp, variant=variant)
        en = CourseEnrollment.objects.create(user=u, course=self.course)
        for card, ok in zip(self.cards, correct_flags):
            CardAttempt.objects.create(enrollment=en, card=card, is_correct=ok, hint_level_used=0 if ok else 1,
                                       time_spent_sec=10)
        return en

    def test_not_enough_data(self):
        self._learner(1, "default", [True, True, False])
        res = experiments.results(self.exp)
        self.assertFalse(res["enough_data"])
        self.assertEqual(res["message"], "not enough data")
        self.assertIsNone(res["tests"])
        self.assertEqual(res["arms"]["default"]["n"], 3)
        self.assertEqual(res["arms"]["wording_b"]["n"], 0)

    def test_counts_first_attempt_only_and_runs_test_when_enough(self):
        en = self._learner(1, "default", [False, False, False])
        CardAttempt.objects.create(enrollment=en, card=self.cards[0], is_correct=True)  # retry, ignored
        self._learner(2, "wording_b", [True, True, True])
        old = experiments.MIN_N_PER_ARM
        experiments.MIN_N_PER_ARM = 3
        try:
            res = experiments.results(self.exp)
        finally:
            experiments.MIN_N_PER_ARM = old
        a, b = res["arms"]["default"], res["arms"]["wording_b"]
        self.assertEqual((a["n"], a["correct"], a["hinted"]), (3, 0, 3))
        self.assertEqual((b["n"], b["correct"], b["hinted"]), (3, 3, 0))
        self.assertEqual(a["mean_seconds"], 10)
        self.assertTrue(res["enough_data"])
        self.assertGreater(res["tests"]["wording_b"]["success"]["z"], 0)
        self.assertLess(res["tests"]["wording_b"]["success"]["p"], 0.05)

    def test_attempts_before_the_start_are_not_counted(self):
        self._learner(1, "default", [True, True, True])
        from datetime import timedelta

        Experiment.objects.filter(pk=self.exp.pk).update(started_at=self.exp.created_at + timedelta(days=1))
        self.exp.refresh_from_db()
        self.assertEqual(experiments.results(self.exp)["arms"]["default"]["n"], 0)

    def test_only_attempts_after_the_learners_assignment_count(self):
        self._learner(1, "default", [True, True, True])
        ExperimentAssignment.objects.update(created_at=timezone.now() + timedelta(days=1))
        self.assertEqual(experiments.results(self.exp)["arms"]["default"]["n"], 0)
        ExperimentAssignment.objects.update(created_at=timezone.now() - timedelta(days=1))
        self.assertEqual(experiments.results(self.exp)["arms"]["default"]["n"], 3)

    def test_attempts_after_the_experiment_stopped_are_not_counted(self):
        self._learner(1, "default", [True, True, True])
        Experiment.objects.filter(pk=self.exp.pk).update(
            status="stopped", stopped_at=timezone.now() - timedelta(days=1))
        self.exp.refresh_from_db()
        self.assertEqual(experiments.results(self.exp)["arms"]["default"]["n"], 0)

    def test_results_use_a_constant_number_of_queries_without_an_in_list(self):
        for i in range(5):
            self._learner(i, "default" if i % 2 else "wording_b", [True, False, True])
        with CaptureQueriesContext(connection) as ctx:
            experiments.results(self.exp)
        self.assertLessEqual(len(ctx), 3)
        for q in ctx.captured_queries:
            self.assertNotRegex(q["sql"], r'"user_id" IN \(')

    def test_results_carry_a_plain_explanation_in_both_languages(self):
        res = experiments.results(self.exp)
        self.assertIn("p is", res["explain"]["en"])
        self.assertIn("n is", res["explain"]["en"])
        self.assertFalse(res["explain"]["ar"].isascii())
        self.assertFalse(res["message_ar"].isascii())
        self.assertFalse(res["significant"])

    def test_detail_endpoint_for_admin(self):
        self._learner(1, "default", [True, False, False])
        admin = _user("adm@example.com", is_staff=True)
        Grant.objects.create(user=admin, code="experiments.manage")
        c = APIClient()
        c.force_authenticate(get_user_model().objects.get(pk=admin.pk))
        body = c.get(f"{BASE}{self.exp.pk}/").json()
        self.assertEqual(body["results"]["message"], "not enough data")
        self.assertEqual(body["results"]["arms"]["default"]["n"], 3)
