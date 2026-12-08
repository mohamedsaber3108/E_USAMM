"""P16 task 4: quality bar gate registry (services/quality_bar.py)."""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.test import SimpleTestCase, TestCase, override_settings

from api.courses.models import Card, Course, CourseCategory, Domain
from api.knowledge.models import ContentCitation, GenerationAudit, KnowledgeSource, QualityStandard
from services import quality_bar as qb
from services.tests.test_publish_gate_p16 import make_reviewer

User = get_user_model()


class OverallRulesTest(SimpleTestCase):
    def test_fail_beats_everything(self):
        self.assertEqual(qb.overall_status(["pass", "warn", "fail", "not_run"]), "fail")

    def test_warn_beats_pass(self):
        self.assertEqual(qb.overall_status(["pass", "warn", "not_run"]), "warn")

    def test_pass_with_not_run_is_pass(self):
        self.assertEqual(qb.overall_status(["pass", "not_run", "not_run"]), "pass")

    def test_only_not_run_is_never_pass(self):
        self.assertEqual(qb.overall_status(["not_run"] * 10), "not_run")
        self.assertEqual(qb.overall_status([]), "not_run")


class CourseFixtureMixin:
    def _make(self, cards=0, peer=False, card_type="knowledge", content="c"):
        user = User.objects.create_user(email="qb@example.com", password="x")
        self.user = user
        domain = Domain.objects.create(name="QD", slug="qd", icon="x")
        cat = CourseCategory.objects.create(name="QC", slug="qc", domain=domain)
        QualityStandard.objects.create(
            domain=domain, min_sources_per_course=0, min_sources_per_card=0,
            min_quality_score=0, min_cards_per_course=1, min_learning_outcomes=1,
            require_peer_review=peer, max_ai_temperature=0.5,
            card_distribution={"knowledge": 100},
        )
        course = Course.objects.create(
            title="T", title_ar="ت", slug="qb-1", description="d", description_ar="و",
            category=cat, difficulty="intermediate", duration_hours=1, instructor=user,
        )
        for i in range(cards):
            Card.objects.create(
                course=course, card_id=f"k{i}", card_type=card_type, title=f"c{i}",
                title_ar=f"ب{i}", content=content, content_ar="م", points=1, order=i,
            )
        return course

    def _cite(self, course, count):
        src = KnowledgeSource.objects.create(title="S", credibility=3)
        ct = ContentType.objects.get_for_model(Card)
        for card in course.cards.order_by("order")[:count]:
            ContentCitation.objects.create(source=src, content_type=ct, object_id=card.pk)


class Gate1Test(CourseFixtureMixin, TestCase):
    def test_no_knowledge_cards_not_run(self):
        course = self._make(cards=0)
        self.assertEqual(qb.gate_1_grounding(course)["status"], "not_run")

    def test_no_citation_fails(self):
        course = self._make(cards=10)
        self.assertEqual(qb.gate_1_grounding(course)["status"], "fail")

    def test_low_share_warns(self):
        course = self._make(cards=10)
        self._cite(course, 2)  # 0.2
        self.assertEqual(qb.gate_1_grounding(course)["status"], "warn")

    def test_enough_share_passes(self):
        course = self._make(cards=10)
        self._cite(course, 3)  # 0.3 is the floor
        gate = qb.gate_1_grounding(course)
        self.assertEqual(gate["status"], "pass")
        self.assertEqual(gate["details"]["cited_cards"], 3)

    def test_non_knowledge_cards_do_not_count(self):
        course = self._make(cards=10, card_type="quiz")
        self.assertEqual(qb.gate_1_grounding(course)["status"], "not_run")


class Gate4Test(SimpleTestCase):
    def _run(self, result):
        qa = MagicMock()
        qa.validate_source_authority.return_value = result
        with patch.object(qb, "_qa", return_value=qa):
            return qb.gate_4_source_tier_and_decay(object())

    def test_no_sources_not_run(self):
        self.assertEqual(self._run({"passed": True, "sources_checked": 0})["status"], "not_run")

    def test_blocked_source_fails(self):
        gate = self._run({
            "passed": False, "sources_checked": 1, "minimum_tier_required": "official",
            "sources_blocked": [{"title": "x", "tier": "community", "reason": "low"}],
        })
        self.assertEqual(gate["status"], "fail")

    def test_decay_warns(self):
        gate = self._run({
            "passed": True, "sources_checked": 1, "sources_blocked": [],
            "authority_scores": [{"title": "old", "modifiers": [{"type": "recency_penalty"}]}],
        })
        self.assertEqual(gate["status"], "warn")
        self.assertEqual(gate["details"]["decayed_sources"], ["old"])

    def test_clean_passes(self):
        gate = self._run({
            "passed": True, "sources_checked": 2, "sources_blocked": [],
            "authority_scores": [{"title": "a", "modifiers": [{"type": "peer_reviewed"}]}, {"title": "b"}],
        })
        self.assertEqual(gate["status"], "pass")


class Gate5Test(CourseFixtureMixin, TestCase):
    def test_no_cards_not_run(self):
        self.assertEqual(qb.gate_5_pedagogy(self._make(cards=0))["status"], "not_run")

    def test_clean_passes(self):
        course = self._make(cards=3)
        with patch.object(qb, "check_course_cards", return_value=[]):
            self.assertEqual(qb.gate_5_pedagogy(course)["status"], "pass")

    def test_long_card_face_warns(self):
        course = self._make(cards=3, content="word " * 200)
        gate = qb.gate_5_pedagogy(course)
        self.assertEqual(gate["status"], "warn")
        codes = [w["code"] for w in gate["details"]["card_warnings"]]
        self.assertIn("words_over_limit", codes)

    def test_methodology_violation_fails(self):
        # 15 knowledge cards, no quiz in the second segment of 10
        course = self._make(cards=15)
        gate = qb.gate_5_pedagogy(course)
        self.assertEqual(gate["status"], "fail")
        self.assertEqual(gate["details"]["methodology_violations"][0]["rule"], "retrieval_practice")

    def test_inactive_cards_ignored(self):
        course = self._make(cards=15)
        Card.objects.filter(course=course).update(is_active=False)
        self.assertEqual(qb.gate_5_pedagogy(course)["status"], "not_run")


class Gate7Test(SimpleTestCase):
    def _course(self, ar=True):
        return SimpleNamespace(id=1, title_ar="ت" if ar else "", description_ar="")

    def _run(self, course, issues=(), drifts=()):
        arabic = SimpleNamespace(issues=list(issues))
        parity = SimpleNamespace(drifts=list(drifts))
        with patch("services.arabic_quality_gate.validate_arabic_quality", return_value=arabic), \
                patch("services.parity_checker.check_parity", return_value=parity):
            return qb.gate_7_arabic_parity(course)

    def test_no_arabic_not_run(self):
        self.assertEqual(self._run(self._course(ar=False))["status"], "not_run")

    def test_clean_passes(self):
        self.assertEqual(self._run(self._course())["status"], "pass")

    def test_drift_warns(self):
        self.assertEqual(self._run(self._course(), drifts=[object()])["status"], "warn")

    def test_soft_issue_warns(self):
        issue = SimpleNamespace(severity="warn")
        self.assertEqual(self._run(self._course(), issues=[issue])["status"], "warn")

    def test_blocking_issue_fails(self):
        issue = SimpleNamespace(severity="block")
        self.assertEqual(self._run(self._course(), issues=[issue])["status"], "fail")


class Gate9Test(CourseFixtureMixin, TestCase):
    def test_not_required_not_run(self):
        course = self._make(cards=2, peer=False)
        self.assertEqual(qb.gate_9_human_review(course)["status"], "not_run")

    def test_required_and_missing_fails(self):
        course = self._make(cards=2, peer=True)
        gate = qb.gate_9_human_review(course)
        self.assertEqual(gate["status"], "fail")
        self.assertEqual(gate["details"]["review_state"], "missing")

    def test_approved_passes_then_edit_makes_it_stale(self):
        course = self._make(cards=2, peer=True)
        GenerationAudit(
            content_type=ContentType.objects.get_for_model(course), object_id=course.pk,
            model_id="m", status="approved", reviewed_by=make_reviewer(),
        ).save()
        self.assertEqual(qb.gate_9_human_review(course)["status"], "pass")
        Card.objects.filter(course=course).update(content="changed")
        gate = qb.gate_9_human_review(course)
        self.assertEqual(gate["status"], "fail")
        self.assertEqual(gate["details"]["review_state"], "stale")


class RegistryTest(CourseFixtureMixin, TestCase):
    def test_order_is_stable_and_complete(self):
        course = self._make(cards=3)
        first = qb.run_quality_bar(course)
        second = qb.run_quality_bar(course)
        self.assertEqual([g["gate"] for g in first["gates"]], list(range(1, 12)))
        self.assertEqual(
            [(g["gate"], g["name"]) for g in first["gates"]],
            [(g["gate"], g["name"]) for g in second["gates"]],
        )

    def test_unbuilt_gates_are_not_run_with_reason(self):
        result = qb.run_quality_bar(self._make(cards=3))
        by_no = {g["gate"]: g for g in result["gates"]}
        for n in (2, 3, 6, 8, 10):
            self.assertEqual(by_no[n]["status"], "not_run")
            self.assertTrue(by_no[n]["reason"])

    def test_gate_error_becomes_not_run(self):
        course = self._make(cards=3)
        with patch.dict(qb._LIVE, {1: MagicMock(side_effect=RuntimeError("boom"))}):
            result = qb.run_quality_bar(course)
        self.assertEqual(result["gates"][0]["status"], "not_run")
        self.assertEqual(result["gates"][0]["name"], "grounding_coverage")

    @override_settings(QUALITY_BAR_MODE="enforce")
    def test_enforce_crashed_gate_is_fail(self):
        course = self._make(cards=3)
        with patch.dict(qb._LIVE, {1: MagicMock(side_effect=RuntimeError("boom"))}):
            result = qb.run_quality_bar(course)
        self.assertEqual(result["gates"][0]["status"], "fail")
        self.assertEqual(result["overall"], "fail")
        self.assertTrue(result["would_block"])

    @override_settings(QUALITY_BAR_MODE="enforce")
    def test_enforce_unknown_status_is_fail(self):
        course = self._make(cards=3)
        with patch.dict(qb._LIVE, {1: MagicMock(return_value={"gate": 1, "name": "x", "status": "weird"})}):
            result = qb.run_quality_bar(course)
        self.assertEqual(result["gates"][0]["status"], "fail")

    def test_info_mode_unknown_status_is_not_run(self):
        course = self._make(cards=3)
        with patch.dict(qb._LIVE, {1: MagicMock(return_value={"gate": 1, "name": "x", "status": "weird"})}):
            result = qb.run_quality_bar(course)
        self.assertEqual(result["gates"][0]["status"], "not_run")
        self.assertFalse(result["would_block"])

    @override_settings(QUALITY_BAR_MODE="enforce")
    def test_enforce_required_gate_not_run_is_fail(self):
        def ok(n):
            return MagicMock(return_value={"gate": n, "name": "x", "status": "pass", "reason": "", "details": {}})
        patched = {n: ok(n) for n in qb.REQUIRED_GATES}
        patched[7] = MagicMock(return_value={"gate": 7, "name": "x", "status": "not_run", "reason": "r", "details": {}})
        with patch.dict(qb._LIVE, patched):
            result = qb.run_quality_bar(self._make(cards=3))
        self.assertEqual(result["overall"], "fail")
        self.assertTrue(result["would_block"])

    @override_settings(QUALITY_BAR_MODE="enforce")
    def test_enforce_all_required_pass_is_pass(self):
        patched = {
            n: MagicMock(return_value={"gate": n, "name": "x", "status": "pass", "reason": "", "details": {}})
            for n in qb.REQUIRED_GATES + (11,)  # gate 11 only warns on thin test cards
        }
        with patch.dict(qb._LIVE, patched):
            result = qb.run_quality_bar(self._make(cards=3))
        self.assertEqual(result["overall"], "pass")
        self.assertFalse(result["would_block"])

    def test_gate_numbers_match_tables(self):
        self.assertEqual(set(qb.GATE_NUMBERS), set(qb._LIVE) | set(qb._NOT_BUILT))
        self.assertFalse(set(qb._LIVE) & set(qb._NOT_BUILT))

    def test_mode_defaults_to_warn_and_never_blocks(self):
        result = qb.run_quality_bar(self._make(cards=10))  # gate 1 fails
        self.assertEqual(result["overall"], "fail")
        self.assertEqual(result["mode"], "warn")
        self.assertFalse(result["would_block"])

    @override_settings(QUALITY_BAR_MODE="enforce")
    def test_enforce_marks_would_block_on_fail(self):
        result = qb.run_quality_bar(self._make(cards=10))
        self.assertEqual(result["mode"], "enforce")
        self.assertTrue(result["would_block"])

    @override_settings(QUALITY_BAR_MODE="bogus")
    def test_bad_mode_falls_back_to_warn(self):
        self.assertEqual(qb.get_mode(), "warn")

    def test_publish_decision_unchanged(self):
        from services.quality_assurance_service import get_quality_assurance_service

        course = self._make(cards=3)
        result = get_quality_assurance_service().validate_for_publishing(course)
        self.assertNotIn("quality_bar", result)
