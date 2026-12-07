"""strip_nul: no NUL reaches an AdminAuditLog write. Pure function, no DB."""

from django.test import SimpleTestCase, TestCase

from api.core.audit import record, strip_nul
from api.core.models import AdminAuditLog


class RecordNulRoundTripTests(TestCase):
    def test_record_strips_nul_and_row_reads_back(self):
        row = record(None, "a\x00ct", "M\x00odel", object_id="1\x002",
                     object_repr="r\x00r", changes={"t": "a\x00b"},
                     user_agent="x\x00y", reason="why\x00", correlation_id="c\x00",
                     approval_id="p\x00")
        got = AdminAuditLog.objects.get(pk=row.pk)
        self.assertEqual(got.changes, {"t": "ab", "nul_stripped": True})
        self.assertEqual(got.user_agent, "xy")
        self.assertEqual((got.action, got.model_name, got.object_id), ("act", "Model", "12"))
        self.assertEqual((got.object_repr, got.reason, got.correlation_id, got.approval_id),
                         ("rr", "why", "c", "p"))

    def test_no_marker_when_clean(self):
        row = record(None, "act", "M", changes={"t": "ab"})
        self.assertEqual(AdminAuditLog.objects.get(pk=row.pk).changes, {"t": "ab"})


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
