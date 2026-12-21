"""Test that every *_ENABLED flag is defined exactly once in settings."""

import re
from pathlib import Path

from django.test import SimpleTestCase

BASE_SETTINGS = Path(__file__).parent / "base.py"


class FlagsUniquenessTest(SimpleTestCase):
    def test_each_enabled_flag_defined_once(self):
        """Every *_ENABLED flag must be defined exactly once in base.py."""
        content = BASE_SETTINGS.read_text()
        # Match lines like: FLAG_NAME_ENABLED = ...
        enabled_flags = re.findall(r"^(.+_ENABLED)\s*=", content, re.MULTILINE)
        # Count occurrences
        counts = {}
        for flag in enabled_flags:
            counts[flag] = counts.get(flag, 0) + 1
        # Check for duplicates
        duplicates = {flag: count for flag, count in counts.items() if count > 1}
        self.assertEqual(
            duplicates,
            {},
            f"Duplicate flags found: {duplicates}. Each flag must be defined exactly once.",
        )

    def test_no_duplicate_flags(self):
        """Confirm no duplicate flags in base.py."""
        import re
        content = BASE_SETTINGS.read_text()
        enabled_flags = re.findall(r"^(.+_ENABLED)\s*=", content, re.MULTILINE)
        counts = {}
        for flag in enabled_flags:
            counts[flag] = counts.get(flag, 0) + 1
        duplicates = {f: c for f, c in counts.items() if c > 1}
        self.assertEqual(duplicates, {}, f"Duplicate flags: {duplicates}")
