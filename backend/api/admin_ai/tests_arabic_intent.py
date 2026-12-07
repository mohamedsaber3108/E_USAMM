"""P08-S2-T24: 20 Arabic admin briefs parse to the right action, with no AI key."""

from django.test import SimpleTestCase

from api.admin_ai.operator_policy import READ_ONLY_ACTIONS, validate_params
from services.admin_ai_arabic import has_arabic, normalize, parse_arabic_intent
from services.admin_ai_service import AdminAIService

BRIEFS = [
    ("اعمل كورس عن إدارة المشاريع", "create_course"),
    ("أنشئ دورة عن الذكاء الاصطناعي للمبتدئين", "create_course"),
    ("انشاء كورس حول التسويق الرقمي مع 40 بطاقة", "create_course"),
    ("صمم دورة بعنوان \"أساسيات المحاسبة\"", "create_course"),
    ("سوي كورس في اللغة الإنجليزية", "create_course"),
    ("اعمل حزمة عن تطوير الويب", "create_bundle"),
    ("أنشئ باقة عن الأمن السيبراني", "create_bundle"),
    ("اصنع مسار عن علوم البيانات", "create_bundle"),
    ("اعرض الكورسات", "list_courses"),
    ("أظهر قائمة الدورات", "list_courses"),
    ("وريني الكورسات", "list_courses"),
    ("اعرض الإحصائيات", "show_analytics"),
    ("أريد تحليلات المنصة", "show_analytics"),
    ("ما هي الكورسات الضعيفة؟", "analyze_weak_courses"),
    ("حلل نسبة التسرب", "analyze_weak_courses"),
    ("حسّن الكورس رقم 3", "improve_course"),
    ("وسّع الكورس بإضافة بطاقات", "expand_course"),
    ("اعمل خريطة تعلم لمنهج البرمجة", "create_roadmap"),
    ("مساعدة", "help"),
    ("ماذا تستطيع أن تفعل؟ اعرض الأوامر", "help"),
]


class ArabicIntentTests(SimpleTestCase):
    def test_twenty_briefs_parse(self):
        self.assertEqual(len(BRIEFS), 20)
        for text, action in BRIEFS:
            with self.subTest(text=text):
                result = parse_arabic_intent(text)
                self.assertIsNotNone(result)
                self.assertEqual(result["action"], action)

    def test_parsed_actions_stay_behind_the_allow_list(self):
        for text, _ in BRIEFS:
            action = parse_arabic_intent(text)["action"]
            # expand_course and confirm_latest are parsed, then refused by the allow-list gate
            self.assertIn(action, READ_ONLY_ACTIONS | {"confirm_latest", "expand_course"})
        self.assertNotIn("expand_course", READ_ONLY_ACTIONS)

    def test_confirm_is_parsed_but_not_allowed_to_run(self):
        result = parse_arabic_intent("موافق")
        self.assertEqual(result["action"], "confirm_latest")
        self.assertNotIn("confirm_latest", READ_ONLY_ACTIONS)

    def test_title_keeps_the_admin_spelling(self):
        result = parse_arabic_intent("اعمل كورس عن إدارة المشاريع")
        self.assertEqual(result["parameters"]["title"], "إدارة المشاريع")

    def test_quoted_title_and_difficulty_and_cards(self):
        result = parse_arabic_intent('صمم دورة بعنوان "أساسيات المحاسبة" للمبتدئين 50 بطاقة')
        params = result["parameters"]
        self.assertEqual(params["title"], "أساسيات المحاسبة")
        self.assertEqual(params["difficulty"], "beginner")
        self.assertEqual(params["card_count"], 50)

    def test_params_pass_the_policy_validation(self):
        result = parse_arabic_intent("اعمل كورس عن إدارة المشاريع")
        cleaned = validate_params(result["action"], result["parameters"])
        self.assertEqual(cleaned["title"], "إدارة المشاريع")

    def test_english_and_unknown_text_fall_through(self):
        self.assertIsNone(parse_arabic_intent("create a course about React"))
        self.assertIsNone(parse_arabic_intent("مرحبا كيف حالك"))
        self.assertIsNone(parse_arabic_intent(""))
        self.assertIsNone(parse_arabic_intent(None))

    def test_marks_and_letter_shapes_are_unified(self):
        self.assertEqual(normalize("أَنْشِئْ"), normalize("انشي"))
        self.assertTrue(has_arabic("abc ك"))
        self.assertFalse(has_arabic("abc"))

    def test_service_uses_the_arabic_path_without_an_ai_client(self):
        service = object.__new__(AdminAIService)  # no AI client is built
        result = service.analyze_admin_intent("اعرض الكورسات")
        self.assertEqual(result["action"], "list_courses")
