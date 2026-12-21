"""docs/LAUNCH_STATE.md must list every *_ENABLED flag the code reads, once."""
import re
from pathlib import Path

from django.test import SimpleTestCase

BACKEND = Path(__file__).resolve().parents[1]
DOC = BACKEND.parent / "docs" / "LAUNCH_STATE.md"
BASE = BACKEND / "config" / "settings" / "base.py"
SECTION = "## All *_ENABLED flags"

ASSIGNED = re.compile(r"^([A-Z][A-Z0-9_]*_ENABLED)\s*=", re.M)
QUOTED = re.compile(r"""["']([A-Z][A-Z0-9_]*_ENABLED)["']""")
ROW = re.compile(r"^\|\s*`([A-Z][A-Z0-9_]*_ENABLED)`\s*\|", re.M)


def _is_test_file(path):
    parts = path.relative_to(BACKEND).parts
    name = path.name
    return (
        name.startswith(("test_", "tests_"))
        or name in ("tests.py", "conftest.py")
        or "tests" in parts
        or "migrations" in parts
    )


def settings_flags():
    return set(ASSIGNED.findall(BASE.read_text(encoding="utf-8")))


def code_flags():
    """Settings flags plus every quoted *_ENABLED name read by non-test code."""
    found = settings_flags()
    for path in BACKEND.rglob("*.py"):
        if _is_test_file(path):
            continue
        found.update(QUOTED.findall(path.read_text(encoding="utf-8", errors="ignore")))
    return found


def table_rows():
    text = DOC.read_text(encoding="utf-8")
    assert SECTION in text, "section heading missing in LAUNCH_STATE.md"
    body = text.split(SECTION, 1)[1]
    body = body.split("\n## ", 1)[0]
    return ROW.findall(body), body


class LaunchStateFlagTableTests(SimpleTestCase):
    maxDiff = None

    def test_settings_minus_table_is_empty(self):
        rows, _ = table_rows()
        self.assertEqual(sorted(settings_flags() - set(rows)), [])

    def test_code_minus_table_is_empty(self):
        rows, _ = table_rows()
        self.assertEqual(sorted(code_flags() - set(rows)), [])

    def test_table_minus_code_is_empty(self):
        rows, _ = table_rows()
        self.assertEqual(sorted(set(rows) - code_flags()), [])

    def test_no_duplicate_rows(self):
        rows, _ = table_rows()
        dupes = sorted({r for r in rows if rows.count(r) > 1})
        self.assertEqual(dupes, [])

    def test_title_count_matches_rows(self):
        rows, body = table_rows()
        match = re.search(r"\*\*Total: (\d+) unique", body)
        self.assertIsNotNone(match, "Total line missing")
        self.assertEqual(int(match.group(1)), len(rows))
        self.assertEqual(len(rows), len(code_flags()))

    def test_ready_rows_name_nothing_missing(self):
        _, body = table_rows()
        for line in body.splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) == 7 and cells[0].startswith("`"):
                if cells[5] == "READY":
                    self.assertEqual(cells[6], "None", cells[0])
                else:
                    self.assertEqual(cells[5], "NOT READY", cells[0])
                    self.assertNotEqual(cells[6], "None", cells[0])
