"""strip_nul: no NUL reaches an AdminAuditLog write. Pure function, no DB."""

from django.test import SimpleTestCase

from api.core.audit import strip_nul


class StripNulTests(SimpleTestCase):
    def test_nul_removed_from_nested_values(self):
        value = {"t\x00itle": "a\x00b", "list": ["x\x00", {"k": "\x00y"}, 3, None, True],
                 "tuple": ("p\x00q",)}
        out = strip_nul(value)
        self.assertEqual(out, {"title": "ab", "list": ["x", {"k": "y"}, 3, None, True],
                               "tuple": ["pq"]})
        self.assertNotIn("\x00", repr(out))

    def test_other_text_unchanged(self):
        value = {"a": "line\nbreak \u0001 تجاهل", "n": 1.5, "l": ["ok"]}
        self.assertEqual(strip_nul(value), value)
        self.assertEqual(strip_nul("plain"), "plain")
