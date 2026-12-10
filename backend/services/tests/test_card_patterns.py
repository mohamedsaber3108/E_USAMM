"""P23-A1-T2 and P23-A5-T1: pattern select_pattern and the rule-based objective classifier."""

from django.test import SimpleTestCase

from services import card_patterns as pat


class ClassifierTests(SimpleTestCase):
    CASES = {
        "procedure": ["How to configure a load balancer", "اكتب خطوات تثبيت الخادم"],
        "decision": ["Choose between SQL and NoSQL", "قارن بين الخيارات"],
        "skill": ["Debug a failing deployment", "تدرّب على التفاوض"],
        "attitude": ["Build an empathy mindset in support", "عقلية النمو"],
        "principle": ["Explain how feedback loops work", "لماذا ترتفع الأسعار"],
        "fact": ["Recall the history of HTTP", "اذكر أجزاء الشاشة"],
        "concept": ["Define a cache", "ما هو الكاش"],
    }

    def test_each_class(self):
        for kind, texts in self.CASES.items():
            for t in texts:
                self.assertEqual(pat.classify_objective(t), kind, t)

    def test_all_seven_classes_covered(self):
        self.assertEqual(set(self.CASES), set(pat.OBJECTIVE_TYPES))

    def test_empty_and_unknown_fall_back(self):
        for t in (None, "", "   ", 42, "zzz qqq"):
            self.assertEqual(pat.classify_objective(t), pat.DEFAULT_OBJECTIVE_TYPE)


class TableTests(SimpleTestCase):
    def test_table_covers_every_type_with_known_patterns(self):
        self.assertEqual(set(pat.OBJECTIVE_PATTERNS), set(pat.OBJECTIVE_TYPES))
        for ps in pat.OBJECTIVE_PATTERNS.values():
            self.assertEqual(len(ps), 3)
            self.assertTrue(all(p in pat.PATTERNS for p in ps))


class SelectTests(SimpleTestCase):
    def test_first_choice_with_no_history(self):
        for kind, ps in pat.OBJECTIVE_PATTERNS.items():
            self.assertEqual(pat.select_pattern(kind), ps[0])

    def test_prefers_unused_pattern(self):
        first, second, _ = pat.OBJECTIVE_PATTERNS["concept"]
        self.assertEqual(pat.select_pattern("concept", history=[first]), second)

    def test_never_three_in_a_row(self):
        first = pat.OBJECTIVE_PATTERNS["concept"][0]
        got = pat.select_pattern("concept", history=[first, first])
        self.assertNotEqual(got, first)

    def test_all_used_still_returns_valid_pattern(self):
        used = list(pat.OBJECTIVE_PATTERNS["concept"])
        got = pat.select_pattern("concept", history=used)
        self.assertIn(got, pat.PATTERNS)

    def test_unknown_type_uses_default_and_ignores_domain(self):
        self.assertEqual(pat.select_pattern("nope", domain="marketing"), pat.select_pattern("concept"))

    def test_lesson_of_eight_passes_variety(self):
        kinds = ["concept", "principle", "procedure", "decision", "fact", "skill", "attitude", "concept"]
        history = []
        for k in kinds:
            history.append(pat.select_pattern(k, history=history))
        warnings = [w for w in pat.check_variety(history, ["what_if_slider"])]
        self.assertEqual(warnings, [])
