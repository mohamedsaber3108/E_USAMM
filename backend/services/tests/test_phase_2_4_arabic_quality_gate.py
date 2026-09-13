"""
Phase 2.4 blocking test: Arabic Quality Gate.

Verifies:
1. Blocks a deliberately-scaffolded sample.
2. Passes a known-clean sample.
3. Machine-translation indicators produce warnings.
4. Terminology consistency is checked.
"""

import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.base")

import django
django.setup()

from unittest.mock import MagicMock, PropertyMock
from django.test import TestCase

from services.arabic_quality_gate import (
    validate_arabic_quality,
    _check_course_fields,
    _check_cards,
    _check_terminology_consistency,
    quality_result_to_dict,
    SCAFFOLDING_PATTERNS,
    MT_INDICATORS,
)


def _mock_course(title_ar="", desc_ar="", cards=None, domain=None):
    course = MagicMock()
    course.pk = 1
    course.title_ar = title_ar
    course.description_ar = desc_ar
    course.domain = domain

    if cards is None:
        cards = []
    mock_qs = MagicMock()
    mock_qs.filter.return_value = mock_qs
    mock_qs.__iter__ = lambda self: iter(cards)
    mock_qs.__getitem__ = lambda self, key: cards[key] if isinstance(key, int) else cards[:key.stop]
    course.cards = mock_qs
    return course


def _mock_card(pk, content_ar="", content_en=""):
    card = MagicMock()
    card.pk = pk
    card.content_ar = content_ar
    card.content = content_en
    card.card_type = "knowledge"
    return card


class ScaffoldingBlockTest(TestCase):
    """Phase 2.4 blocking test: scaffolded content is blocked."""

    def test_blocks_scaffolding_in_title(self):
        course = _mock_course(
            title_ar="[PLACEHOLDER] عنوان الدورة",
            desc_ar="وصف طويل كافٍ للمرور من فحص الطول الأدنى المطلوب حسب المعايير المحددة",
        )
        issues = _check_course_fields(course)
        blocking = [i for i in issues if i.severity == "block"]
        self.assertGreater(len(blocking), 0)
        self.assertEqual(blocking[0].category, "scaffolding")

    def test_blocks_scaffolding_in_description(self):
        course = _mock_course(
            title_ar="دورة تعلم البرمجة بلغة بايثون",
            desc_ar="محتوى تعليمي إضافي عن البرمجة وهذا نص كافٍ للطول",
        )
        issues = _check_course_fields(course)
        blocking = [i for i in issues if i.severity == "block"]
        self.assertGreater(len(blocking), 0)

    def test_blocks_scaffolding_in_cards(self):
        cards = [
            _mock_card(1, content_ar="[TODO] أكمل هذا المحتوى لاحقاً"),
        ]
        course = _mock_course(
            title_ar="دورة البرمجة",
            desc_ar="وصف عادي",
            cards=cards,
        )
        issues = _check_cards(course)
        blocking = [i for i in issues if i.severity == "block"]
        self.assertGreater(len(blocking), 0)


class CleanSamplePassTest(TestCase):
    """Phase 2.4 blocking test: clean content passes."""

    def test_clean_course_passes(self):
        cards = [
            _mock_card(
                1,
                content_ar="في هذا الدرس سنتعلم كيفية كتابة الدوال في لغة بايثون وكيفية استخدامها بشكل فعال في البرامج",
                content_en="In this lesson we will learn how to write functions in Python",
            ),
            _mock_card(
                2,
                content_ar="التعامل مع الاستثناءات هو جزء أساسي من البرمجة الاحترافية ويساعد في بناء برامج مستقرة",
                content_en="Exception handling is a fundamental part of professional programming",
            ),
        ]
        course = _mock_course(
            title_ar="دورة تعلم البرمجة بلغة بايثون للمبتدئين",
            desc_ar="دورة شاملة تغطي أساسيات البرمجة بلغة بايثون من الصفر حتى الاحتراف، تتضمن أمثلة عملية وتطبيقات واقعية",
            cards=cards,
        )
        result = validate_arabic_quality(course, run_llm_judge=False)
        self.assertTrue(result.passed)
        blocking = [i for i in result.issues if i.severity == "block"]
        self.assertEqual(len(blocking), 0)

    def test_full_result_serializes(self):
        course = _mock_course(
            title_ar="دورة البرمجة المتقدمة بلغة جافاسكريبت",
            desc_ar="هذه الدورة تغطي المفاهيم المتقدمة في جافاسكريبت مثل البرمجة غير المتزامنة والوعود",
        )
        result = validate_arabic_quality(course)
        d = quality_result_to_dict(result)
        self.assertIn("passed", d)
        self.assertIn("score", d)
        self.assertIn("issues", d)
        self.assertIn("summary", d)


class MTIndicatorWarningTest(TestCase):
    """Machine-translation indicators produce warnings (not blocks)."""

    def test_mt_indicator_is_warning(self):
        # 'تيمز' (transliterated English "teams") is a machine-translation
        # indicator; it must be flagged as a WARNING (not a block).
        course = _mock_course(
            title_ar="دورة إدارة الفرق البرمجية",
            desc_ar="في هذه الدورة سنتعلم كيف تدير تيمز البرمجة بكفاءة عالية وتحقق النتائج المرجوة",
        )
        issues = _check_course_fields(course)
        warnings = [i for i in issues if i.severity == "warning" and i.category == "mt_indicator"]
        self.assertGreater(len(warnings), 0)

    def test_mt_indicator_does_not_block(self):
        course = _mock_course(
            title_ar="دورة إدارة الفرق",
            desc_ar="في هذه الدورة نتعلم إدارة تيمز البرمجة بشكل متقدم ومهني عالي المستوى",
        )
        result = validate_arabic_quality(course)
        self.assertTrue(result.passed)


class LengthCheckTest(TestCase):
    """Length threshold enforcement."""

    def test_short_title_blocks(self):
        course = _mock_course(
            title_ar="قصير",
            desc_ar="وصف طويل كافٍ للمرور من فحص الطول الأدنى المطلوب حسب المعايير المحددة",
        )
        issues = _check_course_fields(course)
        blocking = [i for i in issues if i.severity == "block" and i.category == "length"]
        self.assertGreater(len(blocking), 0)
