"""P27-10: tests for the pure LiaScript subset parser."""
import os

from django.test import SimpleTestCase

from services import lia_import
from services.lia_import import parse_lia

FIX = os.path.join(os.path.dirname(__file__), "fixtures", "lia")


def _load(name):
    with open(os.path.join(FIX, name), "rb") as fh:
        return fh.read()


def _wrap(body):
    return "<!--\nlanguage: en\n-->\n# M\n## L\n" + body


def _blocks(res):
    return res["modules"][0]["lessons"][0]["blocks"]


class GoldenTests(SimpleTestCase):
    def test_basic_en(self):
        r = parse_lia(_load("basic_en.md"))
        self.assertEqual(r["status"], "ok")
        self.assertEqual(r["title"], "Safe passwords")
        self.assertEqual(r["language"], "en")
        self.assertEqual(r["warnings"], [])
        mod = r["modules"][0]
        self.assertEqual(mod["title"], "Passwords")
        self.assertEqual([les["title"] for les in mod["lessons"]],
                         ["Why length matters", "A first check"])
        b1 = mod["lessons"][0]["blocks"]
        self.assertEqual([b["type"] for b in b1], ["text", "text", "single_choice"])
        quiz = b1[2]
        self.assertEqual([o["correct"] for o in quiz["options"]], [False, True, False])
        self.assertEqual(len(quiz["hints"]), 2)
        self.assertIn("multiplies", quiz["solution"])
        b2 = mod["lessons"][1]["blocks"]
        self.assertEqual([b["type"] for b in b2],
                         ["text", "text_input", "text", "multiple_choice", "code"])
        self.assertEqual(b2[1]["answer"], "12")
        self.assertEqual([o["correct"] for o in b2[3]["options"]], [True, False, True])
        self.assertEqual(b2[4]["lang"], "python")
        self.assertIn("print(", b2[4]["code"])

    def test_basic_ar(self):
        r = parse_lia(_load("basic_ar.md"))
        self.assertEqual(r["status"], "ok")
        self.assertEqual(r["language"], "ar")
        self.assertEqual(r["title"], "كلمات المرور الآمنة")
        quiz = _blocks(r)[2]
        self.assertEqual(quiz["type"], "single_choice")
        self.assertEqual(quiz["options"][1]["text"], "حصان صحيح بطارية دبوس")
        self.assertEqual(quiz["hints"], ["فكّر في عدد المحاولات."])
        self.assertIn("المهاجم", quiz["solution"])

    def test_unknown_syntax_is_reported_not_dropped(self):
        r = parse_lia(_load("unknown_syntax.md"))
        self.assertEqual(r["status"], "ok")
        text = "\n".join(r["warnings"])
        for needle in ("header key ignored: logo", "HTML tags removed: b x2",
                       "macro call", "heading level 3", "comment removed",
                       "selection", "solution block without a quiz"):
            self.assertIn(needle, text)
        first = _blocks(r)[0]
        self.assertEqual(first["text"], "Text with bold HTML and a  call.")

    def test_missing_language_gives_none_with_reason(self):
        r = parse_lia("# T\n## L\nhello\n")
        self.assertIsNone(r["language"])
        self.assertTrue(any("language is unknown" in w for w in r["warnings"]))


class RejectTests(SimpleTestCase):
    def _rejected(self, body, needle):
        r = parse_lia(_wrap(body))
        self.assertEqual(r["status"], "rejected", body)
        self.assertEqual(r["modules"], [])
        self.assertTrue(any(needle in x for x in r["reasons"]), r["reasons"])

    def test_script_tag(self):
        self._rejected("hi <script>alert(1)</script>\n", "forbidden HTML tag")

    def test_iframe_object_embed_style(self):
        for tag in ("iframe", "object", "embed", "style", "SCRIPT"):
            self._rejected("<%s src=x>\n" % tag, "forbidden HTML tag")

    def test_style_import(self):
        self._rejected("@import url(x.css)\n", "@import")

    def test_code_macro_blocks(self):
        self._rejected("@onload\n```js\nx()\n```\n", "@onload or @input")
        self._rejected("@input\n```js\nx()\n```\n", "@onload or @input")

    def test_javascript_url(self):
        self._rejected("[a](javascript:alert(1))\n", "javascript:")

    def test_header_loading_code(self):
        r = parse_lia("<!--\nlanguage: en\nscript: https://x.invalid/a.js\n-->\n# M\n")
        self.assertEqual(r["status"], "rejected")
        self.assertIn("loads or runs code", r["reasons"][0])

    def test_html_inside_code_fence_is_inert_text(self):
        r = parse_lia(_wrap("```html\n<script>1</script>\n```\n"))
        self.assertEqual(r["status"], "ok")
        self.assertEqual(_blocks(r)[0]["code"], "<script>1</script>")


class SafetyFixTests(SimpleTestCase):
    """Review fixes for J10: ReDoS, nested tags, header values, bounded regex."""

    def test_heading_with_many_spaces_finishes(self):
        # a cubic pattern would hang here; finishing at all is the check
        r = parse_lia("# a" + " " * 4990 + "b\n")
        self.assertEqual(r["status"], "ok")
        self.assertEqual(r["modules"][0]["title"], "a" + " " * 4990 + "b")

    def test_heading_trailing_hashes_and_spaces_are_cut(self):
        r = parse_lia("# Title ##  \n")
        self.assertEqual(r["modules"][0]["title"], "Title")

    def test_nested_tag_cannot_rebuild_a_forbidden_tag(self):
        r = parse_lia(_wrap("<<b>script>alert(1)</b>\n"))
        self.assertEqual(r["status"], "rejected")
        self.assertTrue(any("forbidden HTML tag" in x for x in r["reasons"]))

    def test_maths_angle_brackets_survive(self):
        r = parse_lia(_wrap("x > 5 and a < b\n"))
        self.assertEqual(r["status"], "ok")
        self.assertEqual(_blocks(r)[0]["text"], "x > 5 and a < b")
        self.assertEqual(r["warnings"], [])

    def test_nested_tag_strip_warns_and_leaves_no_tag(self):
        r = parse_lia(_wrap("a <<b>i>b</i> c\n"))
        self.assertEqual(r["status"], "ok")
        self.assertEqual(_blocks(r)[0]["text"], "a b c")
        self.assertTrue(any("HTML tags removed" in w for w in r["warnings"]))

    def test_nested_script_is_rejected(self):
        r = parse_lia(_wrap("<<b>script>x\n"))
        self.assertEqual(r["status"], "rejected")

    def test_reject_regexes_are_linear_on_spaces(self):
        import time
        pad = " " * 4990
        for src in ("href=" + pad + "x", "](" + pad + "x", "<" + pad + "x",
                    "href=\"" + pad + "x", "href=" * 900):
            t = time.monotonic()
            lia_import._REJECT_JS_URL.search(src)
            lia_import._REJECT_TAG.search(src)
            self.assertLess(time.monotonic() - t, 0.5, src[:12])
            t = time.monotonic()
            r = parse_lia(_wrap(src + "\n"))
            self.assertLess(time.monotonic() - t, 2.0, src[:12])
            self.assertIn(r["status"], ("ok", "rejected"))

    def test_header_title_with_script_is_rejected(self):
        r = parse_lia("<!--\nlanguage: en\ntitle: <script>\n-->\n# M\n")
        self.assertEqual(r["status"], "rejected")
        self.assertTrue(any("forbidden HTML tag" in x for x in r["reasons"]))

    def test_header_values_are_cleaned(self):
        r = parse_lia("<!--\nlanguage: en\ntitle: <b>Hi</b>\nauthor: A @x(1)\n-->\n# M\n")
        self.assertEqual(r["status"], "ok")
        self.assertEqual(r["header"]["title"], "Hi")
        self.assertEqual(r["header"]["author"], "A")

    def test_max_length_lines_finish(self):
        n = lia_import.MAX_LINE_CHARS
        for unit in ("<a", "@a(", "<a ", "@a.b("):
            r = parse_lia(_wrap(unit * (n // len(unit)) + "\n"))
            self.assertIn(r["status"], ("ok", "rejected"))

    def test_javascript_word_in_prose_is_accepted(self):
        r = parse_lia(_wrap("JavaScript: the good parts\n"))
        self.assertEqual(r["status"], "ok")
        self.assertEqual(_blocks(r)[0]["text"], "JavaScript: the good parts")

    def test_javascript_href_is_rejected(self):
        r = parse_lia(_wrap('<a href="javascript:x()">t</a>\n'))
        self.assertEqual(r["status"], "rejected")

    def test_indented_plain_text_is_not_deep_nesting(self):
        r = parse_lia(_wrap(" " * 40 + "indented text\n"))
        self.assertEqual(r["status"], "ok")


class HostileInputTests(SimpleTestCase):
    def test_huge_file(self):
        r = parse_lia("a" * (lia_import.MAX_BYTES + 1))
        self.assertEqual(r["status"], "rejected")
        self.assertIn("larger than", r["reasons"][0])

    def test_too_many_lines(self):
        r = parse_lia("\n" * (lia_import.MAX_LINES + 1))
        self.assertEqual(r["status"], "rejected")
        self.assertIn("lines", r["reasons"][0])

    def test_binary_and_bad_utf8(self):
        self.assertEqual(parse_lia(b"# T\x00\x01\x02")["status"], "rejected")
        r = parse_lia(b"\xff\xfe\xfa\xfb")
        self.assertEqual(r["status"], "rejected")
        self.assertIn("UTF-8", r["reasons"][0])

    def test_not_text(self):
        self.assertEqual(parse_lia(None)["status"], "rejected")

    def test_deep_nesting(self):
        self.assertEqual(parse_lia(_wrap(">" * 30 + " deep\n"))["status"], "rejected")
        self.assertEqual(parse_lia(_wrap(" " * 80 + "- [(X)] deep\n"))["status"], "rejected")

    def test_long_line(self):
        n = lia_import.MAX_LINE_CHARS
        ok = parse_lia(_wrap("x" * n + "\n"))
        self.assertEqual(ok["status"], "ok")
        self.assertEqual(len(_blocks(ok)[0]["text"]), n)
        r = parse_lia(_wrap("x" * (n + 1) + "\n"))
        self.assertEqual(r["status"], "rejected")
        self.assertTrue(any("longer than" in x for x in r["reasons"]))

    def test_counts_are_capped(self):
        many_mod = "".join("# M%d\n" % i for i in range(lia_import.MAX_MODULES + 1))
        self.assertEqual(parse_lia(many_mod)["status"], "rejected")
        many_opt = "".join("- [( )] o%d\n" % i for i in range(lia_import.MAX_OPTIONS + 1))
        self.assertEqual(parse_lia(_wrap(many_opt))["status"], "rejected")
        many_blocks = "".join("p%d\n\n" % i for i in range(lia_import.MAX_BLOCKS_PER_LESSON + 1))
        self.assertEqual(parse_lia(_wrap(many_blocks))["status"], "rejected")

    def test_unclosed_comment_and_fence_do_not_crash(self):
        r = parse_lia(_wrap("```py\nx = 1\n"))
        self.assertEqual(r["status"], "ok")
        self.assertTrue(any("not closed" in w for w in r["warnings"]))
        r = parse_lia(_wrap("text\n<!-- never closed\nmore\n"))
        self.assertEqual(r["status"], "ok")
        self.assertTrue(any("not closed" in w for w in r["warnings"]))

    def test_bom_and_crlf(self):
        r = parse_lia("\ufeff# T\r\n## L\r\nhello\r\n")
        self.assertEqual(r["status"], "ok")
        self.assertEqual(_blocks(r)[0]["text"], "hello")


class QuizRuleTests(SimpleTestCase):
    def test_single_choice_without_one_answer_warns(self):
        r = parse_lia(_wrap("- [( )] a\n- [( )] b\n"))
        self.assertTrue(any("exactly one" in w for w in r["warnings"]))

    def test_orphan_hint_kept_as_text_with_warning(self):
        r = parse_lia(_wrap("[[?]] lonely hint\n"))
        self.assertTrue(any("hint [[?]] without a quiz" in w for w in r["warnings"]))
        self.assertEqual(_blocks(r)[0]["text"], "lonely hint")

    def test_unclosed_solution_warns(self):
        r = parse_lia(_wrap("- [(X)] a\n- [( )] b\n\n***\nbecause\n"))
        self.assertEqual(_blocks(r)[0]["solution"], "because")
        self.assertTrue(any("not closed" in w for w in r["warnings"]))

    def test_hint_not_attached_when_quiz_was_not_accepted(self):
        full = "".join("p%d\n\n" % i for i in range(lia_import.MAX_BLOCKS_PER_LESSON))
        r = parse_lia(_wrap(full + "- [(X)] a\n- [( )] b\n\n[[?]] late hint\n"))
        self.assertTrue(any("more than" in x for x in r["reasons"]))
        self.assertTrue(any("hint [[?]] without a quiz" in w for w in r["warnings"]))

    def test_never_raises_on_noise(self):
        for s in ("", "\n\n", "[[", "***", "```", "- [(", "<", "@", "#", "# ", "[[?]]"):
            self.assertIn(parse_lia(s)["status"], ("ok", "rejected"))
