"""P02 task 7: card quality rules in warning mode."""

from django.test import SimpleTestCase, TestCase, override_settings

from services import card_quality_rules as r


def card(cid, ctype, variant="", **kw):
    base = {
        "card_id": cid, "card_type": ctype, "variant": variant,
        "title": "T", "content": "short text", "title_ar": "", "content_ar": "",
        "details": {}, "details_ar": {}, "has_objective": True, "has_concept": True,
    }
    base.update(kw)
    return base


GOOD_MCQ = {"options": ["a", "b", "c"], "correctAnswer": 0,
            "wrongAnswerExplanations": ["no, because x", "no, because y"]}


def good_lesson():
    return [
        card("k1", "knowledge"),
        card("a1", "action", "build_artifact"),
        card("q1", "quiz", "mcq", details=GOOD_MCQ, details_ar=GOOD_MCQ),
        card("d1", "discussion", "reflection"),
    ]


def bad_lesson():
    long_text = " ".join(["word"] * 130)
    mcq_bad = {"options": ["a", "b", "c"], "correctAnswer": 0}
    return [
        card("a1", "action", "build_artifact"),
        card("k1", "knowledge", content=long_text),
        card("k2", "knowledge"),
        card("k3", "knowledge"),
        card("k4", "knowledge"),
        card("q1", "quiz", "mcq", details=mcq_bad,
             details_ar={"options": ["a", "b"], "correctAnswer": 0},
             has_objective=False, has_concept=False),
    ]


class CardQualityRulesTest(SimpleTestCase):
    def test_good_lesson_has_no_warnings(self):
        self.assertEqual(r.check_lesson(good_lesson()), [])

    def test_bad_lesson_gives_each_warning(self):
        codes = {w.code for w in r.check_lesson(bad_lesson())}
        self.assertEqual(codes, {
            r.WORDS_OVER_LIMIT, r.CONSTRUCTIVE_BEFORE_KNOWLEDGE,
            r.GRADED_NO_OBJECTIVE, r.GRADED_NO_CONCEPT,
            r.GRADED_NO_OPTION_FEEDBACK, r.ICAP_SHARE_OUT_OF_RANGE,
            r.OPTION_COUNT_MISMATCH,
        })

    def test_warning_has_both_languages_and_card_id(self):
        w = r.check_face_words(bad_lesson())[0]
        self.assertEqual(w.card_id, "k1")
        self.assertTrue(w.message and w.message_ar)

    def test_word_limit_is_inclusive_at_120(self):
        c = card("k1", "knowledge", title="", content=" ".join(["w"] * 120))
        self.assertEqual(r.check_face_words([c]), [])
        c["content_ar"] = " ".join(["w"] * 121)
        self.assertEqual(len(r.check_face_words([c])), 1)

    def test_feedback_n_minus_1_is_accepted(self):
        self.assertEqual(r.check_graded_items([card("q", "quiz", "mcq", details=GOOD_MCQ)]), [])

    def test_unknown_family_is_ignored_by_icap(self):
        self.assertEqual(r.check_icap_share([card("x", "bogus")]), [])


class PublishWarningModeTest(TestCase):
    def _course(self):
        from django.contrib.auth import get_user_model
        from api.courses.models import Card, Course

        user = get_user_model().objects.create_user(email="cq@example.com", password="x")
        from api.courses.models import CourseCategory, Domain

        domain = Domain.objects.create(name="D", slug="d", icon="x")
        cat = CourseCategory.objects.create(name="C", slug="c", domain=domain)
        course = Course.objects.create(title="C", description="D", instructor=user,
                                       category=cat, difficulty="beginner", duration_hours=1)
        Card.objects.create(course=course, card_id="a1", card_type="action",
                            title="t", content="c", order=1)
        Card.objects.create(course=course, card_id="q1", card_type="quiz",
                            title="t", content="c", order=2,
                            details={"options": ["a", "b"], "correctAnswer": 0})
        return course

    def _run(self, course):
        from services.quality_assurance_service import QualityAssuranceService
        return QualityAssuranceService().validate_for_publishing(course)

    def test_warnings_never_block_by_default(self):
        res = self._run(self._course())
        self.assertTrue(any("Card quality" in w for w in res["warnings"]))
        self.assertFalse(any("Card quality" in b for b in res["blocking_issues"]))
        self.assertTrue(res["card_quality"])

    @override_settings(CARD_QUALITY_BLOCKING=True)
    def test_blocking_setting_moves_them_to_blocking(self):
        res = self._run(self._course())
        self.assertTrue(any("Card quality" in b for b in res["blocking_issues"]))
        self.assertFalse(any("Card quality" in w for w in res["warnings"]))
