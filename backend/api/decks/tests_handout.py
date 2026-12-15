"""E5: PDF handout. Flag off by default, auth before flag, same access as the learner read, throttle, Arabic shaping."""
from django.core.cache import cache
from django.test import SimpleTestCase, override_settings
from rest_framework.test import APIClient

from api.courses.models import CourseEnrollment
from api.decks import handout
from api.decks.models import Deck, DeckCard
from api.decks.tests import DecksBase

ON = dict(DECKS_ENABLED=True, DECK_HANDOUT_ENABLED=True)


class ShapingTests(SimpleTestCase):
    def test_letters_take_joined_forms(self):
        # kaf initial, teh medial, alef final, beh isolated (alef does not join the next letter).
        self.assertEqual(handout.shape("كتاب"), "\uFEDB\uFE98\uFE8E\uFE8F")
        # seen, lam+alef ligature, meem
        self.assertEqual(handout.shape("سلام"), "\uFEB3\uFEFC\uFEE1")

    def test_lam_alef_is_one_ligature(self):
        self.assertEqual(handout.shape("لا"), "\uFEFB")
        self.assertEqual(handout.shape("بلا"), "\uFE91\uFEFC")

    def test_marks_dropped_latin_untouched(self):
        self.assertEqual(handout.shape("abc 12"), "abc 12")
        self.assertEqual(handout.shape("كَتَبَ"), handout.shape("كتب"))

    def test_visual_order_is_right_to_left_and_keeps_numbers(self):
        a, b = handout.shape("با"), handout.shape("كتاب")
        self.assertEqual(handout.visual_rtl(f"{a} {b}"), f"{b[::-1]} {a[::-1]}")
        self.assertEqual(handout.visual_rtl(handout.shape("ب") + " 2024"), "2024 " + handout.shape("ب"))

    def test_all_lam_alef_variants_and_arabic_indic_digits(self):
        for alef in ("\u0622", "\u0623", "\u0625", "\u0627"):
            self.assertEqual(len(handout.shape("\u0644" + alef)), 1, hex(ord(alef)))
        b = handout.shape("ب")
        self.assertEqual(handout.visual_rtl(b + " ٢٠٢٤"), "٢٠٢٤ " + b)

    def _mixed(self, ar1, latin, ar2):
        a, b = handout.shape(ar1), handout.shape(ar2)
        got = handout.visual_rtl(f"{a} {latin} {b}")
        self.assertEqual(got, b[::-1] + " " + latin + " " + a[::-1])

    def test_latin_words_keep_order_in_arabic_line(self):
        self._mixed("نظام", "Machine Learning", "ذكي")
        self._mixed("معيار", "ISO 9001", "للجودة")

    def test_percent_stays_with_number(self):
        a = handout.shape("نسبة")
        self.assertEqual(handout.visual_rtl(f"{a} 50%"), "50% " + a[::-1])
        b = handout.shape("نجاح")
        self.assertEqual(handout.visual_rtl(f"50% {b}"), b[::-1] + " 50%")

    def test_arabic_without_font_is_refused_not_drawn_broken(self):
        with override_settings(DECK_HANDOUT_FONT_DIR="/nonexistent"), _no_system_fonts():
            card = {"title": "T", "title_ar": "عنوان", "content": "x", "content_ar": "نص", "details": {}, "details_ar": {}}
            with self.assertRaises(handout.HandoutFontMissing):
                handout.build_handout("D", [card], "ar")

    def test_english_needs_no_font(self):
        card = {"title": "T", "title_ar": "", "content": "hello", "content_ar": "", "details": {"options": ["a", "b"]}, "details_ar": {}}
        with _no_system_fonts():
            pdf = handout.build_handout("D", [card], "en")
        self.assertTrue(pdf.startswith(b"%PDF"))


class _no_system_fonts:
    def __enter__(self):
        self._dirs, handout._FONT_DIRS = handout._FONT_DIRS, ()
        self._reg = handout.FONT_NAME
        handout.FONT_NAME = "UsamTestMissing"
        return self

    def __exit__(self, *a):
        handout._FONT_DIRS = self._dirs
        handout.FONT_NAME = self._reg


class HandoutApiTests(DecksBase):
    def setUp(self):
        super().setUp()
        cache.clear()
        self.deck = self.make_deck(status="published")
        DeckCard.objects.create(deck=self.deck, card=self.c1, order=0, speaker_notes="SECRET-NOTE")
        DeckCard.objects.create(deck=self.deck, card=self.c2, order=1)
        self.me = APIClient()
        self.me.force_authenticate(self.learner)
        self.url = f"/api/v1/decks/{self.deck.pk}/handout/"

    def test_flag_off_by_default_is_404_for_signed_in(self):
        with override_settings(DECKS_ENABLED=True, DECK_HANDOUT_ENABLED=False):
            self.assertEqual(self.api.get(self.url).status_code, 404)

    def test_decks_flag_off_is_404(self):
        with override_settings(DECKS_ENABLED=False, DECK_HANDOUT_ENABLED=True):
            self.assertEqual(self.api.get(self.url).status_code, 404)

    def test_only_true_turns_it_on(self):
        with override_settings(DECKS_ENABLED=True, DECK_HANDOUT_ENABLED="true"):
            self.assertEqual(self.api.get(self.url).status_code, 404)

    @override_settings(**ON)
    def test_anonymous_is_refused_before_the_flag(self):
        self.assertIn(APIClient().get(self.url).status_code, (401, 403))
        with override_settings(DECK_HANDOUT_ENABLED=False):
            self.assertIn(APIClient().get(self.url).status_code, (401, 403))

    @override_settings(**ON)
    def test_not_enrolled_is_404_and_draft_is_404(self):
        self.assertEqual(self.me.get(self.url).status_code, 404)
        CourseEnrollment.objects.create(user=self.learner, course=self.course)
        Deck.objects.filter(pk=self.deck.pk).update(status="draft")
        self.assertEqual(self.me.get(self.url).status_code, 404)

    @override_settings(**ON)
    def test_enrolled_learner_gets_a_pdf_without_notes(self):
        CourseEnrollment.objects.create(user=self.learner, course=self.course)
        r = self.me.get(self.url)
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r["Content-Type"], "application/pdf")
        self.assertTrue(r.content.startswith(b"%PDF"))
        self.assertNotIn(b"SECRET-NOTE", r.content)
        self.assertIn("no-store", r["Cache-Control"])

    @override_settings(**ON)
    def test_staff_gets_arabic_pdf_with_embedded_font(self):
        Deck.objects.filter(pk=self.deck.pk).update(title_ar="محاضرة")
        r = self.api.get(self.url + "?lang=ar")
        if r.status_code == 503:
            self.assertEqual(r.json()["code"], "font_missing")
            self.skipTest("SKIPPED: DejaVu Sans font not found on this host (API gave 503 font_missing). "
                          "Install fonts-dejavu-core or set DECK_HANDOUT_FONT_DIR to run this test. "
                          "The shaping and bidi are still covered by ShapingTests, which need no font.")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIn(b"DejaVuSans", r.content)

    @override_settings(**ON)
    def test_bad_lang_is_400(self):
        self.assertEqual(self.api.get(self.url + "?lang=fr").status_code, 400)

    def test_flag_off_requests_do_not_use_throttle_tokens(self):
        with override_settings(DECKS_ENABLED=True, DECK_HANDOUT_ENABLED=False):
            codes = [self.api.get(self.url).status_code for _ in range(12)]
        self.assertEqual(set(codes), {404})
        with override_settings(**ON):
            self.assertEqual(self.api.get(self.url).status_code, 200)

    @override_settings(**ON)
    def test_throttled_after_ten_a_minute(self):
        codes = [self.api.get(self.url).status_code for _ in range(11)]
        self.assertEqual(codes[:10], [200] * 10)
        self.assertEqual(codes[10], 429)
